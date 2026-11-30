# YouTube Agent Skill for Claude

**11 Claude skills and 6 Python tools for running a YouTube channel, from the first idea to the
channel audit.**

Works in **English and Khmer (ភាសាខ្មែរ)**, for long videos and **Shorts**. Free and open source
(MIT). No signup, no API key, nothing to connect. The skills write the work and you publish it
yourself.

Works in **English and Khmer (ខ្មែរ)**, for **long videos and Shorts**, on **Windows, Mac and Linux**.

---

## What it does

| Stage | Skill | What you get |
| --- | --- | --- |
| Plan | `/yt-plan` | A weekly or monthly upload plan sized to the hours you actually have: one main video, one quick video and three Shorts. |
| Research | `/yt-viral` | The videos working in your niche, ranked by how far each one beat its own channel's median, with the formula it used. |
| Script | `/yt-script` | Five hooks built from [23 hook formulas](skills/yt-script/hooks.json) (English and Khmer patterns, including What If and Cold Open for story channels), each one scored, then the full spoken script with the retention beats marked. |
| Package | `/yt-package` | The title and the thumbnail text written as one pair, then checked for truncation, repeated words and vague wording. |
| Edit | `/yt-edit` | An edit decision list from your transcript: dead air, filler words and retakes, with timecodes. |
| Publish | `/yt-seo` | The description, the few tags worth adding, and the three searches this video should win. |
| Publish | `/yt-chapters` | Chapters made from a transcript and checked against YouTube's rules so they actually show up. |
| Repurpose | `/yt-shorts` | The Shorts already inside a long video, each with a new opening line. |
| Engage | `/yt-comment` | Comments sorted into four groups, replies written in your voice, and the one to pin. |
| Analyse | `/yt-retention` | Your retention export read for you: where the hook loses people, the sharp drops, and what to change. |
| Analyse | `/yt-audit` | A review of the whole channel that ends in **one** fix to make first. |

---

## Install

### Option 1: Ask Claude

Paste this into Claude Code:

```
https://github.com/kevin-kang-tido/YOUTUBE-AGENT-SKILL

Install this skill, then confirm /yt-script works.
```

### Option 2: Copy the skills yourself

```bash
git clone https://github.com/kevin-kang-tido/YOUTUBE-AGENT-SKILL.git
cp -r YOUTUBE-AGENT-SKILL/skills/yt-* ~/.claude/skills/
```

To use the skills in one project only, copy the folders into that project's `.claude/skills/`
folder instead.

### Option 3: Install as a plugin

```
/plugin marketplace add kevin-kang-tido/YOUTUBE-AGENT-SKILL
/plugin install youtube-agent
```

### No Claude Code?

Paste any single `SKILL.md` at the top of a Claude chat and it works as a mode. The Python tools
won't run there, so `/yt-script`, `/yt-retention` and `/yt-edit` lose most of their value. The
other skills work normally.

---

## Set up your voice (10 minutes)

Every skill reads one file that describes how you talk.

1. Copy [`templates/voice.md`](templates/voice.md) to `~/.claude/youtube/voice.md`.
2. Fill it in, or send Claude three of your own videos and say *"write my voice.md from these"*.

This matters more for YouTube than for written content, because you have to say the script out
loud.

---

## The Python tools

All six run on plain Python 3.8+ with no extra packages. On Windows use `python`; on Mac/Linux use
`python3`.

```bash
python skills/yt-script/hookscore.py --hook "one line"          # score a hook on 5 properties
python skills/yt-script/hookscore.py --short hooks.txt          # score Shorts hooks (first 1-3 s)
python skills/yt-package/title.py --title "..." --thumb "..."   # check a title + thumbnail pair
python skills/yt-edit/deadair.py transcript.srt                 # build an edit decision list
python skills/yt-chapters/chapters.py transcript.srt            # make checked chapters
python skills/yt-retention/retention.py retention.csv           # find where viewers left
python skills/yt-viral/swipe.py chanA.json chanB.json --min 2.0 # rank outlier videos (add --shorts)
```

- **Transcripts:** `.srt`, `.vtt` (including YouTube auto-captions) and Whisper `.json`.
- **Research input:** `yt-dlp --flat-playlist -J` output or a hand-made JSON list. Shorts are
  compared only with Shorts and long videos only with long videos.
- **Khmer:** every tool reads and prints UTF-8, so Khmer text, Khmer numerals and emoji work, even on
  Windows. Khmer has no spaces between words; for better word splitting, install the optional
  `khmer-nltk` package (`pip install khmer-nltk`). Without it, the tools still work.

### Run the tests

```bash
python -m unittest discover -s tests -v
```

---

## Project layout

```
youtube-agent-skill/
├── .claude-plugin/     # plugin and marketplace files
├── skills/
│   ├── yt-audit/
│   ├── yt-chapters/    # + chapters.py
│   ├── yt-common/      # textkit.py: shared UTF-8, Khmer and transcript helpers
│   ├── yt-comment/
│   ├── yt-common/      # textkit.py - shared UTF-8, English + Khmer text and transcript helpers (not a skill)
│   ├── yt-edit/        # + deadair.py
│   ├── yt-package/     # + title.py
│   ├── yt-plan/
│   ├── yt-retention/   # + retention.py
│   ├── yt-script/      # + hookscore.py, hooks.json
│   ├── yt-seo/
│   ├── yt-shorts/
│   └── yt-viral/       # + swipe.py
├── templates/
│   └── voice.md        # your voice profile template
└── tests/
    └── test_tools.py   # standard-library tests for every tool
```

---

## Limits

- **It never publishes.** Every skill ends with text you copy and a question: use it, or change it?
  You do the upload.
- **The hook score is a guide, not a prediction.** `hookscore.py` uses hand-set weights, tuned on
  real short-form English hooks from five channels. It tells weak hooks from real ones well, but it
  can't reliably tell a creator's hits from their misses. The Khmer panel uses the same five
  properties with Khmer cue words and has not been checked against Khmer view data. A low score
  means look again. A high score is not a promise.
- **If you copy skills one by one,** copy `yt-common/` too. The tools that read text need it, and
  `chapters.py` and `retention.py` also need `yt-edit/`.
- **The formula labels describe the words, not the results.** When `/yt-viral` says a title used
  a formula, that describes the title, not why the video got its views.
- **`/yt-viral` only reads public pages.** It never logs in as you or touches your passwords.
- **Tags barely matter**, and this pack tells you so.
- **No made-up numbers.** If a skill needs a figure it doesn't have, it asks you or leaves it out.

---

## Credits

Based on [youtube-agent-skill](https://github.com/Jakeschincariol/youtube-agent-skill) by Jake
Schincariol, used under the MIT License. This version adds Khmer support, Shorts modes, more
transcript formats, `yt-dlp` input, two new hook formulas and a test suite.

## License

[MIT](LICENSE). Use it, change it, share it.
