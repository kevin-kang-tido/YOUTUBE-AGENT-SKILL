#!/usr/bin/env python3
"""title.py - lint a YouTube title and thumbnail pairing before you publish it. English or Khmer.

    python title.py --title "..." --thumb "AI RAN IT"
    python title.py titles.txt                 # one per line, ranked (UTF-8, Khmer is fine)
    python title.py titles.txt --thumb "..."   # every title against the same thumbnail text
    python title.py --title "..." --json

(Use `python3` on Mac/Linux.)

The pairing is the unit, not the title. A title that repeats the thumbnail text wastes half the
click surface, and that is the single most common mistake this checks for.

Length: YouTube truncates around 60 characters on desktop search and around 40 on a mobile home
feed. Both limits are reported because they are different failures - a desktop truncation loses the
tail, a mobile one can lose the subject. The hard limit (100) counts every character. Truncation is
judged on VISIBLE width, because Khmer vowels and subscripts stack on their letter and take no
space of their own; for Khmer that width is an estimate - check the real thing in Studio's preview.
"""
import argparse, json, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "yt-common"))
from textkit import (utf8_stdio, read_lines, tokens, has_khmer, numbers_in, count_terms,  # noqa: E402
                     visible_len, visible_cut, khmer_words_available, EN_STOP, KM_STOP)

DESKTOP, MOBILE, HARD = 60, 40, 100
VAGUE = {"amazing", "incredible", "insane", "crazy", "huge", "massive", "ultimate", "best", "powerful",
         "secret", "revolutionary", "mindblowing", "epic", "perfect", "complete", "everything"}
KM_VAGUE = ["អស្ចារ្យ", "ឆ្កួត", "ល្អបំផុត", "ខ្លាំងណាស់", "មិនគួរឲ្យជឿ", "មិនគួរអោយជឿ", "ពិសេសបំផុត"]
STOP = {"the", "a", "an", "of", "for", "to", "in", "on", "and", "or", "is", "are", "with", "your", "you",
        "my", "i", "this", "that", "it", "how", "what", "why"} | KM_STOP

def check(title, thumb=None):
    t = title.strip()
    n, vis = len(t), visible_len(t)
    km = has_khmer(t)
    issues, good = [], []
    width = f"{vis} visible" if vis != n else f"{n} characters"
    if n > HARD: issues.append(("length", f"{n} characters - YouTube's hard limit is {HARD}"))
    elif vis > DESKTOP: issues.append(("length", f"{width} - desktop search cuts near {DESKTOP}"))
    else: good.append(f"{width}, inside the {DESKTOP}-character desktop cut")
    if vis > MOBILE:
        head = visible_cut(t, MOBILE)
        issues.append(("mobile", f'a mobile feed shows about "{head}..." - check the subject survives'))
    caps = [w for w in t.split() if len(w) > 2 and w.isupper()]
    if len(caps) > 2: issues.append(("shouting", f"{len(caps)} all-caps words - two is the ceiling before it reads as spam"))
    elif caps: good.append(f"{len(caps)} all-caps word{'s' if len(caps) > 1 else ''} for emphasis")
    v = sorted({w for w in tokens(t) if w in VAGUE} | ({w for w in KM_VAGUE if w in t} if km else set()))
    if v: issues.append(("vague", f"{', '.join(v)} - swap for a number, a name or a date"))
    nums = numbers_in(t)
    if nums: good.append(f"carries a concrete figure ({', '.join(nums[:3])})")
    else: issues.append(("no-number", "no number or date - the most reliable single fix (a name or a place also works)"))
    if t.endswith("?"): good.append("open question in the title")
    front = [w for w in tokens(t)[:3] if w not in STOP]
    if not front: issues.append(("front-load", "the first three words are all filler - move the subject forward"))
    if thumb:
        tw = {w for w in tokens(t) if w not in STOP and w not in EN_STOP}
        hw = {w for w in tokens(thumb) if w not in STOP and w not in EN_STOP}
        shared = tw & hw
        if shared:
            issues.append(("duplicate", f"thumbnail repeats the title on {', '.join(sorted(shared))} - "
                                        "the thumbnail should say what the title does not"))
        else:
            good.append("thumbnail and title carry different words")
        if has_khmer(thumb) and not khmer_words_available():
            # without a Khmer word splitter, judge the thumbnail by width instead of word count
            if visible_len(thumb) > 16:
                issues.append(("thumb-length", f"{visible_len(thumb)} visible characters on the thumbnail - "
                                               "keep it to three short words at feed size"))
        elif len(tokens(thumb)) > 4:
            issues.append(("thumb-length", f"{len(tokens(thumb))} words on the thumbnail - three is the ceiling at feed size"))
    score = max(0, min(100, 100 - 14 * len(issues) + 4 * len(good)))
    return {"title": t, "chars": n, "visible": vis, "score": score,
            "issues": [list(i) for i in issues], "good": good}

def show(r):
    print(f'\n  "{r["title"]}"')
    w = f"{r['chars']} chars" + (f" ({r['visible']} visible)" if r["visible"] != r["chars"] else "")
    print(f"  {w}   score {r['score']}/100")
    for k, m in r["issues"]: print(f"    x  {k:<12} {m}")
    for m in r["good"]:      print(f"    ok              {m}")

def main():
    utf8_stdio()
    ap = argparse.ArgumentParser(description="Lint YouTube title + thumbnail text.")
    ap.add_argument("file", nargs="?", help="text file, one title per line")
    ap.add_argument("--title", action="append", help="a title to check (repeatable)")
    ap.add_argument("--thumb", help="the thumbnail text to pair with the title(s)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.title:
        titles = a.title
    elif a.file and os.path.exists(a.file):
        titles = read_lines(a.file)
    else:
        if a.file: print(f"file not found: {a.file}", file=sys.stderr)
        print(__doc__); sys.exit(1)
    rows = sorted((check(t, a.thumb) for t in titles), key=lambda r: -r["score"])
    if a.json: print(json.dumps(rows, indent=1, ensure_ascii=False)); return
    for r in rows: show(r)
    print()

if __name__ == "__main__":
    main()
