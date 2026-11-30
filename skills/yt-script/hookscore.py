#!/usr/bin/env python3
"""hookscore.py - score a YouTube hook before you waste a take on it. English or Khmer.

Five properties, 0-100 each, and a verdict that is 60% the mean and 40% the weakest one. The
weakest-link weighting is deliberate: a hook with four strong properties and one dead one is a hook
that leaks at the dead one, and averaging hides that.

    python hookscore.py hooks.txt            # one hook per line, ranked (UTF-8, Khmer is fine)
    python hookscore.py --hook "one line"    # score a single hook
    python hookscore.py --short hooks.txt    # Shorts: the hook is the first 1-3 seconds
    python hookscore.py --json hooks.txt     # machine-readable

(Use `python3` on Mac/Linux.)

WHAT THIS CAN AND CANNOT TELL YOU. The English panel was hand-tuned against real short-form hooks
(the first 15 seconds of auto-captions, best and worst by views across five channels): it separates
deliberately bad hooks from real ones well, and a creator's own hits from their own misses barely at
all. The Khmer panel uses the same five properties with Khmer cue words; it has not been calibrated
against Khmer view data. Treat a low score as a reason to look again, never a high score as a promise.
"""
import argparse, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "yt-common"))
from textkit import (utf8_stdio, read_lines, tokens, has_khmer, ascii_digits, count_terms,  # noqa: E402
                     spoken_seconds)

with open(os.path.join(HERE, "hooks.json"), encoding="utf-8") as _fh:
    FORMULAS = json.load(_fh)["hooks"]

# ---- English cues (matched on whole words, punctuation stripped)
FILLER = {"basically", "actually", "literally", "just", "really", "very", "so", "kind", "sort", "like",
          "guys", "hey", "welcome", "today", "video", "subscribe", "channel"}
VAGUE = {"amazing", "incredible", "insane", "crazy", "huge", "massive", "game", "changer", "secret",
         "powerful", "ultimate", "best", "revolutionary", "mind", "blowing", "unbelievable"}
CONCRETE = re.compile(r"(\$\d|\b\d[\d,.]*\s?(%|k\b|m\b|x\b|s\b|h\b)?|\b\d+\s?(second|minute|hour|day|week|month|year)s?\b)", re.I)
YOU = re.compile(r"\b(you|your|you're|youre|yourself)\b", re.I)
STAKE = re.compile(r"\b(lose|lost|wasting|waste|quit|fail|broke|cost|risk|stop|never|die|dying|dead)\b", re.I)
CURIOSITY = re.compile(r"\b(why|how|what|which|until|before|but|nobody|almost|except|reason|actually)\b", re.I)
CLOSED = re.compile(r"\b(because|so that|which means)\b", re.I)

# ---- Khmer cues (Khmer has no word gaps, so these are counted as terms, longest first)
KM_FILLER = ["សួស្តី", "ជម្រាបសួរ", "ជំរាបសួរ", "សូមស្វាគមន៍", "វីដេអូ", "ឆាណែល", "សាប់ស្ក្រាយ",
             "ចុចឡាយ", "អញ្ចឹង", "ថ្ងៃនេះ", "ពិតៗ"]
KM_VAGUE = ["អស្ចារ្យ", "ឆ្កួត", "ល្អបំផុត", "ខ្លាំងណាស់", "មិនគួរឲ្យជឿ", "មិនគួរអោយជឿ", "ពិសេសបំផុត"]
KM_YOU = ["អ្នក", "ឯង", "បងប្អូន", "ខ្លួនឯង"]
KM_STAKE = ["ស្លាប់", "បាត់បង់", "ខាតបង់", "ខាត", "គ្រោះថ្នាក់", "បរាជ័យ", "ឈប់", "កុំ", "ប្រយ័ត្ន", "វិនាស",
            "ភ័យខ្លាច", "ខូច", "ផុតពូជ", "ជាប់គុក", "អស់លុយ", "ឈឺ", "លិច", "ឆេះ"]
KM_CURIOSITY = ["ហេតុអ្វី", "ហេតុអី", "ម៉េច", "អ្វី", "ចុះបើ", "ប្រសិនបើ", "បើសិនជា", "ប៉ុន្តែ",
                "គ្មាននរណា", "គ្មានអ្នកណា", "មិនដែល", "អាថ៌កំបាំង", "សម្ងាត់", "ហេតុផល", "រហូតដល់",
                "លើកលែងតែ", "តើ", "ស្រាប់តែ"]
KM_CLOSED = ["ដោយសារតែ", "ដោយសារ", "ព្រោះតែ", "ព្រោះ", "ដូច្នេះ"]
KM_UNITS = re.compile(r"\d+\s?(ឆ្នាំ|ខែ|ថ្ងៃ|ម៉ោង|នាទី|វិនាទី|ដុល្លារ|រៀល|ភាគរយ|នាក់|គីឡូ|ម៉ែត្រ)")

def _clip(v): return max(0, min(100, round(v)))

def specificity(t, km):
    toks = tokens(t)
    if not toks: return 0
    d = ascii_digits(t)
    nums = len(CONCRETE.findall(d)) + (len(KM_UNITS.findall(d)) if km else 0)
    vague = sum(1 for x in toks if x in VAGUE) + (count_terms(t, KM_VAGUE) if km else 0)
    filler = sum(1 for x in toks if x in FILLER) + (count_terms(t, KM_FILLER) if km else 0)
    s = 34 + nums * 22 - vague * 16 - filler * 5
    if km:
        # Khmer has no capitals; a Latin word inside Khmer speech is almost always a name or a term.
        s += min(18, 6 * len(re.findall(r"[A-Za-z]{2,}", t)))
    else:
        # proper nouns that are not sentence-initial read as named things
        s += min(18, 6 * sum(1 for x in t.split()[1:] if x[:1].isupper()))
    return _clip(s)

def address(t, km):
    n = len(YOU.findall(t)) + (count_terms(t, KM_YOU) if km else 0)
    opening = " ".join(t.split()[:6]) if not km else t[:30]
    first = 30 if (YOU.search(opening) or (km and count_terms(opening, KM_YOU))) else 0
    return _clip(26 + n * 20 + first)

def stakes(t, km):
    d = ascii_digits(t)
    n = len(STAKE.findall(t)) + (count_terms(t, KM_STAKE) if km else 0)
    return _clip(22 + n * 26 + (14 if re.search(r"\d", d) else 0))

def curiosity(t, km):
    n = len(CURIOSITY.findall(t)) + (count_terms(t, KM_CURIOSITY) if km else 0)
    q = 18 if t.strip().endswith("?") else 0
    # a hook that resolves itself has no gap left
    closed = -18 if (CLOSED.search(t) or (km and count_terms(t, KM_CLOSED))) else 0
    return _clip(24 + n * 17 + q + closed)

def brevity(t, km, short=False):
    if km or short:
        # Judge by read-aloud time. Long video: 3.5-10 s is the band a spoken hook lands in.
        # Short: the swipe decision is made in the first 1-3 seconds, so 1.5-5 s.
        s = spoken_seconds(t)
        lo, hi = (1.5, 5.0) if short else (3.5, 10.0)
        if s <= 0: return 0
        if lo <= s <= hi: return 100
        if s < lo: return _clip(max(30, 100 - (lo - s) * 28))
        return _clip(max(10, 100 - (s - hi) * 17))
    n = len(tokens(t))
    if n == 0: return 0
    # 9-24 words is the band a spoken hook lands in at ~150wpm inside 10 seconds
    if 9 <= n <= 24: return 100
    if n < 9: return max(30, 100 - (9 - n) * 11)
    return max(10, 100 - (n - 24) * 7)

PROPS = ["SPECIFICITY", "ADDRESS", "STAKES", "CURIOSITY", "BREVITY"]

def classify(t, formulas=FORMULAS):
    """Best-matching formula for a line of text, by number of patterns hit."""
    d = ascii_digits(t).strip()
    km = has_khmer(d)
    best, hits, top = None, 0, 0.0
    for f in formulas:
        pats = f.get("match", []) + (f.get("match_km", []) if km else [])
        matched = [p for p in pats if re.search(p, d, re.I)]
        # On a tie, a pattern anchored to the OPENING words wins: how a hook starts is what kind it is.
        s = len(matched) + (0.5 if any(p.startswith("^") for p in matched) else 0)
        if matched and s > top: best, hits, top = f, len(matched), s
    return (best["name"] if best else "Unclassified"), hits

def score(t, short=False):
    km = has_khmer(t)
    parts = {"SPECIFICITY": specificity(t, km), "ADDRESS": address(t, km), "STAKES": stakes(t, km),
             "CURIOSITY": curiosity(t, km), "BREVITY": brevity(t, km, short)}
    vals = list(parts.values())
    verdict = round(0.6 * (sum(vals) / len(vals)) + 0.4 * min(vals))
    name, hits = classify(t)
    return parts, verdict, name, hits

def band(v): return "STRONG" if v >= 72 else "WORKABLE" if v >= 55 else "WEAK"

FIX = {
 "SPECIFICITY": "swap one adjective for a number, a name, a place or a date",
 "ADDRESS": "say 'you' (Khmer: អ្នក / បងប្អូន) in the first six words",
 "STAKES": "name what it costs - what is lost, broken or at risk",
 "CURIOSITY": "cut the half of the sentence that answers itself",
 "BREVITY": "read it out loud and stop where you run out of breath",
}
FIX_SHORT = {"BREVITY": "a Short is decided in 1-3 seconds - say the strangest part first, the rest later"}

def report(r, short):
    t = r["hook"]
    print(f"\n  {t}")
    print(f"  {'-' * min(72, max(20, len(t)))}")
    for k, v in r["properties"].items():
        print(f"    {k:<12} {v:3d}  {'#' * (v // 5)}")
    print(f"    {'VERDICT':<12} {r['verdict']:3d}  {r['band']}")
    hits = r["matched"]
    print(f"    formula      {r['formula']}" + (f"  ({hits} pattern{'s' if hits != 1 else ''} matched)" if hits
          else "  (no formula matched - that is usually a summary, not a hook)"))
    low = min(r["properties"], key=r["properties"].get)
    tip = (FIX_SHORT.get(low) if short else None) or FIX[low]
    print(f"    weakest      {low} - {tip}")
    print(f"    read-aloud   ~{r['seconds']:.1f}s")

def main():
    utf8_stdio()
    ap = argparse.ArgumentParser(description="Score YouTube hooks (English or Khmer).")
    ap.add_argument("file", nargs="?", help="text file, one hook per line")
    ap.add_argument("--hook", action="append", help="score this line (repeatable)")
    ap.add_argument("--short", action="store_true", help="score as a Shorts hook (first 1-3 seconds)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.hook:
        lines = a.hook
    elif a.file and os.path.exists(a.file):
        lines = read_lines(a.file)
    else:
        if a.file: print(f"file not found: {a.file}", file=sys.stderr)
        print(__doc__); sys.exit(1)
    out = []
    for t in lines:
        parts, verdict, name, hits = score(t, a.short)
        out.append({"hook": t.strip(), "properties": parts, "verdict": verdict, "band": band(verdict),
                    "formula": name, "matched": hits, "seconds": round(spoken_seconds(t), 1),
                    "language": "km" if has_khmer(t) else "en"})
    out.sort(key=lambda r: -r["verdict"])
    if a.json:
        print(json.dumps(out, indent=1, ensure_ascii=False)); return
    for r in out: report(r, a.short)
    if len(out) > 1:
        print(f"\n  winner: {out[0]['hook']}  ({out[0]['verdict']}, {out[0]['band']})")
    print()

if __name__ == "__main__":
    main()
