---
name: yt-edit
description: >-
  Turn a raw recording's transcript into an edit decision list - dead air,
  filler cues and retakes, with timecodes. Use for "edit this", "cut the
  dead space", "tighten this video", "I rambled", or any request to shorten
  footage from a transcript.
---

# yt-edit

An edit decision list from a timestamped transcript. It prints the cuts. You apply them.

```bash
python "<skill folder>/deadair.py" transcript.srt         # srt, vtt (YouTube auto-captions) or whisper json
python "<skill folder>/deadair.py" transcript.srt --floor 0.35 --json
```

**Running the tools.** They live in this skill's folder - Claude Code shows it as the skill's base
directory when the skill loads. Use the full path, and `python` on Windows (`python3` there is
usually the Microsoft Store placeholder) or `python3` on Mac/Linux. Python 3.8+, no packages
needed. With `khmer-nltk` installed (`pip install khmer-nltk`) Khmer is split into real words;
without it every tool still works, a little more roughly.

No transcript yet? Ask for one, or produce one first - `whisper`, `faster-whisper`, or the caption
track YouTube generates on an unlisted upload all work. Do not guess at timings.

## What it finds

- **DEAD** - gaps longer than the floor, trimmed from the MIDDLE so both sides keep a breath.
  Cutting flush against speech is what makes a tightened take sound gasping.
- **FILLER** - cues that are nothing but "um", "so yeah", "basically".
- **REPEAT** - a sentence restarted. Compared against the last cue that was actually speech, not
  the literal previous cue, because most retakes have an "um" between the two attempts.

## Generated narration

A voice-over made by a TTS or voice-clone tool has no ums or retakes, so FILLER and REPEAT find
nothing. DEAD still matters: long gaps between generated parts are what make it sound glued together.

## What it will not do

It does not touch media. It has no opinion about your B-roll. A 40% cut on the report is a 40% cut
of SPEECH, and if the video has a long silent demo in it that number is wrong - check the report
against the footage before you trust the runtime at the bottom.

## The gate

Nothing here publishes. This skill writes and you publish. Every output ends in a block the user
copies, and the last line of every run is the question: **ship it, or change it?**
