---
name: yt-viral
description: >-
  Find what is actually working in the user's niche on YouTube and rank it
  by how far each video beat its own channel, then name the formula. Use for
  "what's working right now", "find viral videos in my niche", "why did this
  blow up", competitor research, or a swipe file.
---

# yt-viral

Raw view counts rank channel size, not ideas. This ranks by **multiple over each channel's own
median**, which is the only version of the question that is about the video.

```bash
python "<skill folder>/swipe.py" collected.json --min 2.0
python "<skill folder>/swipe.py" chanA.json chanB.json --shorts    # only Shorts
```

**Running the tools.** They live in this skill's folder - Claude Code shows it as the skill's base
directory when the skill loads. Use the full path, and `python` on Windows (`python3` there is
usually the Microsoft Store placeholder) or `python3` on Mac/Linux. Python 3.8+, no packages
needed. With `khmer-nltk` installed (`pip install khmer-nltk`) Khmer is split into real words;
without it every tool still works, a little more roughly.

## Collecting the input

You need at least **four videos per channel** or a median means nothing, and the tool will skip the
channel and tell you it did. Collect them however the user prefers. `yt-dlp` is fastest and the tool
reads its output directly - one file per channel:

```bash
yt-dlp --flat-playlist -J "https://www.youtube.com/@channel/videos" > chanA.json
yt-dlp --flat-playlist -J "https://www.youtube.com/@channel/shorts" > chanA_shorts.json
```

A hand-made list works too:

```json
[{"channel":"...","title":"...","views":412000,"url":"...","duration":613}]
```

Shorts are compared only with the same channel's Shorts and long videos only with its long videos -
a channel's Shorts often do many times its long-video views, and mixing them hides the real outliers.

For a Khmer channel, search the niche in English too. A topic that is an outlier in English and has
no good Khmer version yet is the best kind of idea there is.

**Read, do not scrape.** Public listings only, never a logged-in session, never the user's own
account credentials.

## Reading the output

The multiple is the signal. The formula line is a judgement about the TITLE, matched against
[the 23 formulas](../yt-script/hooks.json) - it is not a claim about why the video worked, and you
should say so when you present it.

What to hand back: the top five with their multiples, the formula each used, and the ONE structural
thing they share. Then the harder line - which of those the user could actually make this week, in
their voice, with what they have.

## The gate

Nothing here publishes. This skill writes and you publish. Every output ends in a block the user
copies, and the last line of every run is the question: **ship it, or change it?**
