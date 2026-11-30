#!/usr/bin/env python3
"""deadair.py - an edit decision list from a timestamped transcript.

    python deadair.py transcript.srt            # or .vtt (YouTube auto-captions work), or whisper .json
    python deadair.py transcript.srt --floor 0.35 --json

(Use `python3` on Mac/Linux.)

Finds three things and prints the cuts in time order:
  DEAD    gaps between spoken cues longer than the floor
  FILLER  cues that are only filler ("um", "so yeah", "basically", "អឺ", "អញ្ចឹង")
  REPEAT  a sentence restarted - the first attempt of the same opening is cut

Overlapping cuts are merged, so the total removed is never counted twice.

WHAT IT DOES NOT DO. It does not cut the file. It prints an EDL, the total it would remove, and the
runtime you would land on, and you apply it in whatever editor you use. Nothing here touches media.
"""
import argparse, json, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "yt-common"))
from textkit import utf8_stdio, load, parse_ts, tokens  # noqa: E402,F401  (load/parse_ts re-exported)

FILLER_ONLY = re.compile(r"^[\s,.!?។…-]*((um+|uh+|er+|ah+|so|okay|ok|right|yeah|like|anyway|basically|"
                         r"actually|you know|i mean|let me see|hold on|អឺ+|អ៊ឹ+ម*|អា+|អញ្ចឹង|ចឹង|ហ្នឹង)"
                         r"[\s,.!?។…-]*)+$", re.I)

def is_filler(t): return bool(FILLER_ONLY.match(t or ""))

def merge(cuts):
    """Merge overlapping cuts so 'removed' is real time, not double-counted time."""
    out = []
    for c in sorted(cuts, key=lambda c: (c["start"], c["end"])):
        if out and c["start"] < out[-1]["end"]:
            last = out[-1]
            last["end"] = max(last["end"], c["end"])
            if c["kind"] not in last["kind"].split("+"):
                last["kind"] += "+" + c["kind"]
            last["why"] += "; " + c["why"]
        else:
            out.append(dict(c))
    return out

def find_cuts(cues, floor=0.45):
    cuts = []
    for i, (s, e, t) in enumerate(cues):
        if is_filler(t):
            cuts.append({"kind": "FILLER", "start": s, "end": e, "why": t.strip()[:48]})
        if i:
            gap = s - cues[i - 1][1]
            if gap > floor:
                keep = floor / 2     # trim from the MIDDLE so both sides keep a breath
                cuts.append({"kind": "DEAD", "start": round(cues[i - 1][1] + keep, 3),
                             "end": round(s - keep, 3), "why": f"{gap:.2f}s gap"})
        # A restart is compared against the last cue that was actually SPEECH. Comparing against
        # the literal previous cue misses every retake with an "um" between the two attempts, which
        # is most of them.
        if t.strip() and not is_filler(t):
            j = i - 1
            while j >= 0 and (is_filler(cues[j][2]) or not cues[j][2].strip()): j -= 1
            if j >= 0:
                a1, b1 = tokens(cues[j][2])[:5], tokens(t)[:5]
                if len(a1) >= 3 and a1 == b1:
                    cuts.append({"kind": "REPEAT", "start": cues[j][0], "end": cues[j][1],
                                 "why": f'restart of "{" ".join(a1)}"'})
    return merge([c for c in cuts if c["end"] > c["start"]])

def main():
    utf8_stdio()
    ap = argparse.ArgumentParser(description="Edit decision list from a transcript.")
    ap.add_argument("transcript", nargs="?", help=".srt, .vtt or whisper .json")
    ap.add_argument("--floor", type=float, default=0.45, help="dead-air floor in seconds (default 0.45)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not a.transcript or not os.path.exists(a.transcript):
        if a.transcript: print(f"file not found: {a.transcript}", file=sys.stderr)
        print(__doc__); sys.exit(1)
    cues = load(a.transcript)
    if not cues: print("no cues found - is this an srt, vtt or whisper json?"); sys.exit(1)
    dur = cues[-1][1]
    cuts = find_cuts(cues, a.floor)
    removed = sum(c["end"] - c["start"] for c in cuts)
    if a.json:
        print(json.dumps({"source": a.transcript, "duration": dur, "cuts": cuts,
                          "removed": round(removed, 3), "out": round(dur - removed, 3)},
                         indent=1, ensure_ascii=False)); return
    print(f"\n  {a.transcript}   {dur:.2f}s in, {len(cues)} cues, dead-air floor {a.floor}s\n")
    for c in cuts:
        print(f"    {c['kind']:<7} {c['start']:8.2f} -> {c['end']:8.2f}   {c['end']-c['start']:5.2f}s   {c['why']}")
    pct = f" ({removed / dur * 100:.1f}% shorter)" if dur > 0 else ""
    print(f"\n  {len(cuts)} cuts, {removed:.2f}s removed, {dur - removed:.2f}s out{pct}\n")

if __name__ == "__main__":
    main()
