"""Ukrainian and Russian: Cyrillic letters in the puzzles (Ukrainian Ґ Є І Ї, the apostrophe left out of grids; Russian
Ё written Е), word lists made of them, grammatical logic clues, hryvnias and roubles, Monday weeks, fonts that have
Cyrillic, and handwriting in print letters."""

import re

import pytest

from inkengine import i18n, pictures
from inkengine.canvas import RecordingCanvas
from inkengine.page import Box, Settings, draw_page, geometry, single_page
from inkengine.patterns import (blanks, crossword, cryptogram, drawread, ladder, logic, money, phonics, planner, trace,
                                wordday, words)
from inkengine.rng import mulberry32

NEW = ["uk", "ru"]


@pytest.fixture(params=NEW)
def lang(request):
    i18n.set_language(request.param)
    yield request.param
    i18n.set_language("en")


def test_their_alphabets():
    assert i18n.LANGUAGES["uk"] == "Українська" and i18n.LANGUAGES["ru"] == "Русский"
    assert i18n.system_language("uk_UA") == "uk" and i18n.system_language("ru_RU") == "ru"
    uk, ru = i18n.ALPHABETS["uk"], i18n.ALPHABETS["ru"]
    assert len(uk) == len(set(uk)) == 33 and all(ch in uk for ch in "ҐЄІЇЙЬ") and not set("ЁЪЫЭ") & set(uk)
    assert len(ru) == len(set(ru)) == 33 and all(ch in ru for ch in "ЁЙЪЫЬЭ") and not set("ҐЄІЇ") & set(ru)
    assert all(re.fullmatch(r"[Ѐ-ӿ]+", a) for a in (uk, ru))


def test_their_letters_in_the_grids():
    i18n.set_language("uk")
    try:
        assert words.clean_word("м'яч") == "МЯЧ" and crossword.letters("ґудзик") == "ҐУДЗИК"
        assert words.clean_word("їжак") == "ЇЖАК" and words.clean_word("Київ") == "КИЇВ"
        assert words.clean_word("cat") == "" and cryptogram.letters_of("'") == "" and cryptogram.letters_of("є") == "Є"
        assert i18n.grid_alphabet() == i18n.alphabet()
        i18n.set_language("ru")
        assert words.clean_word("ёжик") == "ЕЖИК" and crossword.letters("Ёлка") == "ЕЛКА"
        assert cryptogram.letters_of("ё") == "Е" and cryptogram.letters_of("Q") == ""
        assert i18n.grid_alphabet() == i18n.alphabet().replace("Ё", "") and len(i18n.grid_alphabet()) == 32
        assert "Ё" in "".join(trace.lines_to_trace(mulberry32(k), 10, Settings(trace_source="upper"))[0]
                              for k in range(60))   # the tracing alphabet has Ё
    finally:
        i18n.set_language("en")


def test_every_word_list_is_written_in_the_languages_letters(lang):
    letters = set(i18n.grid_alphabet())
    themes = words.THEMES_BY_LANGUAGE[lang]
    assert set(themes) == set(words.THEMES)
    for theme, text in themes.items():
        ws = text.split()
        clean = [words.clean_word(w) for w in ws]
        assert len(ws) >= 20 and len(set(clean)) == len(clean), theme
        assert all(set(c) <= letters and len(c) >= 2 for c in clean), theme
        assert not [(a, b) for a in clean for b in clean if words.hidden_in(a, b)], theme   # each can be found once
    for theme, text in crossword.THEMES_BY_LANGUAGE[lang].items():
        entries = crossword.parse_entries(text)
        assert len(entries) >= 16 and all(set(w) <= letters and clue != "?" for w, clue in entries), theme
    for name in logic.WORDS[lang]["child"].split():
        assert set(words.clean_word(name)) <= letters
    for saying in cryptogram.SAYINGS[lang]:
        assert all(t in letters for t, _s in cryptogram.tokens(saying) if t) and len(saying) <= cryptogram.MAX_TEXT
    assert all(set(w) <= letters for n in (3, 4, 5) for w in ladder.word_list(lang, n))
    assert len(trace.DEFAULT_WORDS[lang]) == 4 and set(pictures.WORDS[lang]) == set(pictures.PICTURES)
    assert [len(level) for level in drawread.READ_SENTENCES[lang]] == [12, 12, 12]
    assert [len(level) for level in wordday.WORDS[lang]] == [12, 12, 12]
    assert len(blanks.SENTENCES[lang]) == 24 and all(blanks.split(s) for s in blanks.SENTENCES[lang])
    assert all(re.search(r"[Ѐ-ӿ]", w) for level in wordday.WORDS[lang] for w in level)


def test_phonics_stages_sort_each_word_into_one_column(lang):
    for how, table in phonics.SOUNDS[lang]:
        for sound, items in table.items():
            for w in items:
                fits = [s for s in table if (w.startswith(s) if how == "start" else s in w)]
                assert fits == [sound], (lang, sound, w, fits)


def test_the_grids_fill_their_gaps_from_the_cyrillic_alphabet(lang):
    seen = set()
    for seed in range(6):
        grid = words.make_word_search(mulberry32(seed), 9, words.word_pool(mulberry32(seed), 9, "animals"))
        seen |= set(grid["grid"])
    assert seen <= set(i18n.grid_alphabet()) and len(seen) > 20


def test_ladders_use_their_own_words_at_every_complexity(lang):
    for c in range(1, 11):
        ladders, used = ladder.make_ladders(mulberry32(c * 7 + 1), c)
        assert used == lang and len(ladders) == ladder.plan(c)[2]
        for path in ladders:
            assert all(sum(a != b for a, b in zip(x, y)) == 1 for x, y in zip(path, path[1:]))
    assert ladder.note(Settings(complexity=9)) == ""


UKRAINIAN_NOT = {"собаки", "кота", "кролика", "рибки", "папуги", "хом'яка", "черепахи", "яблука", "банана", "груші",
                 "апельсина", "винограду", "черешень", "сливи"}


def test_ukrainian_clues_take_the_genitive_after_not():
    i18n.set_language("uk")
    try:
        said = []
        for seed in range(30):
            p = logic.make_puzzle(mulberry32(seed), 9)
            said += [logic.sentence(p, clue) for clue in p["clues"]]
        for text in said:
            if m := re.search(r" не (?:має|їсть) ([\w']+)\.$", text):
                assert m.group(1) in UKRAINIAN_NOT, text
            elif m := re.search(r" (?:має|їсть) ([\w']+)", text):
                assert m.group(1) not in {"собаки", "рибки", "папуги", "груші", "сливи", "черешень"}, text
        assert any(" не має " in t for t in said) and any(t.startswith("Дитина, яка ") for t in said)
        assert any(re.search(r"ходить у \w+ому[.,]", t) for t in said) and any(" — це " in t for t in said)
        assert all(t[0].isupper() and t.endswith(".") and "{" not in t and ",." not in t for t in said)
    finally:
        i18n.set_language("en")


def test_russian_clues_keep_the_names_in_the_nominative():
    i18n.set_language("ru")
    try:
        said = []
        for seed in range(30):
            p = logic.make_puzzle(mulberry32(seed), 9)
            said += [logic.sentence(p, clue) for clue in p["clues"]]
        names = logic.WORDS["ru"]["child"].split()
        assert any(re.match(rf"({'|'.join(names)}) (не )?держит дома \w+\.$", t) for t in said)
        assert any(t.startswith("Ребёнок, который ") for t in said) and any(" — это " in t for t in said)
        assert any(re.search(r"ходит в \w+ом[.,]", t) for t in said)
        assert all(t[0].isupper() and t.endswith(".") and "{" not in t and ",." not in t for t in said)
        ctx = RecordingCanvas()
        logic.draw(ctx, Box(0, 0, 2400, 3000), mulberry32(3), 5, Settings(), dpi=300)
    finally:
        i18n.set_language("en")


def test_their_money():
    assert [money.fmt(v, "UAH") for v in (50, 120, 1205)] == ["50 коп.", "1,20 грн", "12,05 грн"]
    assert money.coin_label(10, "UAH") == "10 коп." and money.coin_label(500, "UAH") == "5 грн"
    assert [money.fmt(v, "RUB") for v in (45, 1250)] == ["45 коп.", "12,50 ₽"] and money.coin_label(200, "RUB") == "2 ₽"
    for code, cur in (("uk", "UAH"), ("ru", "RUB")):
        i18n.set_language(code)
        try:
            assert money.currency("auto") == cur
        finally:
            i18n.set_language("en")


@pytest.mark.parametrize("cur", ["UAH", "RUB"])
def test_hryvnia_and_rouble_sums_add_up(cur):
    from inkengine.patterns import maths

    def cents(text):
        if text.endswith(" коп."):
            return int(text[:-5])
        return round(float(re.sub(r"[^\d,]", "", text).replace(",", ".")) * 100)

    for c in range(1, 11):
        for a, sign, b, answer, _blank in maths.make_sheet(mulberry32(c * 5), c, "money", cur):
            if sign == "coins":
                assert set(b) <= set(money.COINS[cur]) and cents(answer) == sum(b)
                continue
            got = cents(a) + cents(b) if sign == "+" else cents(a) - cents(b)
            assert got == cents(answer) >= 0
            if cur == "UAH":
                assert cents(a) % 10 == cents(b) % 10 == 0   # no coins under 10 kopiyok


def test_monday_weeks_month_names_and_decimal_commas(lang):
    from inkengine.patterns import fractions
    assert planner.first_weekday(Settings(paper="letter")) == 0
    assert planner.day_names(0, short=True)[0] == {"uk": "Пн", "ru": "Пн"}[lang]
    assert planner.title(2026, 11) == {"uk": "Листопад 2026", "ru": "Ноябрь 2026"}[lang]
    assert fractions.decimal(0.5) == "0,5"


def test_cryptograms_have_a_symbol_for_every_letter(lang):
    p = cryptogram.make(mulberry32(3), 9, Settings(crypto_source="custom", crypto_text="Ґава їсть щуку, ёж"))
    assert len(set(p["code"].values())) == len(p["code"]) == len(i18n.grid_alphabet()) <= cryptogram.SYMBOLS
    assert cryptogram.note(Settings(crypto_code="symbols")) == ""


def test_their_fonts_have_cyrillic():
    from PySide6.QtGui import QFontMetricsF, QRawFont
    from inkengine.qt import easy_covers, make_font
    for text in (i18n.ALPHABETS["uk"] + i18n.ALPHABETS["uk"].lower(), i18n.ALPHABETS["ru"] + i18n.ALPHABETS["ru"].lower()):
        raw = QRawFont.fromFont(make_font(40))
        missing = [ch for ch in text if not raw.supportsCharacter(ord(ch))]
        if missing:   # a fallback font may draw them: none of them may come out as an empty box
            fm = QFontMetricsF(make_font(40))
            assert all(fm.inFontUcs4(ord(ch)) or fm.horizontalAdvance(ch) > 0 for ch in missing)
    # Atkinson Hyperlegible Next has no Cyrillic: Easier to read keeps the usual font there, not a mix of two
    assert not easy_covers("uk") and not easy_covers("ru") and easy_covers("en") and easy_covers("pl")
    i18n.set_language("ru")
    try:
        assert "Atkinson" not in make_font(20, easy=True).families()[0]
    finally:
        i18n.set_language("en")


def test_handwriting_is_in_print_letters_and_the_sidebar_says_why(lang):
    s = Settings(gen="trace", trace_style="joined", trace_source="lower")
    assert trace.font_for(s) == ("", 500) and trace.note(s) == i18n.tr(
        "Joined-up handwriting has no Cyrillic letters yet, so this sheet is in print letters.")
    assert trace.note(Settings(trace_style="print")) == ""
    ctx = RecordingCanvas()
    draw_page(ctx, geometry(s), single_page(s), s)
    texts = "".join(op[1] for op in ctx.ops if op[0] == "text")
    assert re.search(r"[Ѐ-ӿ]", texts)
    i18n.set_language("en")
    assert trace.note(s) == "" and trace.font_for(s)[0]   # English still joins up


def test_every_page_draws_in_their_language(lang):
    from inkengine.patterns import GENERATORS
    for gen in sorted(GENERATORS):
        s = Settings(gen=gen, seed=3, dpi=40, complexity=6)
        draw_page(RecordingCanvas(), geometry(s), single_page(s), s)
    assert not [m for m in i18n.MISSING if re.search(r"[A-Za-z]{2}", m)]
    # multiple-choice answers and Battleships squares are lettered in Cyrillic: А, Б, В...
    for gen, kw in (("reading", {}), ("coords", {"coord_kind": "battle"})):
        s = Settings(gen=gen, seed=3, dpi=40, complexity=6, **kw)
        ctx = RecordingCanvas()
        draw_page(ctx, geometry(s), single_page(s), s)
        firsts = {op[1].split()[0] for op in ctx.ops if op[0] == "text" and op[1].strip()}
        assert "Б" in firsts and "B" not in firsts, gen


def test_the_command_line_chooses_the_language(tmp_path):
    from inkengine import __main__ as cli
    try:
        cli.main(["words", "--lang", "uk", "--seed", "3", "-o", str(tmp_path / "slova.svg")])
        assert i18n.LANG == "uk" and "Знайди ці слова" in (tmp_path / "slova.svg").read_text(encoding="utf-8")
    finally:
        i18n.set_language("en")
