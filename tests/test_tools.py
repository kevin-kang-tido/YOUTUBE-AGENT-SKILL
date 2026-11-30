#!/usr/bin/env python3
"""Tests for the six tools and the shared text kit. Standard library only.

    python -m unittest discover -s tests -v        (python3 on Mac/Linux)
"""
import json, os, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SK = os.path.join(ROOT, "skills")
sys.path.insert(0, os.path.join(SK, "yt-common"))
import textkit  # noqa: E402

def run(tool, *args):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    p = subprocess.run([sys.executable, os.path.join(SK, tool), *args], capture_output=True,
                       env=env, encoding="utf-8", errors="replace")
    return p.returncode, p.stdout, p.stderr

def runj(tool, *args):
    code, out, err = run(tool, *args, "--json")
    assert code == 0, err or out
    return json.loads(out)

def srt(cues):
    def ts(t):
        h, r = divmod(t, 3600); m, s = divmod(r, 60)
        return f"{int(h):02d}:{int(m):02d}:{s:06.3f}".replace(".", ",")
    return "\n".join(f"{i}\n{ts(a)} --> {ts(b)}\n{t}\n" for i, (a, b, t) in enumerate(cues, 1))

class Tmp(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
    def write(self, name, text):
        p = os.path.join(self.d, name)
        with open(p, "w", encoding="utf-8", newline="\n") as fh: fh.write(text)
        return p

class TextKit(unittest.TestCase):
    def test_punctuation_does_not_change_words(self):
        self.assertEqual(textkit.tokens("This is amazing."), textkit.tokens("This is amazing"))
    def test_khmer_numerals(self):
        self.assertEqual(textkit.numbers_in("វិធី ៥ យ៉ាង"), ["5"])
    def test_khmer_is_split(self):
        self.assertGreater(len(textkit.tokens("ចុះបើផែនដីឈប់វិល")), 2)
    def test_clusters_fallback(self):
        self.assertEqual(textkit.clusters("ផែនដី"), ["ផែ", "ន", "ដី"])
    def test_visible_len_khmer_is_shorter(self):
        t = "ចុះបើផែនដីឈប់វិល"
        self.assertLess(textkit.visible_len(t), len(t))

class Loader(Tmp):
    def test_youtube_autocaption_vtt(self):
        p = self.write("a.vtt", "WEBVTT\nKind: captions\nLanguage: en\n\n"
                       "00:00:00.000 --> 00:00:02.000 align:start position:0%\n"
                       "hello<00:00:00.500><c> there</c>\n\n"
                       "00:00:02.000 --> 00:00:04.000 align:start position:0%\n"
                       "hello there\nhow are you\n")
        cues = textkit.load(p)
        self.assertEqual([c[2] for c in cues], ["hello there", "how are you"])
    def test_srt_keeps_identical_retake(self):
        p = self.write("a.srt", srt([(0, 2, "so the first thing is"), (2.2, 4, "so the first thing is")]))
        self.assertEqual(len(textkit.load(p)), 2)

class HookScore(Tmp):
    def test_khmer_file_does_not_crash(self):
        p = self.write("h.txt", "ចុះបើផែនដីឈប់វិល ១ វិនាទី? អ្នកនឹងស្លាប់មុនពេលងងឹត។\nសួស្តីបងប្អូន ថ្ងៃនេះយើងនឹងនិយាយអំពីផែនដី\n")
        r = runj("yt-script/hookscore.py", p)
        self.assertEqual(r[0]["formula"], "The What If")
        self.assertGreater(r[0]["verdict"], r[1]["verdict"])
    def test_trailing_period_same_score(self):
        a = runj("yt-script/hookscore.py", "--hook", "This insane trick is amazing")
        b = runj("yt-script/hookscore.py", "--hook", "This insane trick is amazing.")
        self.assertEqual(a[0]["properties"], b[0]["properties"])
    def test_short_mode_prefers_short_lines(self):
        long_line = "If you have under a thousand subscribers this is the only video you need to watch this week before you upload"
        n = runj("yt-script/hookscore.py", "--hook", long_line)[0]["properties"]["BREVITY"]
        s = runj("yt-script/hookscore.py", "--short", "--hook", long_line)[0]["properties"]["BREVITY"]
        self.assertLess(s, n)

class Title(Tmp):
    def test_khmer_titles_file(self):
        p = self.write("t.txt", "វិធី ៥ យ៉ាងដើម្បីរៀនភាសាអង់គ្លេស\n")
        r = runj("yt-package/title.py", p)
        self.assertTrue(any("concrete figure" in g for g in r[0]["good"]))
    def test_spelled_number_counts(self):
        r = runj("yt-package/title.py", "--title", "Seven things I would change about my channel")
        self.assertNotIn("no-number", [i[0] for i in r[0]["issues"]])
    def test_duplicate_thumbnail(self):
        r = runj("yt-package/title.py", "--title", "I let AI run my channel for 30 days", "--thumb", "AI RAN IT")
        self.assertIn("duplicate", [i[0] for i in r[0]["issues"]])

class DeadAir(Tmp):
    def test_cuts_and_merge(self):
        p = self.write("a.srt", srt([(0, 2, "so the first thing is"), (2.1, 2.6, "um"),
                                     (2.7, 5, "so the first thing is the hook"), (8, 10, "next part")]))
        r = runj("yt-edit/deadair.py", p)
        kinds = {c["kind"] for c in r["cuts"]}
        self.assertTrue({"FILLER", "REPEAT", "DEAD"} <= kinds)
        spans = sorted((c["start"], c["end"]) for c in r["cuts"])
        self.assertTrue(all(a[1] <= b[0] for a, b in zip(spans, spans[1:])), "cuts overlap")
    def test_options_any_order(self):
        p = self.write("a.srt", srt([(0, 2, "hello"), (3, 4, "world")]))
        self.assertEqual(run("yt-edit/deadair.py", "--floor", "0.3", p)[0], 0)

class Chapters(Tmp):
    def test_valid_chapters_english_and_khmer(self):
        en = [(i * 5, i * 5 + 4, w) for i, w in enumerate(
            ["thumbnails matter most"] * 6 + ["retention graphs explained"] * 6 + ["scripting hooks quickly"] * 6)]
        r = runj("yt-chapters/chapters.py", self.write("en.srt", srt(en)), "--target", "3")
        self.assertTrue(r["valid"])
        km = [(i * 5, i * 5 + 4, w) for i, w in enumerate(
            ["ផែនដីវិលជុំវិញព្រះអាទិត្យ"] * 6 + ["សមុទ្រនិងខ្យល់ព្យុះ"] * 6 + ["សត្វនិងរុក្ខជាតិ"] * 6)]
        r = runj("yt-chapters/chapters.py", self.write("km.srt", srt(km)), "--target", "3")
        self.assertTrue(r["valid"])
        self.assertNotIn("Section", [c["draft_title"] for c in r["chapters"]])

class Retention(Tmp):
    def test_percent_export_with_transcript(self):
        rows = ["Video position (%),Absolute audience retention (%)"]
        y = 100.0
        for x in range(0, 101):
            y -= 3 if x < 5 else (6 if x == 50 else 0.2)
            rows.append(f"{x},{y:.2f}")
        csvp = self.write("r.csv", "\n".join(rows))
        tr = self.write("v.srt", srt([(i * 6, i * 6 + 5, f"line {i}") for i in range(100)]))
        r = runj("yt-retention/retention.py", csvp, "--transcript", tr)
        self.assertEqual(r["axis"], "percent")
        self.assertFalse(r["short"])
        self.assertEqual(r["cliffs"][0]["from"], 49.0)
        self.assertTrue(r["said"])
    def test_short_in_seconds(self):
        rows = ["Time (s),Retention"] + [f"{x},{100 - x * 0.5 - (20 if x > 1 else 0):.1f}" for x in range(0, 46)]
        r = runj("yt-retention/retention.py", self.write("s.csv", "\n".join(rows)))
        self.assertEqual(r["axis"], "seconds")
        self.assertTrue(r["short"])
        self.assertEqual(r["hook_window_s"], 3.0)
        self.assertGreater(r["hook_leak"], 15)

class Swipe(Tmp):
    def test_ytdlp_channel_dump_with_tabs(self):
        vids = [{"id": f"v{i}", "title": f"Video {i}", "view_count": 1000, "duration": 600} for i in range(5)]
        vids.append({"id": "big", "title": "What if the Earth stopped spinning?", "view_count": 9000, "duration": 600})
        shorts = [{"id": f"s{i}", "url": f"https://www.youtube.com/shorts/s{i}", "title": f"Short {i}",
                   "view_count": 50000} for i in range(5)]
        dump = {"channel": "Chan A", "entries": [{"title": "Chan A - Videos", "entries": vids},
                                                {"title": "Chan A - Shorts", "entries": shorts}]}
        r = runj("yt-viral/swipe.py", self.write("a.json", json.dumps(dump)), "--min", "2")
        self.assertEqual(len(r["outliers"]), 1)
        self.assertEqual(r["outliers"][0]["multiple"], 9.0)
        self.assertEqual(r["outliers"][0]["formula"], "The What If")
    def test_json_lines(self):
        lines = "\n".join(json.dumps({"channel": "B", "title": f"t{i}", "view_count": v, "webpage_url": f"u{i}"})
                          for i, v in enumerate([10, 10, 10, 10, 100]))
        r = runj("yt-viral/swipe.py", self.write("b.json", lines), "--min", "5")
        self.assertEqual(r["outliers"][0]["views"], 100)

if __name__ == "__main__":
    unittest.main()
