#!/usr/bin/env python3
"""Private Minutes: drop a meeting recording in the inbox folder, get draft minutes. Everything runs on this computer.

    python3 -m minutes.run once recording.m4a          # one file, now
    python3 -m minutes.run watch                       # keep watching the inbox folder
    python3 -m minutes.run cleanup                     # delete audio older than the retention period

Needs: ffmpeg, whisper.cpp (whisper-cli) and a speech model file, and a local AI app with an OpenAI-compatible
server (LM Studio or Ollama). Settings are in config.json (copy to config.local.json to change them).
"""
import datetime as dt
import json
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from . import core

ROOT = Path(__file__).resolve().parent.parent
AUDIO = {".m4a", ".mp3", ".wav", ".aiff", ".aif", ".caf", ".mp4", ".mov", ".ogg", ".flac", ".webm"}


def config():
    cfg = json.loads((ROOT / "config.json").read_text())
    local = ROOT / "config.local.json"
    if local.exists():
        cfg.update(json.loads(local.read_text()))
    for k in ("inbox", "out", "whisper_model"):
        cfg[k] = str(Path(cfg[k]).expanduser() if Path(cfg[k]).expanduser().is_absolute() else ROOT / cfg[k])
    return cfg


def say(msg):
    print(f"[{dt.datetime.now():%H:%M:%S}] {msg}", flush=True)


def to_wav(src, tmpdir):
    wav = Path(tmpdir) / (Path(src).stem + ".16k.wav")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(src), "-ar", "16000", "-ac", "1", str(wav)], check=True)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(wav)],
                               capture_output=True, text=True).stdout or 0)
    return wav, dur


def transcribe(wav, cfg):
    base = wav.with_suffix("")
    subprocess.run([cfg.get("whisper_bin", "whisper-cli"), "-m", cfg["whisper_model"], "-f", str(wav), "-l",
                    cfg.get("language", "en"), "-otxt", "-of", str(base), "-np"], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return Path(str(base) + ".txt").read_text().strip()


def ask(cfg, prompt, max_tokens=2500):
    payload = {"model": cfg["model"], "temperature": 0.2, "max_tokens": max_tokens,
               "messages": [{"role": "system", "content": core.SYSTEM}, {"role": "user", "content": prompt}]}
    if cfg.get("reasoning_effort", "none") != "default":
        payload["reasoning_effort"] = cfg.get("reasoning_effort", "none")  # thinking models answer directly
    body = json.dumps(payload).encode()
    req = urllib.request.Request(cfg["llm_base"].rstrip("/") + "/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"})
    if not cfg["llm_base"].startswith(("http://127.0.0.1", "http://localhost")):
        raise SystemExit("llm_base must be this computer (127.0.0.1 or localhost): Private Minutes never sends meetings online.")
    with urllib.request.urlopen(req, timeout=cfg.get("timeout", 1800)) as r:
        return core.strip_thinking(json.loads(r.read())["choices"][0]["message"]["content"])


def write_minutes(transcript, cfg):
    template = (ROOT / "templates" / f"{cfg['template']}.md").read_text()
    parts = core.chunk(transcript, cfg.get("chunk_words", 3500))
    if len(parts) == 1:
        source = transcript
    else:
        notes = [ask(cfg, core.notes_prompt(p, i, len(parts)), 1500) for i, p in enumerate(parts, 1)]
        source = "\n\n".join(f"NOTES FROM PART {i}:\n{n}" for i, n in enumerate(notes, 1))
    return ask(cfg, core.minutes_prompt(template, source, cfg.get("organisation", ""), cfg.get("meeting_name", "")))


def process(src, cfg):
    src = Path(src)
    out = Path(cfg["out"]); out.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H%M")
    name = f"{stamp} {src.stem}"
    tmp = out / ".work"; tmp.mkdir(exist_ok=True)
    t0 = time.time()
    say(f"transcribing {src.name}")
    wav, dur = to_wav(src, tmp)
    transcript = transcribe(wav, cfg)
    t1 = time.time()
    status, reason = core.consent_check(transcript)
    say(f"consent check: {status}")
    (out / f"{name} transcript.txt").write_text(transcript + "\n")
    say("writing minutes with the local AI model")
    minutes = write_minutes(transcript, cfg)
    t2 = time.time()
    (out / f"{name} minutes DRAFT.md").write_text(core.header(status, reason, src.name, dur / 60) + minutes + "\n")
    shutil.rmtree(tmp, ignore_errors=True)
    state = load_state(cfg)
    state[str(src)] = {"done": dt.datetime.now().isoformat(timespec="seconds"), "minutes": f"{name} minutes DRAFT.md",
                       "audio_min": round(dur / 60, 1), "transcribe_s": round(t1 - t0), "write_s": round(t2 - t1),
                       "consent": status}
    save_state(cfg, state)
    say(f"done: {name} minutes DRAFT.md ({dur/60:.1f} min of audio: transcribed in {t1-t0:.0f} s, minutes in {t2-t1:.0f} s)")
    notify(f"Draft minutes ready: {src.stem}", status)
    return state[str(src)]


def notify(title, status):
    if sys.platform == "darwin":
        msg = "Consent confirmed" if status == "confirmed" else "Check consent before using"
        subprocess.run(["osascript", "-e", f'display notification "{msg}" with title "{title}"'], check=False)


def load_state(cfg):
    p = Path(cfg["out"]) / "state.json"
    return json.loads(p.read_text()) if p.exists() else {}


def save_state(cfg, state):
    (Path(cfg["out"]) / "state.json").write_text(json.dumps(state, indent=1))


def watch(cfg):
    inbox = Path(cfg["inbox"]); inbox.mkdir(parents=True, exist_ok=True)
    say(f"watching {inbox} (Ctrl+C to stop)")
    while True:
        state = load_state(cfg)
        for f in sorted(inbox.iterdir()):
            if f.suffix.lower() in AUDIO and str(f) not in state and time.time() - f.stat().st_mtime > 30:
                try:
                    process(f, cfg)
                except Exception as e:  # keep watching; report the problem
                    say(f"could not process {f.name}: {e}")
                    state[str(f)] = {"error": str(e)}; save_state(cfg, state)
        cleanup(cfg, quiet=True)
        time.sleep(20)


def cleanup(cfg, quiet=False):
    """Deletes recordings older than retention_days that have minutes. Transcripts and minutes are kept."""
    days = int(cfg.get("retention_days", 30))
    state = load_state(cfg)
    for path, info in state.items():
        p = Path(path)
        if "done" in info and p.exists() and p.parent == Path(cfg["inbox"]):
            age = (dt.datetime.now() - dt.datetime.fromisoformat(info["done"])).days
            if age >= days:
                p.unlink()
                info["audio_deleted"] = dt.date.today().isoformat()
                if not quiet:
                    say(f"deleted {p.name} ({age} days old)")
    save_state(cfg, state)


def main(argv):
    cfg = config()
    if len(argv) >= 3 and argv[1] == "once":
        process(argv[2], cfg)
    elif len(argv) >= 2 and argv[1] == "watch":
        watch(cfg)
    elif len(argv) >= 2 and argv[1] == "cleanup":
        cleanup(cfg)
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv)
