---
name: yt-package
description: >-
  Write and lint the title and thumbnail for a YouTube video as one pairing,
  checking truncation, duplication and vagueness before publish. Use for
  "title ideas", "what should I call this", "thumbnail text", "my CTR is
  bad", packaging, or any request to rename or repackage an existing video.
---

# yt-package

The title and the thumbnail are ONE unit. Writing them separately is why most packaging fails: the
thumbnail repeats the title, and half the click surface says the same thing twice.

```bash
python "<skill folder>/title.py" --title "..." --thumb "AI RAN IT"
python "<skill folder>/title.py" titles.txt --thumb "..."   # one per line, ranked (Khmer is fine)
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

## Rules the tool enforces, and why

- **60 characters** is where desktop search truncates, **40** is a mobile home feed. Both are
  reported because they fail differently: a desktop cut loses the tail, a mobile cut can lose the
  subject.
- **The thumbnail must not repeat the title.** Different words, same promise.
- **Three words maximum on the thumbnail.** At feed size a fourth word is a grey smear.
- **A number, a name or a date** beats every adjective available to you. Khmer numerals and
  spelled-out numbers count.
- **Two all-caps words is the ceiling** before a title reads as spam.

## Khmer titles

Khmer vowels and subscripts stack on their letter, so a Khmer title looks shorter than its character
count. The tool judges truncation on visible width - an estimate, so check Studio's preview too.
Thumbnail text in Khmer: two or three short words, in a heavy face (Koulen or Moul) with an outline.

## Write ten, keep two

Generate ten titles, run them all through `title.py`, show the user the top three with their scores
and the specific issue on each. For the winner, write the thumbnail brief: the expression, the
framing, the three words, and what the background has to do to hold contrast at feed size.

## The gate

Nothing here publishes. This skill writes and you publish. Every output ends in a block the user
copies, and the last line of every run is the question: **ship it, or change it?**
