#!/usr/bin/env python3
"""chapters.py - YouTube chapters from a timestamped transcript. English or Khmer.

    python chapters.py transcript.srt            # or .vtt / whisper .json / voiceover.srt
    python chapters.py transcript.srt --target 8 --json

(Use `python3` on Mac/Linux.)

Prints a description block you can paste straight under a video. YouTube's own rules, enforced here
rather than assumed: the list must start at 0:00, needs at least three entries, and each chapter
must be at least 10 seconds long. A block that breaks any of those silently does not become
chapters, which is why this checks instead of trusting.

Boundaries come from the gaps - the pauses you actually took between sections - scored by how long
the pause was and how much the vocabulary changes across it. Khmer vocabulary is compared word by
word with khmer-nltk installed, and by syllable pairs without it. Draft titles are the topic words
(English) or the chapter's opening words (Khmer). Either way it is a first draft you retitle.
"""
import argparse, json, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "yt-common"))
from textkit import utf8_stdio, load, content_words, has_khmer, tokens, visible_cut  # noqa: E402

MIN = 10.0   # YouTube's minimum chapter length, seconds

def mmss(t):
    t = int(t); h, m, s = t // 3600, (t % 3600) // 60, t % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"

def draft_title(text):
    if has_khmer(text):
        # Khmer topic words out of context read as noise; the opening words are a better draft.
        return visible_cut(text.strip(), 28) + "…"
    kw = sorted(content_words(text), key=lambda w: (-tokens(text).count(w), w))
    return " ".join(w.capitalize() for w in kw[:3]) or "Section"

def chapterise(cues, target=7):
    dur = cues[-1][1]
    words = [content_words(c[2]) for c in cues]      # split each cue once; Khmer splitting is slow
    cand = []
    for i in range(1, len(cues)):
        gap = max(0.0, cues[i][0] - cues[i - 1][1])
        kb = set().union(*words[max(0, i - 12):i])
        ka = set().union(*words[i:i + 12])
        shift = 1 - (len(kb & ka) / len(kb | ka)) if (kb | ka) else 0
        cand.append((gap * 1.6 + shift * 3.2, cues[i][0], i))
    cand.sort(reverse=True)
    picked = [0.0]
    for _, t, i in cand:
        if len(picked) >= target: break
        if all(abs(t - p) >= MIN for p in picked) and dur - t >= MIN:
            picked.append(t)
    picked.sort()
    chapters = []
    for n, t in enumerate(picked):
        end = picked[n + 1] if n + 1 < len(picked) else dur
        text = " ".join(c[2] for c in cues if c[0] >= t and c[1] <= end)
        chapters.append({"start": round(t, 2), "label": mmss(t), "draft_title": draft_title(text),
                         "seconds": round(end - t, 2)})
    ok = len(chapters) >= 3 and chapters[0]["start"] == 0 and all(c["seconds"] >= MIN for c in chapters)
    return chapters, ok

def main():
    utf8_stdio()
    ap = argparse.ArgumentParser(description="YouTube chapters from a transcript.")
    ap.add_argument("transcript", nargs="?", help=".srt, .vtt or whisper .json")
    ap.add_argument("--target", type=int, default=7, help="how many chapters to aim for (default 7)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not a.transcript or not os.path.exists(a.transcript):
        if a.transcript: print(f"file not found: {a.transcript}", file=sys.stderr)
        print(__doc__); sys.exit(1)
    cues = load(a.transcript)
    if len(cues) < 6: print("too few cues to chapter"); sys.exit(1)
    chapters, ok = chapterise(cues, a.target)
    if a.json:
        print(json.dumps({"valid": ok, "chapters": chapters}, indent=1, ensure_ascii=False)); return
    print()
    for c in chapters: print(f"  {c['label']} {c['draft_title']}")
    print(f"\n  {len(chapters)} chapters"
          f"{'' if ok else '  -- INVALID: YouTube needs 3+, a 0:00 first entry and 10s minimum each'}")
    print("  Retitle every line before pasting. These are draft words, not your words.\n")

if __name__ == "__main__":
    main()
