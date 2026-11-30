---
name: yt-script
description: >-
  Write a YouTube video script from a raw idea - hook options off 23
  formulas (English or Khmer), scored, then the full spoken script with the retention beats
  marked. Use whenever the user wants a video script, a hook, an opening
  line, "what should I say", "write my next video", or is about to record
  and does not have the first fifteen seconds yet.
---

# yt-script

One idea into a script somebody finishes.

Two tools live in this folder and both actually run. Use them. Do not eyeball the hook.

```bash
python "<skill folder>/hookscore.py" hooks.txt           # rank your hook options (UTF-8 file, Khmer is fine)
python "<skill folder>/hookscore.py" --hook "one line"   # score a single one
python "<skill folder>/hookscore.py" --short hooks.txt   # a Short: the hook is the first 1-3 seconds
```

**Running the tools.** They live in this skill's folder - Claude Code shows it as the skill's base
directory when the skill loads. Use the full path, and `python` on Windows (`python3` there is
usually the Microsoft Store placeholder) or `python3` on Mac/Linux. Python 3.8+, no packages
needed. With `khmer-nltk` installed (`pip install khmer-nltk`) Khmer is split into real words;
without it every tool still works, a little more roughly.

## Before you write

1. Read `~/.claude/youtube/voice.md` if it exists. That is the user's voice profile: how they talk
   on camera, the words they never use, who they are talking to, what they will not claim. If it
   does not exist, ask for **three of their own videos**, read or transcribe them, infer the voice,
   and write the file. A script in the wrong voice is worse than no script, because they have to
   read it out loud.
2. Never invent a number, a result or a source. If a figure would strengthen it and you do not have
   one, ask for it or write the line without it.

## The shape

**The first 15 seconds is the whole job** (the first 1-3 seconds on a Short). It does three things or the video leaks: confirm the
click the title promised, open a question the viewer cannot close, and prove the payoff exists.

1. **Hook.** Write FIVE against [the 23 formulas](hooks.json), run them through `hookscore.py`,
   keep the top two, and show the user both with their scores. Never hand over one hook.
2. **The turn** (0:15-0:45). Say what the video is going to do, in one sentence, and start doing it.
   No channel intro, no "before we get started", no subscribe pitch. Those are the single most
   common cause of the 0:30 cliff.
3. **The body.** One idea per beat. Mark each beat with what is ON SCREEN, not just what is said -
   a talking head with nothing to look at is a podcast.
4. **The payoff.** Deliver the thing the hook promised, explicitly, and say that you are delivering
   it: "that is the prompt, it is in the description".
5. **The close.** One ask. Not three.

## Story, What If and animated channels

Two formulas are built for them: **The What If** (change one rule of the world, go straight to the
first thing it breaks) and **The Cold Open** (start at the most tense moment, then rewind). For a
faceless or animated video, `[ON SCREEN: ...]` is the shot - what the animation shows on that line.

## Khmer channels

If `voice.md` says the channel is in Khmer, write in Khmer from the start - spoken Khmer, not a
translation of English sentences. If the `khmer-language` skill is installed, follow it for
wording and captions; for an English draft, use `khmer-voiceover-translator`. Keep names,
places and technical terms the way the channel already says them.

## What to hand back

- the two best hooks with their scored panels
- the script, beat by beat, with `[ON SCREEN: ...]` on every beat
- the runtime estimate: 150 words per minute in English, about 14 characters a second in Khmer
- one line naming which formula the winning hook used and why it fits this idea

## The gate

Nothing here publishes. This skill writes and you publish. Every output ends in a block the user
copies, and the last line of every run is the question: **ship it, or change it?**
