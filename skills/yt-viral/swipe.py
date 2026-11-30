#!/usr/bin/env python3
"""swipe.py - rank collected videos by how far each beat its OWN channel, then name the formula.

    python swipe.py collected.json
    python swipe.py chanA.json chanB.json --min 2.0 --json
    python swipe.py collected.json --shorts           # only Shorts   (--long: only long videos)

(Use `python3` on Mac/Linux.)

Input - any of these, one or many files:
  * yt-dlp:  yt-dlp --flat-playlist -J "https://www.youtube.com/@channel/videos" > chanA.json
             yt-dlp --flat-playlist -J "https://www.youtube.com/@channel/shorts" > chanA_shorts.json
             (or the channel root URL - its Videos and Shorts tabs are both read)
  * yt-dlp -j output (one JSON object per line)
  * a list you collected by hand:
        [{"channel":"Some Channel","title":"...","views":412000,"url":"...","duration":613}, ...]

Raw view counts rank channel size, not ideas. A 400k video on a 2M-subscriber channel is a normal
Tuesday; a 400k video on a channel whose median is 30k is the thing worth studying. So every video
is scored as a MULTIPLE OF ITS OWN CHANNEL'S MEDIAN - and Shorts are compared only with that
channel's Shorts, long videos only with its long videos, because the two live on different scales.
A median needs at least four videos to mean anything; thinner groups are skipped and listed.

The formula comes from skills/yt-script/hooks.json (English and Khmer patterns), matched against
the TITLE. It is a judgement about the words on screen, not a claim about why the video worked.
"""
import argparse, json, os, re, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "yt-common"))
sys.path.insert(0, os.path.join(HERE, "..", "yt-script"))
from textkit import utf8_stdio, read_text  # noqa: E402
from hookscore import classify            # noqa: E402

SHORT_MAX = 180

def _records(path):
    raw = read_text(path).strip()
    try:
        return [json.loads(raw)]
    except json.JSONDecodeError:
        out = []
        for line in raw.splitlines():
            line = line.strip()
            if line:
                try: out.append(json.loads(line))
                except json.JSONDecodeError: pass
        return out

def flatten(obj, channel=None):
    """yt-dlp playlists (with nested channel tabs), lists, {"videos": [...]} -> flat video dicts."""
    if isinstance(obj, list):
        for o in obj: yield from flatten(o, channel)
        return
    if not isinstance(obj, dict): return
    ch = obj.get("channel") or obj.get("uploader") or channel
    if "entries" in obj or "videos" in obj:
        for o in obj.get("entries") or obj.get("videos") or []:
            yield from flatten(o, ch)
        return
    yield obj, ch

def normalise(v, ch):
    views = v.get("views", v.get("view_count"))
    url = v.get("url") or v.get("webpage_url") or ""
    if url and not url.startswith("http") and v.get("id"):
        url = f"https://www.youtube.com/watch?v={v['id']}"
    elif not url and v.get("id"):
        url = f"https://www.youtube.com/watch?v={v['id']}"
    dur = v.get("duration")
    if "/shorts/" in url or (isinstance(dur, (int, float)) and dur <= SHORT_MAX):
        kind = "short"
    else:
        kind = "long"
    return {"channel": v.get("channel") or v.get("uploader") or ch or "?",
            "title": v.get("title") or "", "views": views, "url": url, "duration": dur, "kind": kind}

def main():
    utf8_stdio()
    ap = argparse.ArgumentParser(description="Outliers by multiple over their own channel's median.")
    ap.add_argument("files", nargs="*", help="collected .json files (yt-dlp or hand-made)")
    ap.add_argument("--min", type=float, default=1.5, help="minimum multiple to show (default 1.5)")
    ap.add_argument("--top", type=int, default=25, help="how many to print (default 25)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--shorts", action="store_true", help="only Shorts")
    g.add_argument("--long", action="store_true", help="only long videos")
    ap.add_argument("--mix", action="store_true", help="do not separate Shorts from long videos")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    files = [f for f in a.files if os.path.exists(f)]
    missing = [f for f in a.files if not os.path.exists(f)]
    if not files:
        for f in missing: print(f"file not found: {f}", file=sys.stderr)
        print(__doc__); sys.exit(1)

    vids, no_views = [], 0
    for f in files:
        for rec in _records(f):
            for v, ch in flatten(rec):
                n = normalise(v, ch)
                if n["views"] is None: no_views += 1; continue
                n["views"] = float(n["views"] or 0)
                vids.append(n)
    if a.shorts: vids = [v for v in vids if v["kind"] == "short"]
    if a.long: vids = [v for v in vids if v["kind"] == "long"]
    seen, uniq = set(), []
    for v in vids:                       # the same video collected twice counts once
        key = v["url"] or (v["channel"], v["title"])
        if key not in seen: seen.add(key); uniq.append(v)
    vids = uniq

    groups = {}
    for v in vids:
        groups.setdefault((v["channel"], "all" if a.mix else v["kind"]), []).append(v)
    out, thin = [], []
    for (ch, kind), vs in groups.items():
        if len(vs) < 4:
            thin.append((ch, kind, len(vs))); continue
        med = statistics.median(v["views"] for v in vs)
        for v in vs:
            m = v["views"] / med if med else 0
            out.append({"channel": ch, "kind": v["kind"], "title": v["title"], "views": int(v["views"]),
                        "median": int(med), "multiple": round(m, 2),
                        "formula": classify(v["title"])[0], "url": v["url"]})
    out = sorted((r for r in out if r["multiple"] >= a.min), key=lambda r: -r["multiple"])
    if a.json:
        print(json.dumps({"outliers": out, "skipped_thin_groups": thin, "no_view_count": no_views},
                         indent=1, ensure_ascii=False)); return

    chans = {v["channel"] for v in vids}
    print(f"\n  {len(vids)} videos across {len(chans)} channels, outliers at {a.min}x or better\n")
    for r in out[:a.top]:
        tag = "S" if r["kind"] == "short" else " "
        print(f"    {r['multiple']:5.2f}x {tag} {r['views']:>11,}  vs {r['median']:>9,} median   "
              f"{r['channel'][:22]:<22} {r['title'][:60]}")
        print(f"                {r['formula']}   {r['url']}")
    if not out: print("    nothing cleared the threshold - collect more per channel or lower --min")
    if thin:
        print(f"\n  skipped {len(thin)} group(s) with under 4 videos - a median off one or two videos is not")
        print("  a median: " + ", ".join(f"{c} {k} ({n})" for c, k, n in thin[:6]))
    if no_views:
        print(f"\n  {no_views} entries had no view count and were left out - re-collect those with "
              "`yt-dlp -j` instead of --flat-playlist")
    counts = {}
    for r in out: counts[r["formula"]] = counts.get(r["formula"], 0) + 1
    if counts:
        print("\n  formulas among the outliers")
        for f, n in sorted(counts.items(), key=lambda x: -x[1]):
            print(f"    {n:2d}x  {f}")
    if not a.mix and any(r["kind"] == "short" for r in out):
        print("\n  S = Short, compared only with that channel's other Shorts")
    print()

if __name__ == "__main__":
    main()
