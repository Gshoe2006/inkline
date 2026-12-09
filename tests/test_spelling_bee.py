"""Spelling test → Mode → Spelling bee (inkengine/patterns/spelltest.py): the caller's sheet."""
import re

import pytest
from PySide6.QtWidgets import QApplication

from inkengine import i18n
from inkengine.canvas import RecordingCanvas
from inkengine.page import Settings, design_box, geometry, has_answer, single_page
from inkengine.patterns import GENERATORS, spelltest
from inkengine.patterns.spelling import difficulty, tricks
from inkengine.patterns.words import THEMES
from inkengine.rng import mulberry32

LANGS = ["en", "es", "fr", "pt", "de", "it", "nl", "pl", "sv", "ja", "uk", "ru", "zh", "ko", "ar", "he"]
OWN = "because, friend, said, would, could, people, beautiful, enough, though, thought, through, separate, café"


@pytest.fixture(autouse=True)
def app():
    QApplication.instance() or QApplication([])
    yield
    i18n.set_language("en")


class Texts(RecordingCanvas):
    def __init__(self, *a):
        super().__init__(*a)
        self.texts = []

    def fill_text(self, text, x, y, max_width=None):
        super().fill_text(text, x, y, max_width)
        w = self.measure_text(text)
        left = {"center": x - w / 2, "right": x - w, "end": x - w}.get(self.st.text_align, x)
        self.texts.append((text, left, left + w, y))


def _sheet(c=5, seed=1, **kw):
    return spelltest.bee_words(mulberry32(seed), c, kw.get("theme", "animals"), kw.get("own", ""))


def test_a_bee_has_no_answer_page_and_a_test_still_does():
    assert not has_answer("spelltest", Settings(gen="spelltest", spell_kind="bee"))
    assert has_answer("spelltest", Settings(gen="spelltest"))


def test_complexity_sets_the_rounds():
    assert [spelltest.bee_rounds(c) for c in (1, 3, 4, 7, 8, 10)] == [2, 2, 3, 3, 4, 4]
    for c in (1, 5, 9):
        assert len(_sheet(c)["rounds"]) == spelltest.bee_rounds(c)


def test_rounds_get_harder_and_spare_words_are_the_hardest():
    for theme in ("animals", "space", "ocean"):
        sheet = _sheet(6, theme=theme)
        scores = [difficulty(w) for r in sheet["rounds"] for w in r] + [difficulty(w) for w in sheet["spare"]]
        assert scores == sorted(scores)
        assert len(sheet["spare"]) == spelltest.BEE_SPARE
        words = [w for r in sheet["rounds"] for w in r] + sheet["spare"]
        assert len(words) == len(set(words)) and set(words) <= set(THEMES[theme].split())


def test_a_short_word_hard_to_spell_comes_after_a_longer_easy_one():
    assert difficulty("rhythm") > difficulty("planet") and difficulty("knight") > difficulty("parrot")
    assert difficulty("giraffe") > difficulty("penguin")   # the same length near enough: ff and a silent e
    sheet = _sheet(5, theme="custom", own="rhythm, planet, cat, knight, garden, sun")
    words = [w for r in sheet["rounds"] for w in r]
    assert words.index("rhythm") > words.index("planet") and words.index("knight") > words.index("garden")
    assert words[:2] in (["cat", "sun"], ["sun", "cat"])


@pytest.mark.parametrize("lang, easy, hard", [
    ("fr", "chat", "oiseau"), ("de", "Hund", "Fahrrad"), ("es", "gato", "hormiga"), ("it", "cane", "coniglio"),
    ("pt", "gato", "coelho"), ("nl", "kat", "trein"), ("sv", "katt", "hjort"), ("pl", "kot", "żyrafa"),
    ("ru", "кот", "лестница"), ("uk", "кіт", "сьогодні"), ("ar", "قط", "أرنب"), ("he", "דג", "צבע"),
])
def test_each_language_has_its_own_spots(lang, easy, hard):
    assert difficulty(hard, lang) > difficulty(easy, lang) and tricks(hard, lang)
    assert difficulty("猫", "zh") == 1 and difficulty("ねこ", "ja") == 2   # no rules: its length


def test_the_youngest_get_the_shortest_words_and_the_oldest_the_longest():
    young = [w for r in _sheet(1)["rounds"] for w in r]
    old = [w for r in _sheet(10)["rounds"] for w in r]
    assert sum(map(len, young)) / len(young) < sum(map(len, old)) / len(old)
    assert min(map(len, young)) <= min(map(len, old))


def test_your_own_words_are_all_used_as_written():
    sheet = _sheet(1, theme="custom", own=OWN + ", Said")
    words = [w for r in sheet["rounds"] for w in r] + sheet["spare"]
    assert sorted(words) == sorted(OWN.split(", "))   # "Said" again is a repeat; café keeps its accent
    few = _sheet(5, theme="custom", own="cat, dog")
    assert few["spare"] == [] and [w for r in few["rounds"] for w in r] in (["cat", "dog"], ["dog", "cat"])
    many = ", ".join(f"word{chr(97 + a)}{chr(97 + b)}" for a in range(7) for b in range(7))
    capped = _sheet(5, theme="custom", own=many)
    assert sum(map(len, capped["rounds"])) + len(capped["spare"]) == spelltest.BEE_MAX_OWN


def test_the_same_seed_gives_the_same_bee():
    assert _sheet(seed=4) == _sheet(seed=4)


@pytest.mark.parametrize("orient", ["portrait", "landscape"])
def test_the_sheet_fits_the_page(orient):
    for c in (1, 5, 10):
        for own in ("", OWN, ", ".join(["extraordinarily"] * 1) + ", " + ", ".join(f"w{k}abc" for k in range(39))):
            s = Settings(gen="spelltest", spell_kind="bee", complexity=c, orient=orient, dpi=100, title="Bee",
                         ws_theme="custom" if own else "space", ws_words=own)
            g = geometry(s)
            box = design_box(g, single_page(s), s)
            ctx = Texts()
            out = GENERATORS["spelltest"](ctx, box, mulberry32(c), c, s, lw=2, dpi=g.dpi)
            assert out["rounds"]
            for text, left, right, y in ctx.texts:
                assert box.x - 2 <= left and right <= box.x + box.w + 2 and box.y <= y <= box.y + box.h + 2, (c, text)
            for op in ctx.ops:
                if op[0] == "stroke_rect":
                    x, y, w, h = op[1:5]
                    assert box.x - 2 <= x and x + w <= box.x + box.w + 2 and y + h <= box.y + box.h + 2


def test_every_word_and_round_is_on_the_sheet():
    ctx = Texts()
    s = Settings(gen="spelltest", spell_kind="bee", complexity=8)
    out = GENERATORS["spelltest"](ctx, design_box(geometry(s), single_page(s), s), mulberry32(2), 8, s, dpi=300)
    texts = [t[0] for t in ctx.texts]
    for word in [w for r in out["rounds"] for w in r] + out["spare"]:
        assert word in texts
    assert texts.count("Round 1") == 2   # its heading, and its column in the table of spellers
    assert "Spellers" in texts and "Spare words, for a tie" in texts


@pytest.mark.parametrize("lang", LANGS)
def test_it_is_written_in_each_language(lang):
    i18n.set_language(lang)
    i18n.MISSING.clear()
    s = Settings(gen="spelltest", spell_kind="bee", complexity=6, dpi=60)
    ctx = Texts()
    out = GENERATORS["spelltest"](ctx, design_box(geometry(s), single_page(s), s), mulberry32(3), 6, s, dpi=60)
    assert sum(map(len, out["rounds"])) >= 6
    assert sorted(m for m in i18n.MISSING if re.search(r"[A-Za-z]{2}", m)) == []


def test_inklines_words_come_with_what_they_mean():
    from inkengine.patterns import vocab
    for c in (1, 5, 9):
        s = Settings(gen="spelltest", spell_kind="bee", bee_from="words", complexity=c)
        sheet = spelltest.bee_sheet(mulberry32(4), c, s)
        words = [w for r in sheet["rounds"] for w in r] + sheet["spare"]
        assert len(sheet["rounds"]) == spelltest.bee_rounds(c) and len(sheet["spare"]) == spelltest.BEE_SPARE
        assert all(len(r) <= spelltest.BEE_PER_ROUND_MEANINGS for r in sheet["rounds"])
        step = vocab.step_for(c)
        known = dict(p for k in range(max(1, step - 1), step + 1) for p in vocab.parse(vocab.WORDS["en"][k]))
        assert all(sheet["meanings"][w] == known[w] for w in words)
    ctx = Texts()
    s = Settings(gen="spelltest", spell_kind="bee", bee_from="words", complexity=7)
    out = GENERATORS["spelltest"](ctx, design_box(geometry(s), single_page(s), s), mulberry32(2), 7, s, dpi=300)
    texts = [t[0] for t in ctx.texts]
    assert all(w in texts and out["meanings"][w] in texts for r in out["rounds"] for w in r)
    assert "Say each word, what it means and the word again. Spell it right to stay in." in texts
    assert spelltest.bee_sheet(mulberry32(2), 7, Settings(spell_kind="bee")).get("meanings") is None   # the default


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("orient", ["portrait", "landscape"])
def test_a_bee_with_meanings_fits_the_page_in_each_language(lang, orient):
    i18n.set_language(lang)
    for c in (2, 9):
        s = Settings(gen="spelltest", spell_kind="bee", bee_from="words", complexity=c, orient=orient, dpi=100)
        g = geometry(s)
        box = design_box(g, single_page(s), s)
        ctx = Texts()
        out = GENERATORS["spelltest"](ctx, box, mulberry32(c), c, s, lw=2, dpi=g.dpi)
        assert out["meanings"]
        for text, left, right, y in ctx.texts:
            assert box.x - 2 <= left and right <= box.x + box.w + 2 and box.y <= y <= box.y + box.h + 2, (lang, c, text)


def test_the_sidebar_offers_bee_words_only_for_a_bee_and_hides_words_from_for_inklines(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path))
    from inkapp.window import Window
    from helpers import settle_layouts
    w = Window("8.1.0", remember=False)
    w.show()
    try:
        sb = w.sidebar

        def pick(combo, value):
            combo.set_value(value)
            settle_layouts()

        pick(sb.gen, "spelltest")
        assert not sb.shown(sb.bee_from_row) and sb.shown(sb.ws_theme_row)
        pick(sb.spell_kind, "bee")
        assert sb.shown(sb.bee_from_row) and sb.shown(sb.ws_theme_row)
        pick(sb.bee_from, "words")
        assert w.state.settings.bee_from == "words" and not sb.shown(sb.ws_theme_row)
        pick(sb.spell_kind, "test")   # back to a test: its words from Words from again
        assert not sb.shown(sb.bee_from_row) and sb.shown(sb.ws_theme_row)
        pick(sb.gen, "words")   # another pattern sharing Words from: there as ever
        assert sb.shown(sb.ws_theme_row)
    finally:
        w.close()
        w.deleteLater()
