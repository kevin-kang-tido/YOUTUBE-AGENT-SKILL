#!/usr/bin/env python3
"""textkit.py - shared helpers for the yt-* tools. Not a skill on its own.

  * UTF-8 in and out, so Khmer, emoji and accented titles never crash on Windows.
  * Words for English AND Khmer. Khmer has no spaces between words, so it is split with
    khmer-nltk when that is installed (pip install khmer-nltk) and into syllable clusters when it
    is not. Every tool works without it; word-level results are better with it.
  * Khmer numerals (០-៩) read as numbers.
  * One transcript loader for .srt, .vtt (including YouTube auto-captions) and whisper .json.
"""
import json, os, re, sys

# ---------------------------------------------------------------- I/O

def utf8_stdio():
    """Print UTF-8 even on a Windows console set to cp1252."""
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

def read_text(path):
    with open(path, encoding="utf-8-sig", errors="replace") as fh:
        return fh.read()

def read_lines(path):
    return [l.strip() for l in read_text(path).splitlines() if l.strip()]

# ---------------------------------------------------------------- Khmer basics

KM_CHAR = re.compile(r"[ក-៿᧠-᧿]")
KM_LETTERS = r"ក-៓៝"          # consonants, vowels, signs, coeng (no punctuation, no digits)
COENG = "្"
KM_DIGITS = str.maketrans("០១២៣៤៥៦៧៨៩", "0123456789")

def has_khmer(t):
    return bool(KM_CHAR.search(t or ""))

def ascii_digits(t):
    """'៥ វិធី' -> '5 វិធី', so every number check also sees Khmer numerals."""
    return (t or "").translate(KM_DIGITS)

def _starts_cluster(ch, prev):
    o = ord(ch)
    return 0x1780 <= o <= 0x17B3 and prev != COENG

def clusters(text):
    """Khmer text -> syllable clusters (a base letter plus its subscripts, vowels and signs)."""
    out, cur, prev = [], "", ""
    for ch in text:
        o = ord(ch)
        if _starts_cluster(ch, prev):
            if cur: out.append(cur)
            cur = ch
        elif cur and (0x1780 <= o <= 0x17D3 or o == 0x17DD):
            cur += ch
        else:
            if cur: out.append(cur)
            cur = ""
        prev = ch
    if cur: out.append(cur)
    return out

def visible_len(text):
    """Roughly how many glyph slots a string takes. Khmer vowels and subscripts stack on the base
    letter, so len() over-counts Khmer by about half. Used for truncation estimates only."""
    n, prev = 0, ""
    for ch in text:
        o = ord(ch)
        if 0x1780 <= o <= 0x17FF and not _starts_cluster(ch, prev) and not (0x17D4 <= o <= 0x17E9):
            pass                    # stacks on the previous glyph
        else:
            n += 1
        prev = ch
    return n

def visible_cut(text, limit):
    """The prefix of text that fits in `limit` visible slots, cut back to the last space if any."""
    n, prev, end = 0, "", len(text)
    for i, ch in enumerate(text):
        o = ord(ch)
        stacks = 0x1780 <= o <= 0x17FF and not _starts_cluster(ch, prev) and not (0x17D4 <= o <= 0x17E9)
        if not stacks:
            if n == limit:
                end = i; break
            n += 1
        prev = ch
    head = text[:end]
    if end < len(text) and " " in head:
        head = head.rsplit(" ", 1)[0]
    return head

_NLTK = None
def _khmer_nltk():
    global _NLTK
    if _NLTK is None and os.environ.get("YT_NO_KHMERNLTK"):
        _NLTK = False                       # force the syllable fallback (used by the tests)
    if _NLTK is None:
        try:
            import io, contextlib
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                from khmernltk import word_tokenize
            _NLTK = word_tokenize
        except Exception:
            _NLTK = False
    return _NLTK

def khmer_words_available():
    return bool(_khmer_nltk())

def khmer_words(chunk):
    """Split a run of Khmer letters into words (khmer-nltk) or syllable clusters (fallback)."""
    tok = _khmer_nltk()
    if tok:
        try:
            return [w for w in tok(chunk) if KM_CHAR.search(w)]
        except Exception:
            pass
    return clusters(chunk)

# ---------------------------------------------------------------- words

_TOKEN = re.compile(r"[a-z0-9][a-z0-9'’%$]*|[" + KM_LETTERS + r"]+")

def tokens(text):
    """Lower-case words with punctuation stripped. English split on spaces, Khmer split into words.
    'amazing.' and 'amazing' are the same token here."""
    out = []
    for m in _TOKEN.findall(ascii_digits(text).lower()):
        if KM_CHAR.search(m):
            out.extend(khmer_words(m))
        else:
            out.append(m.strip("'’"))
    return [t for t in out if t]

EN_STOP = set("the a an of for to in on and or is are was were be been with this that it as at by from "
              "you your i my we our they them he she but so if then than there here what which who how "
              "when where why not no yes do does did just really very like about into over out up down "
              "can could will would should have has had get got make made go going went one two its it's "
              "i'm don't".split())

# Common Khmer particles and function words - they carry no topic.
KM_STOP = set("និង នៅ ជា ថា ដែល បាន ក្នុង មាន ពី ទៅ នេះ នោះ ក៏ គឺ ឲ្យ អោយ ដើម្បី របស់ ហើយ ទេ ណាស់ "
              "ដល់ ការ សេចក្តី សេចក្ដី ខ្ញុំ យើង គេ គាត់ វា អ្នក ហ្នឹង ឯង តែ ទៀត មក ដោយ ចំពោះ លើ ក្រោម "
              "ដូច ដូចជា ប៉ុន្តែ បើ ព្រោះ ទើប នឹង កំពុង ត្រូវ អាច ចង់ ជាមួយ ផង ដែរ ៗ ណា អ្វី តើ "
              "មួយ ពីរ បី ច្រើន តិច រួច ទាំង ទាំងអស់ នូវ ឬ ដូច្នេះ អញ្ចឹង".split())

def content_words(text, min_en=4):
    """Topic-bearing words: English words of 4+ letters that are not stopwords, Khmer words of 2+
    syllables that are not particles. Without khmer-nltk, Khmer contributes syllable pairs instead."""
    toks = tokens(text)
    out = set()
    if khmer_words_available():
        for t in toks:
            if KM_CHAR.search(t):
                if t not in KM_STOP and len(clusters(t)) >= 2: out.add(t)
            elif len(t) >= min_en and t not in EN_STOP and not t.isdigit():
                out.add(t)
        return out
    km_run = []
    for t in toks + [""]:
        if t and KM_CHAR.search(t):
            km_run.append(t); continue
        out.update(a + b for a, b in zip(km_run, km_run[1:]))
        km_run = []
        if t and len(t) >= min_en and t not in EN_STOP and not t.isdigit():
            out.add(t)
    return out

EN_NUMBER_WORDS = set("zero one two three four five six seven eight nine ten eleven twelve thirteen "
                      "fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty "
                      "hundred thousand million billion first second third half double triple".split())
KM_NUMBER_WORDS = set("មួយ ពីរ បី បួន ប្រាំ ប្រាំមួយ ប្រាំពីរ ប្រាំបី ប្រាំបួន ដប់ ម្ភៃ សាមសិប "
                      "សែសិប ហាសិប រយ ពាន់ ម៉ឺន សែន លាន ពាក់កណ្តាល ទីមួយ".split())

def numbers_in(text):
    """Digits (Western or Khmer) and spelled-out numbers."""
    found = re.findall(r"\d[\d,.]*%?", ascii_digits(text))
    for t in tokens(text):
        if t in EN_NUMBER_WORDS or (t in KM_NUMBER_WORDS and khmer_words_available()):
            found.append(t)
    return found

def count_terms(text, terms):
    """Non-overlapping matches of any term, longest first. Khmer has no word gaps, so this is how
    Khmer cue words are counted."""
    if not terms: return 0
    pat = "|".join(re.escape(t) for t in sorted(terms, key=len, reverse=True))
    return len(re.findall(pat, text or ""))

def spoken_seconds(text, khmer_cps=14.0, en_wpm=150.0):
    """Estimated read-aloud time. English at ~150 wpm; Khmer at ~14 characters a second, which is
    where a natural Khmer narrator lands."""
    en = len(re.findall(r"[A-Za-z0-9']+", text or ""))
    km = len(KM_CHAR.findall(text or ""))
    return en / (en_wpm / 60.0) + km / khmer_cps

# ---------------------------------------------------------------- transcripts

_TS = re.compile(r"((?:\d+:)?\d{1,2}:\d{2}(?:[.,]\d+)?)\s*-->\s*((?:\d+:)?\d{1,2}:\d{2}(?:[.,]\d+)?)")
_TAG = re.compile(r"<[^>]*>")

def parse_ts(s):
    s = s.strip().replace(",", ".")
    p = s.split(":")
    if len(p) == 3: return int(p[0]) * 3600 + int(p[1]) * 60 + float(p[2])
    return int(p[0]) * 60 + float(p[1])

def load(path):
    """-> [(start_s, end_s, text)] from .srt, .vtt or whisper .json.

    Handles YouTube auto-caption VTT: inline <00:00:01.000><c> word tags are stripped and the
    rolling duplicate line each cue repeats from the one before is dropped."""
    raw = read_text(path)
    if path.lower().endswith(".json"):
        d = json.loads(raw)
        segs = d.get("segments", []) if isinstance(d, dict) else d
        return [(float(s["start"]), float(s["end"]), (s.get("text") or "").strip()) for s in segs]
    vtt = path.lower().endswith(".vtt")
    cues, prev_lines = [], []
    for block in re.split(r"\n\s*\n", raw.replace("\r\n", "\n").replace("\r", "\n")):
        lines = block.split("\n")
        for i, line in enumerate(lines):
            m = _TS.search(line)
            if not m: continue
            text_lines = [_TAG.sub("", l).strip() for l in lines[i + 1:]]
            text_lines = [l for l in text_lines if l]
            # Only VTT rolls lines over from cue to cue. In an SRT a repeated line is a real retake.
            fresh = [l for l in text_lines if l not in prev_lines] if vtt else text_lines
            if text_lines: prev_lines = text_lines
            if fresh:
                cues.append((parse_ts(m.group(1)), parse_ts(m.group(2)), " ".join(fresh)))
            break
    return cues
