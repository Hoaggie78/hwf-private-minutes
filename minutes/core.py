"""Private Minutes: the logic that doesn't touch the outside world (unit-tested).

- consent_check: did the recording start with a recording announcement that people agreed to?
- chunk: split a long transcript into pieces a local model can read
- build_prompts: the instructions for turning a transcript into minutes in the organisation's template
"""
import re

ANNOUNCE = [r"\bbeing recorded\b", r"\brecording (this|the) meeting\b", r"\bwe('| a)re recording\b",
            r"\brecorded (for|to prepare) (the )?(minutes|notes)\b", r"\bok(ay)? (with|to) (be(ing)? )?record"]
AGREE = [r"\byes\b", r"\bagreed?\b", r"\bthat'?s fine\b", r"\bno objection", r"\bsure\b", r"\bokay\b", r"\bok\b"]
OBJECT = [r"\bno,? (i|we) (do not|don't) (agree|consent)", r"\bplease don'?t record", r"\bi object\b",
          r"\bnot okay (with|to) (being )?record"]


def consent_check(transcript, first_words=400):
    """Looks at the first part of the transcript (about the first 2-3 minutes).

    Returns (status, reason). status is "confirmed", "objection" or "not confirmed".
    This is a helper for the chair, not a legal determination: California requires everyone's consent to record a
    confidential conversation, and the chair confirms it.
    """
    head = " ".join(transcript.split()[:first_words]).lower()
    if any(re.search(p, head) for p in OBJECT):
        return "objection", "Someone objected to being recorded near the start. Don't use this recording; take notes by hand."
    m = next((re.search(p, head) for p in ANNOUNCE if re.search(p, head)), None)
    if not m:
        return "not confirmed", "No recording announcement found near the start. The chair must confirm everyone agreed."
    after = head[m.end():m.end() + 600]
    agrees = sum(len(re.findall(p, after)) for p in AGREE)
    if agrees == 0:
        return "not confirmed", "The recording was announced, but no one is heard agreeing. The chair must confirm."
    return "confirmed", f"Recording announced near the start and {agrees} spoken agreement(s) heard. The chair still checks everyone agreed."


def chunk(text, max_words=3500, overlap=150):
    words = text.split()
    if len(words) <= max_words:
        return [text]
    out, i = [], 0
    while i < len(words):
        out.append(" ".join(words[i:i + max_words]))
        if i + max_words >= len(words):
            break
        i += max_words - overlap
    return out


SYSTEM = ("You write meeting minutes for a small organisation. Use only what was said in the transcript. Never invent "
          "names, numbers, votes or decisions. If something is unclear, write [unclear] rather than guessing. Write in "
          "plain English, in the past tense, and follow the template exactly.")


def notes_prompt(part, n, total):
    return (f"This is part {n} of {total} of a meeting transcript. List, in order: who was present (if said), each "
            "agenda item, every motion with who moved and seconded it and the vote, each decision, and every action item "
            "with the person and the date. Keep numbers and dates exactly as said.\n\nTRANSCRIPT PART:\n" + part)


def minutes_prompt(template, source, org="", meeting=""):
    head = f"Organisation: {org}\nMeeting: {meeting}\n" if org or meeting else ""
    return (head + "Write the minutes by filling in this template. Keep its headings. Remove a section only if nothing "
            "in the transcript belongs in it.\n\nTEMPLATE:\n" + template + "\n\nSOURCE (transcript or notes from it):\n" + source)


def strip_thinking(text):
    return re.sub(r"<think>.*?</think>", "", text or "", flags=re.S).strip()


def header(consent_status, consent_reason, audio_name, minutes_of_audio):
    flag = {"confirmed": "Consent: announced and agreed (chair to confirm).",
            "objection": "CONSENT: SOMEONE OBJECTED. Do not use these minutes from the recording.",
            "not confirmed": "CONSENT NOT CONFIRMED: the chair must confirm everyone agreed before using these minutes."}[consent_status]
    return (f"> **DRAFT for the chair to review and approve.** Made on this computer from `{audio_name}` "
            f"({minutes_of_audio:.0f} min of audio). Nothing was sent online.\n> {flag} {consent_reason}\n\n")
