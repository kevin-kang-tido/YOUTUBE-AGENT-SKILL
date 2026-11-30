#!/usr/bin/env python3
"""retention.py - read a YouTube Studio audience-retention export and find the leaks.

    python retention.py retention.csv
    python retention.py retention.csv --transcript voiceover.srt   # names what was said at each drop
    python retention.py retention.csv --duration 58 --short        # a Short
    python retention.py retention.csv --json

(Use `python3` on Mac/Linux.)

Get the file from Studio: a video -> Analytics -> Engagement -> the audience-retention chart ->
the download icon. Two columns: a position (percent of the video, or seconds) and the percentage
still watching. The axis is read from the header; if the header does not say, it is guessed and
the report tells you so - force it with --axis percent|seconds.

The video length comes from --duration, or from the transcript (its last cue) when one is given.
A video of 3 minutes or less is treated as a Short unless you pass --long.

It reports four things, because they are different problems with different fixes:
  HOOK LEAK    what you lost in the opening - 30 s on a long video, 3 s on a Short
  CLIFFS       single steep drops after the hook - a specific moment people left at
  SLIDE        the steady bleed rate across the middle (the last 5% - the end screen - is ignored)
  REWATCH      spots where the curve RISES - people scrubbed back or a Short looped

With --transcript it prints what was being said at each cliff, which is the only version of this
report you can act on without scrubbing the video yourself. A voiceover.srt from the voice tools
works directly.
"""
import argparse, csv, json, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "yt-common"))
from textkit import utf8_stdio, load  # noqa: E402

SHORT_MAX = 180.0   # YouTube Shorts can be up to 3 minutes

def _num(c):
    c = c.strip().replace("%", "").replace(",", "")
    try: return float(c)
    except ValueError: return None

def load_csv(path):
    rows, header = [], None
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as fh:
        for r in csv.reader(fh):
            vals = [v for v in (_num(c) for c in r) if v is not None]
            if len(vals) >= 2:
                rows.append((vals[0], vals[1]))
            elif header is None and any(c.strip() for c in r) and not rows:
                header = r
    rows.sort()
    return rows, header

def detect_axis(header, xs, dur):
    """-> (axis, guessed). axis is 'percent' or 'seconds'."""
    first = (header[0] if header else "").lower()
    if "%" in first or "percent" in first or "ratio" in first or "ភាគរយ" in first:
        return "percent", False
    if any(k in first for k in ("second", "sec", "time", "(s)", "វិនាទី")):
        return "seconds", False
    top = max(xs)
    if dur and abs(top - dur) <= max(2.0, 0.05 * dur) and abs(dur - 100) > 3:
        return "seconds", False
    if top > 100.5:
        return "seconds", False
    return "percent", True       # 0-100 with no header to say which: the common Studio export

def main():
    utf8_stdio()
    ap = argparse.ArgumentParser(description="Find where viewers leave, from a retention export.")
    ap.add_argument("csv", nargs="?", help="the audience-retention CSV from YouTube Studio")
    ap.add_argument("--transcript", help=".srt / .vtt / whisper .json (voiceover.srt works)")
    ap.add_argument("--duration", type=float, help="video length in seconds")
    ap.add_argument("--axis", choices=["auto", "percent", "seconds"], default="auto")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--short", action="store_true", help="treat as a Short (3 s hook window)")
    g.add_argument("--long", action="store_true", help="treat as a long video (30 s hook window)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not a.csv or not os.path.exists(a.csv):
        if a.csv: print(f"file not found: {a.csv}", file=sys.stderr)
        print(__doc__); sys.exit(1)
    rows, header = load_csv(a.csv)
    if len(rows) < 8: print("could not read at least 8 data points from that csv"); sys.exit(1)
    xs = [r[0] for r in rows]; ys = [r[1] for r in rows]
    notes = []

    # ratios (0-1) -> percent
    if max(xs) <= 1.0001: xs = [x * 100 for x in xs]
    if max(ys) <= 2.0: ys = [y * 100 for y in ys]

    cues = []
    if a.transcript:
        if os.path.exists(a.transcript): cues = load(a.transcript)
        else: notes.append(f"transcript not found: {a.transcript}")
    dur = a.duration
    if a.axis == "auto":
        axis, guessed = detect_axis(header, xs, dur)
        if guessed: notes.append(f"axis guessed as {axis} (the header did not say) - pass --axis if that is wrong")
    else:
        axis = a.axis
    if not dur and axis == "seconds": dur = max(xs)
    if not dur and cues:
        dur = cues[-1][1]
        notes.append(f"length taken from the transcript ({dur:.0f}s) - pass --duration if the video is longer")
    short = a.short or (not a.long and dur is not None and dur <= SHORT_MAX)

    def secs(x):  # axis position -> seconds, or None when unknowable
        if axis == "seconds": return x
        return x / 100.0 * dur if dur else None
    def unit(seconds, pct_fallback):  # a window in seconds -> axis units
        if axis == "seconds": return seconds
        return seconds / dur * 100 if dur else pct_fallback

    hook_s = 3.0 if short else 30.0
    cutoff = unit(hook_s, 5.0 if short else 10.0)
    end_zone = max(xs) - (max(xs) - min(xs)) * 0.05
    start = ys[0] or 100.0
    hook_end = min((y for x, y in zip(xs, ys) if x <= cutoff), default=start)
    hook_leak = start - hook_end

    steps = []   # (rate per axis unit, x0, x1, lost)
    for i in range(1, len(xs)):
        d = ys[i - 1] - ys[i]
        span = (xs[i] - xs[i - 1]) or 1
        steps.append((d / span, xs[i - 1], xs[i], d))
    middle = [s for s in steps if s[1] >= cutoff and s[2] <= end_zone]
    cliff_steps = sorted((s for s in middle if s[3] > 0.8), reverse=True)[:5]
    cliffs = [{"from": round(x0, 2), "to": round(x1, 2), "lost": round(d, 2),
               "at_seconds": round(secs(x0), 1) if secs(x0) is not None else None}
              for _, x0, x1, d in sorted(cliff_steps, key=lambda s: s[1])]
    rest = [s for s in middle if s not in cliff_steps]
    rate = sum(s[0] for s in rest) / len(rest) if rest else 0.0
    if dur:
        per_s = rate if axis == "seconds" else rate * 100.0 / dur
        slide, slide_unit = (per_s * 10, "per 10 s") if short else (per_s * 60, "per minute")
    else:
        slide, slide_unit = rate * 10, "per 10% of the video"
    rises = sorted((s for s in steps if s[3] < -1.0), key=lambda s: s[3])[:3]
    rewatch = [{"at": round(x1, 2), "gained": round(-d, 2),
                "at_seconds": round(secs(x1), 1) if secs(x1) is not None else None}
               for _, x0, x1, d in rises]

    said = {}
    if cues:
        win = 1.5 if short else 4.0
        for c in cliffs + rewatch:
            t = c["at_seconds"]
            if t is None: continue
            near = [q[2] for q in cues if q[0] <= t + win and q[1] >= t - win]
            said[str(t)] = " ".join(near)[:140]
        if any(c["at_seconds"] is None for c in cliffs):
            notes.append("cannot line the transcript up without the video length - pass --duration")

    out = {"points": len(rows), "axis": axis, "duration": dur, "short": short,
           "hook_window_s": hook_s, "start": start, "hook_leak": round(hook_leak, 2), "end": ys[-1],
           "cliffs": cliffs, "slide": round(slide, 2), "slide_unit": slide_unit,
           "rewatch": rewatch, "said": said, "notes": notes}
    if a.json: print(json.dumps(out, indent=1, ensure_ascii=False)); return

    kind = "Short" if short else "long video"
    length = f", {dur:.0f}s" if dur else ""
    print(f"\n  {a.csv}   {len(rows)} points   {start:.1f}% -> {ys[-1]:.1f}%   ({kind}{length})\n")
    verdict = "healthy" if hook_leak < 25 else "leaking" if hook_leak < 40 else "severe"
    print(f"  HOOK LEAK   {hook_leak:.1f}% lost in the first {hook_s:.0f}s   [{verdict}]")
    print(f"              rule of thumb: under 25 is healthy. Compare against your own other "
          f"{'Shorts' if short else 'videos'}.\n")
    def where(c, key):
        return f"{c['at_seconds']:.0f}s" if c["at_seconds"] is not None else f"{c[key]}%"
    def quote(c):
        q = said.get(str(c["at_seconds"]), "")
        return f'   "{q}"' if q else ""
    print("  CLIFFS      the moments people actually left (after the hook, before the end screen)")
    for c in cliffs:
        print(f"    -{c['lost']:5.1f}%  at {where(c, 'from'):>8}{quote(c)}")
    if not cliffs: print("    none steeper than 0.8% - the loss is all slide, not moments")
    print(f"\n  SLIDE       {slide:.2f}% {slide_unit} across the middle")
    print("              a steady slide is pacing, not content. Cut the middle, do not rewrite it.")
    if rewatch:
        print("\n  REWATCH     the curve went UP here - people scrubbed back" + (" or the Short looped" if short else ""))
        for c in rewatch:
            print(f"    +{c['gained']:5.1f}%  at {where(c, 'at'):>8}{quote(c)}")
    for n in notes: print(f"\n  note: {n}")
    print()

if __name__ == "__main__":
    main()
