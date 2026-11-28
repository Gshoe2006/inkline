"""Polish and Swedish: their own letters in the puzzles, word lists made of them, grammatical logic clues, their money,
Monday weeks and the command line's --lang."""

import re

import pytest

from inkengine import i18n
from inkengine.canvas import RecordingCanvas
from inkengine.page import Box, Settings
from inkengine.patterns import crossword, cryptogram, drawread, ladder, logic, money, trace, words
from inkengine import pictures
from inkengine.rng import mulberry32

NEW = ["pl", "sv"]


@pytest.fixture(params=NEW)
def lang(request):
    i18n.set_language(request.param)
    yield request.param
    i18n.set_language("en")


def test_their_letters_are_kept_in_the_puzzles():
    i18n.set_language("pl")
    try:
        assert words.clean_word("żółw") == "ŻÓŁW" and crossword.letters("łódź") == "ŁÓDŹ"
        assert cryptogram.letters_of("ł") == "Ł" and cryptogram.letters_of("é") == "E"
        assert len(i18n.alphabet()) == 32 and "Q" not in i18n.alphabet()
        i18n.set_language("sv")
        assert words.clean_word("Älg") == "ÄLG" and crossword.letters("café") == "CAFE"
        assert i18n.alphabet().endswith("ÅÄÖ") and len(i18n.alphabet()) == 29
    finally:
        i18n.set_language("en")
    assert words.clean_word("żółw") == "W"   # English drops letters it doesn't have, as before


def test_every_word_list_is_written_in_the_languages_letters(lang):
    letters = set(i18n.alphabet())
    themes = words.THEMES_BY_LANGUAGE[lang]
    assert set(themes) == set(words.THEMES)
    for theme, text in themes.items():
        ws = text.split()
        assert len(ws) >= 20 and len(set(ws)) == len(ws), theme
        assert all(set(words.clean_word(w)) <= letters and len(words.clean_word(w)) >= 2 for w in ws), theme
    for theme, text in crossword.THEMES_BY_LANGUAGE[lang].items():
        entries = crossword.parse_entries(text)
        assert len(entries) >= 16 and all(set(w) <= letters and clue != "?" for w, clue in entries), theme
    for name in logic.WORDS[lang]["child"].split():
        assert set(words.clean_word(name)) <= letters
    for saying in cryptogram.SAYINGS[lang]:
        assert all(t in i18n.alphabet() for t, _s in cryptogram.tokens(saying) if t) and len(saying) <= cryptogram.MAX_TEXT
    assert {len(w) for w in ladder.word_list(lang, 3) + ladder.word_list(lang, 4)} == {3, 4}
    assert all(set(w) <= letters for n in (3, 4, 5) for w in ladder.word_list(lang, n))
    assert len(trace.DEFAULT_WORDS[lang]) == 4 and set(pictures.WORDS[lang]) == set(pictures.PICTURES)
    assert [len(level) for level in drawread.READ_SENTENCES[lang]] == [12, 12, 12]


def test_the_grids_fill_their_gaps_from_the_whole_alphabet(lang):
    seen = set()
    for seed in range(6):
        grid = words.make_word_search(mulberry32(seed), 9, words.word_pool(mulberry32(seed), 9, "animals"))
        seen |= set(grid["grid"])
    assert seen <= set(i18n.alphabet()) and seen - set("ABCDEFGHIJKLMNOPQRSTUVWXYZ")


def test_ladders_use_their_own_words_at_every_complexity(lang):
    for c in range(1, 11):
        ladders, used = ladder.make_ladders(mulberry32(c * 7 + 1), c)
        assert used == lang and len(ladders) == ladder.plan(c)[2]
    assert ladder.note(Settings(complexity=9)) == ""


POLISH_NOT = {"psa", "kota", "królika", "rybki", "papugi", "chomika", "żółwia", "jabłka", "banana", "gruszki",
              "pomarańczy", "winogron", "czereśni", "śliwki"}


def test_polish_clues_change_case_after_not():
    i18n.set_language("pl")
    try:
        said = []
        for seed in range(30):
            p = logic.make_puzzle(mulberry32(seed), 9)
            said += [logic.sentence(p, clue) for clue in p["clues"]]
        for text in said:
            if m := re.search(r" nie (?:ma|je) (\w+)\.$", text):
                assert m.group(1) in POLISH_NOT, text
            elif m := re.search(r" (?:ma|je) (\w+)", text):
                assert m.group(1) not in {"rybki", "papugi", "gruszki", "śliwki", "pomarańczy"}, text
        assert any(" nie ma " in t for t in said) and any(t.startswith("Dziecko, które ") for t in said)
        assert any(re.search(r"ubiera się na \w+o[.,]", t) for t in said)
        assert all(t[0].isupper() and t.endswith(".") and "{" not in t and ",." not in t for t in said)
    finally:
        i18n.set_language("en")


def test_swedish_clues_read_in_swedish_word_order():
    i18n.set_language("sv")
    try:
        p = logic.make_puzzle(mulberry32(4), 9)
        for clue in p["clues"]:
            text = logic.sentence(p, clue)
            assert text[0].isupper() and text.endswith(".") and "{" not in text and "," not in text
            if not clue[0]:
                verb = text.split(" inte ")[0].split()[-1]
                assert verb in ("har", "äter", "spelar", "är"), text   # V2: "Maja har inte", "Barnet som ... är inte"
        ctx = RecordingCanvas()
        logic.draw(ctx, Box(0, 0, 2400, 3000), mulberry32(3), 5, Settings(), dpi=300)
    finally:
        i18n.set_language("en")


def test_their_money():
    assert [money.fmt(v, "PLN") for v in (45, 120, 1205)] == ["45 gr", "1,20 zł", "12,05 zł"]
    assert money.coin_label(50, "PLN") == "50 gr" and money.coin_label(500, "PLN") == "5 zł"
    assert [money.fmt(v, "SEK") for v in (4500, 1250)] == ["45 kr", "12,50 kr"] and money.coin_label(1000, "SEK") == "10 kr"
    for code, cur in (("pl", "PLN"), ("sv", "SEK")):
        i18n.set_language(code)
        try:
            assert money.currency("auto") == cur
        finally:
            i18n.set_language("en")


@pytest.mark.parametrize("cur", ["PLN", "SEK"])
def test_złoty_and_kronor_sums_add_up(cur):
    from inkengine.patterns import maths

    def cents(text):
        if text.endswith(" gr"):
            return int(text[:-3])
        return round(float(re.sub(r"[^\d,]", "", text).replace(",", ".")) * 100)

    for c in range(1, 11):
        for a, sign, b, answer, _blank in maths.make_sheet(mulberry32(c * 5), c, "money", cur):
            if sign == "coins":
                assert set(b) <= set(money.COINS[cur]) and cents(answer) == sum(b)
                continue
            got = cents(a) + cents(b) if sign == "+" else cents(a) - cents(b)
            assert got == cents(answer) >= 0
            if cur == "SEK":
                assert cents(a) % 100 == cents(b) % 100 == 0   # whole kronor: no öre coins


def test_polish_cryptograms_have_a_symbol_for_every_letter():
    i18n.set_language("pl")
    try:
        p = cryptogram.make(mulberry32(3), 9, Settings(crypto_source="custom", crypto_text="Xawery ąćęłńóśźż"))
        assert len(set(p["code"].values())) == len(p["code"]) == 35 and max(p["code"].values()) == 34
        ctx = RecordingCanvas()
        for k in range(36):
            cryptogram.symbol(ctx, k, 50, 50, 10, 1)
        assert ctx.ops
    finally:
        i18n.set_language("en")


def test_polish_handwriting_has_its_school_style_and_swedish_falls_back_to_englands():
    from inkengine.qt import joined_family
    assert joined_family("pl") == "Playwrite PL" and joined_family("sv") == "Playwrite GB J"
    assert trace.HANDS["pl"] == "Poland"


def test_the_command_line_chooses_the_language(tmp_path):
    from inkengine import __main__ as cli
    try:
        cli.main(["words", "--lang", "sv", "--seed", "3", "-o", str(tmp_path / "ord.svg")])
        assert i18n.LANG == "sv" and "Hitta de här orden" in (tmp_path / "ord.svg").read_text(encoding="utf-8")
    finally:
        i18n.set_language("en")
