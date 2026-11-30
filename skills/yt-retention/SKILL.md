---
name: yt-retention
description: >-
  Read a YouTube Studio audience-retention export and find where viewers
  actually leave, then say what to change. Use for "why do people stop
  watching", "my retention is bad", a pasted retention chart or CSV, or "fix
  my pacing".
---

# yt-retention

The retention graph is the only honest feedback YouTube gives you. Almost nobody exports it.

```bash
python "<skill folder>/retention.py" retention.csv --duration 600
python "<skill folder>/retention.py" retention.csv --transcript voiceover.srt   # what was said at each drop
python "<skill folder>/retention.py" retention.csv --duration 58 --short        # a Short
```

**Running the tools.** They live in this skill's folder - Claude Code shows it as the skill's base
directory when the skill loads. Use the full path, and `python` on Windows (`python3` there is
usually the Microsoft Store placeholder) or `python3` on Mac/Linux. Python 3.8+, no packages
needed. With `khmer-nltk` installed (`pip install khmer-nltk`) Khmer is split into real words;
without it every tool still works, a little more roughly.

The video length comes from `--duration`, or from the transcript's last cue. A video of three minutes
or less is read as a Short (3-second hook window) unless you pass `--long`. A `voiceover.srt` from the
voice tools is the best transcript there is - it is the exact script, with exact times.

Getting the file: Studio -> a video -> Analytics -> Engagement -> the audience-retention chart ->
the download icon -> "Audience retention".

## Three different problems

- **HOOK LEAK** - what is lost in the first 30 seconds (3 on a Short). Under 25% is healthy. This is always the
  first thing to fix and it is always the first fifteen seconds of script, never the edit.
- **CLIFFS** - single steep drops. A cliff is a moment: a topic change with no signposting, a
  sponsor read, a long setup. With `--transcript` the tool prints what was being said there, which
  is what makes the report actionable instead of interesting.
- **SLIDE** - the steady bleed across the middle. A flat slide is pacing. The fix is cutting, not
  rewriting.
- **REWATCH** - where the curve goes UP: people scrubbed back to see something again, or a Short
  looped. That moment is what the video is really about - put it earlier, or build the next one on it.

## What to hand back

Name the single biggest leak and one change for it. Not a list of five. Then, only if asked, the
rest. And if the hook leak is healthy and the slide is flat, say the video is fine and the problem
is packaging - send them to `/yt-package`.

## The gate

Nothing here publishes. This skill writes and you publish. Every output ends in a block the user
copies, and the last line of every run is the question: **ship it, or change it?**
