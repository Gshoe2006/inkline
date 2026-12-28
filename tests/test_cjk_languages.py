"""Simplified Chinese and Korean, kanji and hanzi stroke order, and vertical writing (縦書き): word lists and puzzles a
character to a square, line breaking, calendars, money, fonts that cover every character Inkline writes (and are
embedded in PDFs), stroke-order data, the vertical layout's geometry, and every page drawn in both languages."""

import gzip
import json
import os
import re
import subprocess
import sys

import pytest

from inkengine import i18n, linebreak, strokes, vertical
from inkengine.canvas import RecordingCanvas
from inkengine.page import Box, Settings, draw_page, geometry, single_page
from inkengine.patterns import (GENERATORS, crossword, cryptogram, logic, money, phonics, planner, reading, trace,
                                words)
from inkengine.rng import mulberry32

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HAN = re.compile("^[一-鿿]+$")
HANGUL = re.compile("^[가-힣]+$")


@pytest.fixture(params=["zh", "ko"])
def lang(request):
    i18n.set_language(request.param)
    yield request.param
    i18n.set_language("en")


def _in(code):
    i18n.set_language(code)


def teardown_function(_f):
    i18n.set_language("en")


# --- the languages ---------------------------------------------------------------------------------------------------

def test_chinese_and_korean_are_languages_and_traditional_chinese_systems_start_in_english():
    assert i18n.LANGUAGES["zh"] == "简体中文" and i18n.LANGUAGES["ko"] == "한국어"
    for name in ("zh_CN", "zh-CN", "zh_SG", "zh_Hans_HK", "zh-Hans", "zh", "zh_CN.UTF-8"):
        assert i18n.system_language(name) == "zh", name
    for name in ("zh_TW", "zh_HK", "zh_MO", "zh_Hant_TW", "zh-Hant"):
        assert i18n.system_language(name) == "en", name
    assert i18n.system_language("ko_KR") == i18n.system_language("ko") == "ko"


def test_menu_letters_are_written_the_japanese_way(lang):
    cat = i18n.catalog(lang)
    assert cat["&File"].endswith("(&F)") and cat["Save &PDF…"].endswith("(&D)…")
    assert cat["&Copy page\tCtrl+C"].endswith("(&C)\tCtrl+C")


# --- word lists and puzzles ------------------------------------------------------------------------------------------

def test_every_word_list_is_written_in_the_language(lang):
    ok = HAN if lang == "zh" else HANGUL
    themes = words.THEMES_BY_LANGUAGE[lang]
    assert set(themes) == set(words.THEMES)
    for theme, text in themes.items():
        ws = text.split()
        assert len(ws) >= 20 and len(set(ws)) == len(ws), theme
        assert all(ok.match(w) and len(words.clean_word(w)) >= 2 for w in ws), theme
    for theme, text in crossword.THEMES_BY_LANGUAGE[lang].items():
        entries = crossword.parse_entries(text)
        assert len(entries) >= 20 and all(ok.match(w) and clue != "?" for w, clue in entries), theme
    for name in logic.WORDS[lang]["child"].split():
        assert ok.match(name)
    assert len(reading.passages(lang)) == 30
    assert [len(level) for level in __import__("inkengine.patterns.drawread", fromlist=["x"]).READ_SENTENCES[lang]] == [12] * 3


def test_own_crossword_words_typed_with_full_width_colons_and_semicolons():
    """A teacher's own crossword words, typed on a Chinese or Japanese keyboard: ： between word and clue, ； between
    entries. A later colon stays in the clue, and ASCII input reads as before."""
    assert crossword.parse_entries("cat: says miaow; dog: barks") == [("CAT", "says miaow"), ("DOG", "barks")]
    i18n.set_language("zh")
    try:
        want = [("小猫", "喵喵叫"), ("小狗", "汪汪：叫")]
        assert crossword.parse_entries("小猫：喵喵叫；小狗：汪汪：叫") == want
        assert crossword.parse_entries("小猫: 喵喵叫; 小狗: 汪汪：叫") == want
    finally:
        i18n.set_language("en")


def test_sound_sorts_sort_by_what_children_learn_first():
    """Chinese: the pinyin initial of a word's first syllable; Korean: its first consonant, then its 받침."""
    assert phonics.stage_sounds(0, "zh") == list("bpmfdt") and phonics.stage_sounds(0, "ko") == list("ㄱㄴㄷㄹㅁㅂ")
    for _how, table in phonics.SOUNDS["zh"]:
        for sound, items in table.items():
            for item in items:
                py = item.split()[1]
                assert py.startswith(sound) and not (len(sound) == 1 and py[1:2] == "h" and sound in "zcs"), item
    lead = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
    tail = {1: "ㄱ", 4: "ㄴ", 8: "ㄹ", 16: "ㅁ", 21: "ㅇ"}
    for how, table in phonics.SOUNDS["ko"]:
        for sound, items in table.items():
            for word in items:
                if how == "start":
                    assert lead[(ord(word[0]) - 0xAC00) // 588] == sound, word
                else:
                    finals = [tail.get((ord(s) - 0xAC00) % 28) for s in word if (ord(s) - 0xAC00) % 28]
                    assert finals == [sound[0]], word


def test_korean_names_end_in_a_vowel_so_their_particles_fit():
    for name in logic.WORDS["ko"]["child"].split():
        assert (ord(name[-1]) - 0xAC00) % 28 == 0, name   # no final consonant (받침)


def test_chinese_crossword_clues_give_pinyin_to_the_youngest_only():
    _in("zh")
    young = crossword.entries_for(mulberry32(1), Settings(cross_theme="animals", complexity=2))[0]
    older = crossword.entries_for(mulberry32(1), Settings(cross_theme="animals", complexity=8))[0]
    assert all(re.search("（[a-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜü ]+）$", c) for _w, c in young)
    assert not any("（" in c or "|" in c for _w, c in older)


def test_grids_are_one_character_a_square(lang):
    ok = HAN if lang == "zh" else HANGUL
    pool = words.word_pool(mulberry32(3), 8, "animals")
    ws = words.make_word_search(mulberry32(3), 8, pool)
    assert ws and len(ws["placed"]) >= 8 and all(ok.match(ch) for ch in ws["grid"])
    assert set(ws["grid"]) <= set(words.fill_letters()) | set("".join(pool))


def test_crosswords_cross_words(lang):
    placed = []
    for theme in crossword.THEMES_BY_LANGUAGE[lang]:
        s = Settings(cross_theme=theme, complexity=5)
        placed += [len(crossword.make_crossword(mulberry32(k), 5, s)[1]) for k in range(4)]
    assert min(placed) >= 2 and sum(placed) / len(placed) >= 4, placed


def test_cryptograms_code_each_character_with_small_numbers(lang):
    s = Settings(gen="cryptogram", crypto_code="symbols")
    for c in (1, 5, 10):
        p = cryptogram.make(mulberry32(c), c, s)
        letters = {t for t, _s in p["tokens"] if t}
        assert max(p["code"].values()) < len(letters) <= 30
    assert cryptogram.note(s) == i18n.tr("There are more kana than symbols, so numbers are used.")


def test_logic_clues_are_sentences(lang):
    p = logic.make_puzzle(mulberry32(5), 6)
    for clue in p["clues"]:
        text = logic.sentence(p, clue)
        assert text.endswith("。" if lang == "zh" else ".") and "{" not in text


# --- calendars and money ---------------------------------------------------------------------------------------------

def test_chinese_weeks_start_on_monday_and_korean_on_sunday():
    _in("zh")
    assert planner.first_weekday(Settings(paper="letter")) == 0
    assert planner.day_names(0, short=True) == ["一", "二", "三", "四", "五", "六", "日"]
    assert planner.title(2026, 11) == "2026年11月"
    _in("ko")
    assert planner.first_weekday(Settings(paper="a4")) == 6
    assert planner.day_names(6, short=True) == ["일", "월", "화", "수", "목", "금", "토"]
    assert planner.title(2026, 11) == "2026년 11월"


def test_yuan_have_jiao_and_won_are_whole():
    _in("zh")
    assert money.currency("auto") == "CNY" and money.fmt(350, "CNY") == "¥3.50"
    assert [money.coin_label(v, "CNY") for v in money.COINS["CNY"]] == ["1角", "5角", "1元"]
    _in("ko")
    assert money.currency("auto") == "KRW" and money.fmt(120000, "KRW") == "1,200원"
    yuan = lambda t: round(float(t.lstrip("¥")) * 100)
    won = lambda t: int(t.rstrip("원").replace(",", ""))
    for cur, value in (("CNY", yuan), ("KRW", won)):
        for c in range(1, 11):
            rnd = mulberry32(c)
            for _ in range(20):
                s = money.make_sum(rnd, c, cur)
                if s[1] == "coins":
                    total = sum(s[2])
                    assert money.fmt(total, cur) == s[3]
                else:
                    a, b, ans = value(s[0]), value(s[2]), value(s[3])
                    assert (a + b if s[1] == "+" else a - b) == ans and ans >= 0
                    if cur == "CNY":
                        assert a % 10 == b % 10 == 0   # whole jiao
                    else:
                        assert a % 10 == 0


# --- line breaking ---------------------------------------------------------------------------------------------------

def test_chinese_breaks_between_characters_with_kinsoku():
    measure = lambda t: len(t) * 10
    text = "小明说：“我们今天去公园玩吧！”妈妈笑了，点了点头。"
    lines = linebreak.wrap(measure, text, 60)
    assert "".join(lines) == text
    for line in lines:
        assert line[0] not in linebreak.NO_START and line[-1] not in linebreak.NO_END, lines


def test_korean_breaks_at_spaces_and_a_long_word_between_syllables():
    measure = lambda t: len(t) * 10
    lines = linebreak.wrap(measure, "우리는 오늘 학교에서 재미있는 이야기를 읽었습니다.", 80)
    assert lines == ["우리는 오늘", "학교에서", "재미있는", "이야기를", "읽었습니다."]
    long = linebreak.wrap(measure, "아주아주아주길고긴단어입니다.", 60)
    assert "".join(long) == "아주아주아주길고긴단어입니다." and all(measure(x) <= 60 for x in long)
    assert long[-1][0] not in linebreak.NO_START
    assert linebreak.wrap(measure, "hello world", 60) == ["hello", "world"]   # Latin text as ever


def test_reading_passages_wrap_inside_the_page(lang):
    for c in (1, 5, 10):
        ctx = RecordingCanvas()
        box = Box(50, 50, 800, 1000)
        out = reading.draw(ctx, box, mulberry32(c), c, Settings(gen="reading"), dpi=100)
        assert out["title"] in [p["title"] for p in reading.passages(lang)]
        for op in ctx.ops:
            if op[0] == "text":
                ctx.set_font(op[6], op[5])
                assert ctx.measure_text(op[1]) <= box.w + 1, op[1]
                assert op[1][:1] not in linebreak.NO_START, op[1]


# --- handwriting -----------------------------------------------------------------------------------------------------

def test_chinese_handwriting_is_hanzi_in_squares_and_pinyin_on_lines():
    _in("zh")
    rows = trace.lines_to_trace(mulberry32(4), 5, Settings(trace_source="upper"))
    assert all(len(r) == 1 and r in trace.HANZI for r in rows)
    ctx = RecordingCanvas()
    out = trace.draw(ctx, Box(0, 0, 1000, 1300), mulberry32(4), 5, Settings(trace_source="upper"), dpi=100)
    assert out["squares"] >= 8
    out = trace.draw(RecordingCanvas(), Box(0, 0, 1000, 1300), mulberry32(4), 5, Settings(trace_source="lower"), dpi=100)
    assert "squares" not in out and all(r in trace.PINYIN for r in out["rows"])


def test_korean_handwriting_is_jamo_then_syllables_in_squares():
    _in("ko")
    assert all(r in trace.JAMO for r in trace.lines_to_trace(mulberry32(4), 5, Settings(trace_source="upper")))
    syl = trace.lines_to_trace(mulberry32(4), 5, Settings(trace_source="lower"))
    assert all(HANGUL.match(r) for r in syl) and len(trace.SYLLABLES) == 140
    out = trace.draw(RecordingCanvas(), Box(0, 0, 1000, 1300), mulberry32(4), 5, Settings(trace_source="lower"), dpi=100)
    assert out["squares"] >= 8


# --- stroke order ----------------------------------------------------------------------------------------------------

def test_the_stroke_data_has_every_character_with_the_right_stroke_counts():
    assert len(trace.KANJI_GRADES[0]) == 80 and len(trace.KANJI_GRADES[1]) == 160
    assert all(strokes.has("ja", ch) for ch in "".join(trace.KANJI_GRADES))
    assert all(strokes.has("zh", ch) for ch in trace.HANZI)
    for lang, ch, n in (("ja", "一", 1), ("ja", "九", 2), ("ja", "日", 4), ("ja", "学", 8), ("ja", "曜", 18),
                        ("ja", "森", 12), ("zh", "一", 1), ("zh", "人", 2), ("zh", "我", 7), ("zh", "学", 8),
                        ("zh", "鱼", 8), ("zh", "熊", 14)):
        assert strokes.count(lang, ch) == n, (lang, ch)
    for lang in ("ja", "zh"):
        d = strokes.data(lang)
        for ch, ss in d["strokes"].items():
            for path, nx, ny in ss:
                cmds = strokes.parse(path)
                assert cmds and cmds[0][0] == "M", (lang, ch)
                assert -0.1 * d["size"] <= nx <= 1.1 * d["size"] and -0.1 * d["size"] <= ny <= 1.1 * d["size"]


def test_stroke_numbers_sit_inside_the_square_near_where_each_stroke_starts():
    for lang, ch in (("ja", "日"), ("ja", "右"), ("zh", "我"), ("zh", "木")):
        places = strokes.number_places(lang, ch, 100)
        d = strokes.data(lang)
        # where a stroke starts: KanjiVG's centre line starts at its path's first point; Make Me a Hanzi's outline
        # doesn't, so its median's first point
        starts = [strokes.parse(p)[0][1:3] if d["kind"] == "line" else (x, y) for p, x, y in d["strokes"][ch]]
        k = 100 / d["size"]
        for (px, py), (sx, sy) in zip(places, starts):
            assert -5 <= px <= 105 and -5 <= py <= 105
            assert abs(px - sx * k) < 18 and abs(py - sy * k) < 18, (lang, ch)


def test_the_licences_and_their_attribution_ship_with_the_data():
    for name in ("COPYING-KanjiVG.txt", "COPYING-ArphicPL.txt", "kanji-strokes.json.gz", "hanzi-strokes.json.gz"):
        assert os.path.isfile(os.path.join(ROOT, "inkengine", "fonts", name)), name
    with gzip.open(os.path.join(ROOT, "inkengine", "fonts", "kanji-strokes.json.gz"), "rt", encoding="utf-8") as f:
        assert "CC BY-SA 3.0" in json.load(f)["source"]
    assert "Creative Commons" in open(os.path.join(ROOT, "inkengine", "fonts", "COPYING-KanjiVG.txt")).read()
    assert "ARPHIC PUBLIC LICENSE" in open(os.path.join(ROOT, "inkengine", "fonts", "COPYING-ArphicPL.txt")).read()


@pytest.mark.parametrize("code", ["ja", "zh"])
def test_a_stroke_order_sheet_numbers_strokes_builds_them_up_and_credits_its_source(code):
    _in(code)
    for c in (1, 9):
        ctx = RecordingCanvas()
        box = Box(0, 0, 1000, 1300)
        out = trace.draw(ctx, box, mulberry32(c), c, Settings(trace_source="strokes"), dpi=100)
        assert len(out["strokes"]) == trace.stroke_rows(c)
        for row in out["strokes"]:
            assert row["strokes"] == strokes.count(code, row["char"]) and row["y"] + row["cell"] <= box.y + box.h
        texts = [op[1] for op in ctx.ops if op[0] == "text"]
        most = max(r["strokes"] for r in out["strokes"])
        assert str(most) in texts   # the numbers
        assert any(("KanjiVG" if code == "ja" else "Make Me a Hanzi") in t for t in texts)
    assert set(trace.lines_to_trace(mulberry32(2), 3, Settings(trace_source="strokes"))) <= set(trace.stroke_chars(3))


def test_stroke_order_is_offered_only_in_japanese_and_chinese():
    _in("ko")   # Korean has no stroke data: the characters alone
    rows = trace.lines_to_trace(mulberry32(1), 3, Settings(trace_source="strokes"))
    assert all(r in trace.JAMO for r in rows)


# --- vertical writing ------------------------------------------------------------------------------------------------

def test_vertical_rules_for_each_kind_of_character():
    kinds = dict(vertical.units("「ねこ」、ちょっと ー…！ABC 12"))
    assert kinds["「"] == kinds["」"] == kinds["ー"] == kinds["…"] == "turn"
    assert kinds["、"] == "corner" and kinds["ょ"] == kinds["っ"] == "small" and kinds["！"] == "centre"
    assert kinds["ABC"] == "turn" and kinds["12"] == "tcy" and kinds["ね"] == "up"
    assert dict(vertical.units("他说“你好”。"))["「"] == "turn"   # curly quotes become corner brackets


def test_a_column_goes_down_and_turns_and_shifts_what_it_should():
    _in("ja")
    ctx = RecordingCanvas()
    ctx.set_font(40)
    placed = vertical.draw_column(ctx, "「ねこ」、ー", 500, 100, 40)
    tops = [t for _ch, _k, t in placed]
    assert tops == sorted(tops) and tops[0] == 100
    turns = [op for op in ctx.ops if op[0] == "transform"]
    assert len(turns) == 3 and all(op[1:5] == (0, 1, -1, 0) for op in turns)   # 「 」 ー a quarter turn clockwise
    texts = [op for op in ctx.ops if op[0] == "text"]
    comma = next(op for op in texts if op[1] == "、")
    ne = next(op for op in texts if op[1] == "ね")
    assert comma[2] > ne[2] + 15   # 、 at the top right of its cell
    cell_top = next(t for ch, _k, t in placed if ch == "、")
    assert comma[3] < cell_top + 40 * 0.5


@pytest.mark.parametrize("code", ["ja", "zh"])
def test_a_reading_page_written_down_reads_right_to_left_in_tiers_inside_the_page(code):
    _in(code)
    for c in (1, 5, 10):
        ctx = RecordingCanvas()
        box = Box(50, 50, 800, 1000)
        out = reading.draw(ctx, box, mulberry32(c), c, Settings(gen="reading", read_dir="down"), dpi=100)
        assert out["down"]
        cols = out["columns"]
        assert cols[0]["kind"] == "title"
        tiers = sorted({col["top"] for col in cols})
        assert len(tiers) >= 2
        for top in tiers:
            xs = [col["x"] for col in cols if col["top"] == top]
            assert xs == sorted(xs, reverse=True)   # right to left
        assert min(col["x"] for col in cols) >= box.x and max(col["x"] for col in cols) <= box.x + box.w
        for col in cols:
            for ch, kind, y in col["cells"]:
                assert y + out["size"] <= col["top"] + out["tier_h"] + out["size"] * 1.5, (ch, y)
            first = next((ch for ch, kind, _y in col["cells"] if kind not in ("indent", "space")), "")
            assert first not in linebreak.NO_START, col["text"]


def test_writing_down_is_only_for_japanese_and_chinese():
    _in("ko")
    out = reading.draw(RecordingCanvas(), Box(0, 0, 800, 1000), mulberry32(1), 1, Settings(read_dir="down"), dpi=100)
    assert "down" not in out


def test_handwriting_written_down_fills_columns_from_the_right():
    _in("ja")
    out = trace.draw(RecordingCanvas(), Box(0, 0, 1000, 1300), mulberry32(4), 4,
                     Settings(trace_source="words", trace_dir="down", trace_text="ねこ、いぬ"), dpi=100)
    assert out["down"]
    xs = [x for _ch, x, _y in out["cells"]]
    first_col = [(ch, y) for ch, x, y in out["cells"] if x == max(xs)]
    assert first_col[0][0] in "ねい" and [y for _c, y in first_col] == sorted(y for _c, y in first_col)


def test_vertical_pages_write_svg_outlines_and_pdf_text(tmp_path):
    from inkengine import output
    _in("ja")
    s = Settings(gen="reading", read_dir="down", dpi=72, complexity=2)
    svg = output.svg_text(s)
    assert "<path" in svg and "matrix(0 1 -1 0" in svg.replace(",", " ") or "rotate" in svg or "matrix(0" in svg
    path = tmp_path / "down.pdf"
    output.write_pdf(str(path), s)
    assert path.stat().st_size > 10000


# --- fonts -----------------------------------------------------------------------------------------------------------

def _chars(lang, pattern):
    from importlib import import_module
    sys.path.insert(0, os.path.join(ROOT, "packaging"))
    mk = import_module("make_cjk_fonts")
    return set(re.findall(pattern, mk._texts(lang)))


def _covers(path):
    """The font file as Qt reads it (CI installs no fontTools): .has(ch) says whether it has a glyph for ch."""
    from PySide6.QtGui import QFont, QRawFont
    raw = QRawFont(path, 12, QFont.HintingPreference.PreferNoHinting)
    assert raw.isValid(), path

    class Font:
        has = staticmethod(lambda ch: raw.supportsCharacter(ord(ch)))   # by code point: a str argument always says no
        familyName = staticmethod(raw.familyName)
    return Font


def test_the_bundled_fonts_cover_every_character_inkline_writes():
    fonts = os.path.join(ROOT, "inkengine", "fonts")
    sc, jp, kr = (_covers(os.path.join(fonts, f)) for f in
                  ("NotoSansSC-Regular.ttf", "NotoSansJP-Regular.ttf", "NotoSansKR-Regular.ttf"))
    missing_zh = {ch for ch in _chars("zh", "[一-鿿]") if not (sc.has(ch) or jp.has(ch))}
    missing_ko = {ch for ch in _chars("ko", "[가-힣]") if not kr.has(ch)}
    assert missing_zh == set() and missing_ko == set()
    kai = _covers(os.path.join(fonts, "InklineKai-Regular.ttf"))
    assert all(kai.has(ch) for ch in trace.HANZI)
    assert kai.familyName() == "Inkline Kai" and "LXGW" not in kai.familyName()   # its Reserved Font Name
    for f in ("OFL-NotoSansSC.txt", "OFL-NotoSansKR.txt", "OFL-InklineKai.txt"):
        assert "SIL Open Font License" in open(os.path.join(fonts, f), encoding="utf-8").read()


FONT_CHECK = r"""
import sys
from inkengine import i18n, qt
i18n.set_language(sys.argv[1])
from PySide6.QtGui import QTextLayout
for text in sys.argv[2:]:
    for w in (400, 700):
        l = QTextLayout(text, qt.make_font(40, w)); l.beginLayout(); l.createLine(); l.endLayout()
        print(w, ",".join(sorted({r.rawFont().familyName() for r in l.glyphRuns()})))
print("FAMILY|" + qt.cjk_family(sys.argv[1]) + "|" + qt.hand_family(sys.argv[1]))
"""


@pytest.mark.parametrize("code,text,fonts,hand", [
    ("zh", "骨直汉语这个小牛鲨鱼", {"Noto Sans SC", "Noto Sans JP"}, "Inkline Kai"),
    ("ko", "한국어 학교 고양이", {"Noto Sans KR"}, ""),
])
def test_each_language_draws_with_inklines_own_fonts(code, text, fonts, hand):
    """In a process of its own: Qt caches a font's fallbacks by its first family, so one test process can't switch."""
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "PYTHONPATH": ROOT}
    out = subprocess.run([sys.executable, "-c", FONT_CHECK, code, text], capture_output=True, text=True, env=env,
                         cwd=ROOT, check=True).stdout
    for line in out.splitlines()[:-1]:
        used = set(line.split(" ", 1)[1].split(","))
        assert used - {"Inter", "Cantarell", "Noto Sans", "DejaVu Sans"} <= fonts, line
    fam = out.splitlines()[-1].split("|")
    assert fam[1] in ("Noto Sans SC", "Noto Sans KR", "Noto Sans CJK SC", "Noto Sans CJK KR")
    assert fam[2] == hand


def test_a_pdf_in_chinese_and_korean_embeds_their_fonts(tmp_path):
    script = r"""
import re, sys
from PySide6.QtGui import QPainter, QPdfWriter
from inkengine import i18n
i18n.set_language(sys.argv[1])
from inkengine.canvas import QtCanvas
pdf = QPdfWriter(sys.argv[2]); pdf.setResolution(300)
p = QPainter(pdf); ctx = QtCanvas(p, 2550, 3300); ctx.set_font(60, 400)
ctx.fill_text(sys.argv[3], 200, 300); ctx.set_font(60, 700); ctx.fill_text(sys.argv[3], 200, 500); p.end()
data = open(sys.argv[2], "rb").read()
print(" ".join(n.decode() for n in re.findall(rb"/FontName\s*/(?:[A-Z]{6}\+)?([^\s/>\]]+)", data)))
print(b"/FontFile2" in data or b"/FontFile3" in data)
"""
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "PYTHONPATH": ROOT}
    for code, text, want in (("zh", "汉语练习 小猫", "SC"), ("ko", "한국어 연습", "KR")):
        out = subprocess.run([sys.executable, "-c", script, code, str(tmp_path / f"{code}.pdf"), text],
                             capture_output=True, text=True, env=env, cwd=ROOT, check=True).stdout.split("\n")
        assert want in out[0] and out[1] == "True", out


def test_svgs_write_korean_and_chinese_as_outlines():
    from inkengine.canvas import SvgCanvas
    svg = SvgCanvas(400, 200, 4, 2)
    svg.set_font(40)
    svg.fill_text("한국어", 10, 100)
    svg.fill_text("汉语", 10, 150)
    out = str(svg)
    assert "한국어" not in out and "汉语" not in out and "<path" in out


def test_the_font_chain_puts_each_languages_own_fonts_first():
    from inkengine import qt
    zh, ko, ja = qt.cjk_families("zh"), qt.cjk_families("ko"), qt.cjk_families("ja")
    assert zh[:2] == ["Noto Sans CJK SC", "Noto Sans SC"] and zh.index("Noto Sans JP") < zh.index("WenQuanYi Zen Hei")
    assert ko[:2] == ["Noto Sans CJK KR", "Noto Sans KR"] and ja[:2] == ["Noto Sans CJK JP", "Noto Sans JP"]
    assert ja.index("Noto Sans KR") < ja.index("WenQuanYi Zen Hei")   # a Chinese system font doesn't draw hangul
    assert all(f[-1] == "Droid Sans Fallback" for f in (zh, ko, ja))


# --- every page ------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("gen", sorted(GENERATORS))
def test_every_page_draws_in_chinese_and_korean(lang, gen):
    s = Settings(gen=gen, seed=3, dpi=50, name_line=True, title="")
    ctx = RecordingCanvas()
    draw_page(ctx, geometry(s), single_page(s), s)
    texts = [op[1] for op in ctx.ops if op[0] == "text"]
    english = [t for t in texts if re.search(r"[A-Za-z]{4}", t) and not re.search(r"[一-龥가-힣]", t)]
    if gen not in ("ladder", "name"):   # the ladder's English words are the fallback; "Hello" is the name typed
        assert english == [], english
