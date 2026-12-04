# Private Minutes

**Drop a meeting recording in a folder; draft minutes appear a few minutes later, in your organisation's format.
Everything runs on your own computer. Nothing is sent online.**

For nonprofit boards, small offices and committees that need minutes but don't want every word of their meetings
going to a cloud note-taker.

*Made by [Hoagie Work Force](https://hoagieworkforce.com), hands-on AI help for small businesses in Humboldt County,
California. The example meeting below is made up.*

---

## Contents

1. [The problem this fixes](#1-the-problem-this-fixes)
2. [What it does (and doesn't do)](#2-what-it-does-and-doesnt-do)
3. [What you'll see](#3-what-youll-see)
4. [Before you start](#4-before-you-start)
5. [Set it up, step by step](#5-set-it-up-step-by-step)
6. [The consent script](#6-the-consent-script)
7. [If something goes wrong](#7-if-something-goes-wrong)
8. [Questions people ask](#8-questions-people-ask)
9. [Safety and privacy](#9-safety-and-privacy)
10. [Want it done for you?](#10-want-it-done-for-you)
11. [For builders](#11-for-builders)

---

## 1. The problem this fixes

- Writing minutes is the job nobody wants. They come late, miss action items, or don't happen.
- Cloud meeting note-takers send the whole conversation to a vendor. Many boards and offices don't want that.
- Free local transcription already exists (Apple Notes can transcribe on newer Macs; MacWhisper has a free tier). But
  a transcript isn't minutes. You still need the motions, votes and action items in your format, plus a way to handle
  consent and keep the recordings tidy.

---

## 2. What it does (and doesn't do)

**It does:**

- **Watch a folder.** Put a recording in (from a phone, a laptop or a recorder: m4a, mp3, wav and more).
- **Transcribe it on your computer** with [whisper.cpp](https://github.com/ggml-org/whisper.cpp).
- **Write draft minutes** with a local AI model (LM Studio or Ollama) in your template: who was present, reports,
  every motion with mover, seconder and vote, decisions, action items with names and dates, next meeting.
- **Check consent.** It looks for the recording announcement at the start and people agreeing, and puts the result at
  the top of the draft.
- **Clean up.** Recordings are deleted 30 days after processing (you choose); transcripts and minutes are kept.

**It doesn't:**

- Send anything online. It refuses to use an AI server that isn't on the same computer.
- Invent things. Where it can't tell (for example who seconded a motion), it writes **[unclear]** for the chair to fill in.
- Replace the chair's approval. Every file is marked **DRAFT**.
- Record anyone who hasn't agreed. California requires everyone's consent to record a confidential conversation.

---

## 3. What you'll see

From a made-up 2-minute board meeting (transcribed in 13 seconds, minutes written in 24, on an M1 Max):

> **DRAFT for the chair to review and approve.** Made on this computer from `mock-board-meeting.wav`. Nothing was sent online.
> Consent: announced and agreed (chair to confirm).
>
> **Present:** Samantha Reyes, Chair; Daniel Ortiz, Treasurer; Karen Lee, Secretary; Moira Walsh · **Quorum:** yes
>
> | Motion | Moved | Seconded | Vote | Result |
> |---|---|---|---|---|
> | To accept the Treasurer's Report | [unclear] | [unclear] | 4-0 | passed |
> | To approve up to $950 for the new water line, with work done before the end of January | Daniel Ortiz | [unclear] | 4-0 | passed |
>
> | Who | What | By when |
> |---|---|---|
> | Karen | Books the plant sale date and sends the sign-up sheet | December 15th |
> | Moira | Makes the flyers | January 10th |

---

## 4. Before you start

- [ ] **A Mac with an Apple M1 chip or newer** and 16 GB of memory (8 GB works for short meetings, slowly). Windows
  and Linux can work too with the same tools; this guide covers the Mac.
- [ ] **[Homebrew](https://brew.sh)** (a free installer for Mac tools).
- [ ] **[LM Studio](https://lmstudio.ai)** with a model downloaded (see the
  [Local AI Bench](https://github.com/Hoaggie78/hwf-local-ai-bench) for which size fits your Mac), or Ollama.
- [ ] **About 30 minutes.**

---

## 5. Set it up, step by step

1. Open **Terminal** and install the tools: `brew install whisper-cpp ffmpeg`
2. Download the speech model (about 550 MB) into a folder you'll keep:
   `curl -L -o ~/ggml-large-v3-turbo-q5_0.bin https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo-q5_0.bin`
3. Download this repo (green **Code** button → **Download ZIP**), unzip it, and open Terminal in its folder.
4. Make your settings file: copy `config.json` to `config.local.json` and change:
   - `whisper_model`: where you saved the speech model (for example `~/ggml-large-v3-turbo-q5_0.bin`)
   - `model`: the model's name exactly as LM Studio shows it
   - `organisation` and `meeting_name`
   - `template`: `board-meeting` or `staff-meeting` (or make your own in `templates/`)
5. In LM Studio, turn the **server** on (Developer tab).
6. Try it on one recording: `python3 -m minutes.run once "path/to/recording.m4a"`
7. To keep it running: `python3 -m minutes.run watch`, then drop recordings into the `inbox` folder. Draft minutes
   appear in `minutes-out`.

---

## 6. The consent script

Read this at the start of every recorded meeting, and wait for each person to answer:

> "This meeting is being recorded to prepare the minutes. The recording stays on our own computer and is deleted
> after the minutes are approved. Is everyone okay with being recorded? Please say yes."

If anyone says no, don't record; take notes by hand. The tool checks for the announcement and the yeses, but **the
chair is responsible for confirming everyone agreed.** Public bodies covered by the Brown Act have their own rules about
recordings; check with your counsel.

---

## 7. If something goes wrong

| What you see | What it means | What to do |
|---|---|---|
| "CONSENT NOT CONFIRMED" at the top | No announcement or no yeses heard near the start. | Confirm with everyone who attended before using the minutes. |
| "llm_base must be this computer" | The settings point at an online server. | Set `llm_base` to `http://127.0.0.1:1234/v1` (LM Studio) or `http://127.0.0.1:11434/v1` (Ollama). |
| "Connection refused" | LM Studio's server is off. | Developer tab → turn the server on. |
| Minutes come out empty | A "thinking" model used its whole allowance on thinking. | Keep `"reasoning_effort": "none"` in the settings. |
| Names are wrong | Transcription mishears names. | Fix them in the draft; the chair approves. |
| Very slow | The model is too big for this computer. | Use a smaller model (see Local AI Bench). |

Still stuck? Email **contact@hoagieworkforce.com** or call or text **(707) 502-2302**.

---

## 8. Questions people ask

**Does it cost anything?** No. whisper.cpp, LM Studio and this tool are free.

**How long does an hour-long meeting take?** On an M1 Max, transcription runs about 5 times faster than real time,
so roughly 10–12 minutes for an hour, plus a minute or two for the minutes. Slower Macs take longer.

**Can it tell who said what?** Not yet: the transcript has no speaker names, so the draft marks unclear movers and
seconders for the chair. Saying names ("Daniel moves…") helps a lot.

**Can I use my own minutes format?** Yes. Copy a file in `templates/`, change the headings, and set `template`.

---

## 9. Safety and privacy

- **Nothing goes online.** Transcription and writing both run on your computer; the tool refuses any AI server that
  isn't local.
- **Recordings are deleted** 30 days after processing (`retention_days`). Transcripts and minutes stay until you
  delete them.
- **Don't use it for clinical or confidential legal meetings** unless your own advisers approve.
- **Everyone must agree to be recorded** (California Penal Code 632). Use the consent script.

---

## 10. Want it done for you?

Hoagie Work Force can set this up on a private AI computer in your office (the
[Office AI Box](https://github.com/Hoaggie78/hwf-office-ai-box)), with your template, staff training and monthly care.

**[Book a free session](https://hoagieworkforce.com/#contact)** · call or text **(707) 502-2302** · **contact@hoagieworkforce.com**

---

## 11. For builders

| File | What it does |
|---|---|
| `minutes/core.py` | Consent check, chunking long transcripts, the prompts, the draft header. Unit-tested. |
| `minutes/run.py` | ffmpeg → whisper-cli → local model (OpenAI-compatible API) → files; watch mode; cleanup |
| `templates/` | Board meeting and staff meeting templates |
| `config.json` | Default settings; override in `config.local.json` |

```sh
python3 -m unittest discover -s tests -t .
```

## License

[MIT](LICENSE): free for anyone to use, change and share, including in a business.
