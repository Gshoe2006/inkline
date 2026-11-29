"""Japanese: kana word puzzles, cryptograms in numbers, the English ladder fallback, Sunday weeks, yen, handwriting in
squares, clues and passages that wrap inside their boxes in the font the page is drawn with, and every page drawn."""

import re

import pytest

from inkengine import i18n, linebreak, pictures
from inkengine.canvas import RecordingCanvas
from inkengine.page import Box, Settings, draw_page, geometry, single_page
from inkengine.patterns import (GENERATORS, crossword, cryptogram, drawread, ladder, logic, money, planner, reading,
                                trace, words)
from inkengine.rng import mulberry32

KANA = re.compile("^[ぁ-ゖ]+$")


@pytest.fixture
def ja():
    i18n.set_language("ja")
    yield
    i18n.set_language("en")


def test_japanese_is_a_language_inkline_has():
    assert i18n.LANGUAGES["ja"] == "日本語"
    assert i18n.system_language("ja_JP") == i18n.system_language("ja-JP") == "ja"
    assert len(i18n.ALPHABETS["ja"]) == 71 and i18n.ALPHABETS["ja"].startswith("あいうえお")


def test_puzzle_letters_are_full_size_hiragana(ja):
    assert i18n.kana("パンダ") == "ぱんだ" and i18n.kana("きって") == "きつて" and i18n.kana("ケーキ") == "けき"
    assert words.clean_word("ロケット") == "ろけつと" and crossword.letters("ちょうちょ") == "ちようちよ"
    assert words.clean_word("cat") == "CAT"   # Latin letters in your own list stay letters
    assert cryptogram.letters_of("ッ") == "つ" and cryptogram.letters_of("、") == ""


def test_every_word_list_is_kana(ja):
    themes = words.THEMES_BY_LANGUAGE["ja"]
    assert set(themes) == set(words.THEMES)
    for theme, text in themes.items():
        ws = text.split()
        assert len(ws) >= 18 and len(set(ws)) == len(ws), theme
        assert all(KANA.match(w) and "ー" not in w and len(words.clean_word(w)) >= 2 for w in ws), theme
    for theme, text in crossword.THEMES_BY_LANGUAGE["ja"].items():
        entries = crossword.parse_entries(text)
        assert len(entries) >= 14 and all(KANA.match(w) and clue != "?" for w, clue in entries), theme
    for name in logic.WORDS["ja"]["child"].split():
        assert KANA.match(name)
    assert all(KANA.match(i18n.kana(w)) for w in trace.DEFAULT_WORDS["ja"])
    assert set(pictures.WORDS["ja"]) == set(pictures.PICTURES)
    assert [len(level) for level in drawread.READ_SENTENCES["ja"]] == [12, 12, 12]
    for saying in cryptogram.SAYINGS["ja"]:
        assert all(t in i18n.alphabet() for t, _s in cryptogram.tokens(saying) if t) and len(saying) <= cryptogram.MAX_TEXT


def test_the_word_search_grid_is_kana_and_its_list_keeps_small_kana(ja):
    pool = words.word_pool(mulberry32(3), 8, "spring")
    ws = words.make_word_search(mulberry32(3), 8, pool)
    assert ws and len(ws["placed"]) >= 8
    assert all(KANA.match(ch) for ch in ws["grid"])
    assert all(ch in i18n.alphabet() for ch in ws["grid"])   # no small kana in the grid
    assert words.shown(words.clean_word("ちょうちょ")) == "ちょうちょ"


def test_crosswords_cross_enough_kana(ja):
    for theme in crossword.THEMES_JA:
        s = Settings(cross_theme=theme)
        placed = [len(crossword.make_crossword(mulberry32(k), 5, s)[1]) for k in range(6)]
        assert sum(placed) / len(placed) >= 6, (theme, placed)


def test_cryptograms_use_numbers_for_kana(ja):
    s = Settings(gen="cryptogram", crypto_code="symbols")
    ctx = RecordingCanvas()
    out = cryptogram.draw(ctx, Box(0, 0, 900, 1100), mulberry32(2), 5, s, dpi=100)
    assert out and out["text"] in cryptogram.SAYINGS["ja"]
    texts = [op[1] for op in ctx.ops if op[0] == "text"]
    assert any(t.isdigit() for t in texts)   # codes printed as numbers, not shapes
    assert cryptogram.note(s) == i18n.tr("There are more kana than symbols, so numbers are used.")
    assert cryptogram.note(Settings(crypto_code="numbers")) == ""


def test_the_word_ladder_falls_back_to_english_and_says_so(ja):
    ladders, lang = ladder.make_ladders(mulberry32(1), 5)
    assert lang == "en" and ladders and all(re.match("^[A-Z]+$", w) for w in ladders[0])
    assert ladder.note(Settings(seed=1, complexity=5)) == i18n.tr(
        "Not enough words in this language for ladders this long: these use English words.")


def test_the_calendar_starts_on_sunday_with_japanese_names(ja):
    assert planner.first_weekday(Settings(paper="a4")) == planner.first_weekday(Settings(paper="letter")) == 6
    assert planner.day_names(6, short=True) == ["日", "月", "火", "水", "木", "金", "土"]
    assert planner.title(2026, 11) == "2026年11月"


def test_yen_sums_add_up(ja):
    assert money.currency("auto") == "JPY"
    assert money.fmt(12000, "JPY") == "120円" and money.coin_label(50000, "JPY") == "500円"
    yen = lambda t: int(t.rstrip("円"))
    for c in range(1, 11):
        rnd = mulberry32(c)
        for _ in range(20):
            s = money.make_sum(rnd, c, "JPY")
            if s[1] == "coins":
                assert sum(yen(x) for x in s[0]) == yen(s[3])
                assert {yen(x) for x in s[0]} <= {1, 5, 10, 50, 100, 500}
            else:
                a, b, ans = yen(s[0]), yen(s[2]), yen(s[3])
                assert (a + b if s[1] == "+" else a - b) == ans and ans >= 0


def test_handwriting_is_in_squares_with_kana(ja):
    rows = trace.lines_to_trace(mulberry32(4), 5, Settings(trace_source="upper"))
    assert all(len(r) == 1 and r in i18n.alphabet()[:46] for r in rows)
    kata = trace.lines_to_trace(mulberry32(4), 5, Settings(trace_source="lower"))
    assert all("ァ" <= r <= "ン" for r in kata)
    ctx = RecordingCanvas()
    out = trace.draw(ctx, Box(0, 0, 1000, 1300), mulberry32(4), 5, Settings(trace_source="words"), dpi=100)
    assert out["squares"] >= 8 and set(out["rows"]) <= set(trace.DEFAULT_WORDS["ja"])
    texts = [op[1] for op in ctx.ops if op[0] == "text"]
    assert texts and all(len(t) == 1 for t in texts)   # one kana to a square


def test_logic_clues_are_japanese_sentences_and_fit(ja):
    p = logic.make_puzzle(mulberry32(5), 6)
    for clue in p["clues"]:
        text = logic.sentence(p, clue)
        assert text.endswith("。") and "は" in text
    ctx = RecordingCanvas()
    ctx.set_font(40)
    for clue in p["clues"]:
        for line in logic._wrap(ctx, logic.sentence(p, clue), 400):
            assert ctx.measure_text(line) <= 400 or len(linebreak.tokens(line)) == 1


def test_reading_passages_wrap_inside_the_page(ja):
    assert len(reading.passages("ja")) == 30
    for c in (1, 5, 10):
        ctx = RecordingCanvas()
        box = Box(50, 50, 800, 1000)
        out = reading.draw(ctx, box, mulberry32(c), c, Settings(gen="reading"), dpi=100)
        assert out["title"] in [p["title"] for p in reading.passages("ja")]
        for op in ctx.ops:
            if op[0] == "text":
                ctx.set_font(op[6], op[5])
                assert ctx.measure_text(op[1]) <= box.w + 1, op[1]
                assert op[1][:1] not in linebreak.NO_START, op[1]


@pytest.mark.parametrize("gen", sorted(GENERATORS))
def test_every_page_draws_in_japanese(ja, gen):
    s = Settings(gen=gen, seed=3, dpi=50, name_line=True, title="")
    ctx = RecordingCanvas()
    draw_page(ctx, geometry(s), single_page(s), s)
    texts = [op[1] for op in ctx.ops if op[0] == "text"]
    english = [t for t in texts if re.search(r"[A-Za-z]{4}", t) and not re.search(r"[ぁ-んァ-ン一-龥]", t)]
    if gen not in ("ladder", "name"):   # the ladder's English words are the fallback; "Hello" is the name typed
        assert english == [], english
