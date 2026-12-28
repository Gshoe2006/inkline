"""Vocabulary (inkengine/patterns/vocab.py): words and their meanings, to match, write and use."""
import re

import pytest
from PySide6.QtWidgets import QApplication

from inkengine import i18n
from inkengine.box import Box
from inkengine.canvas import RecordingCanvas
from inkengine.page import PageSpec, Settings, answer_page, design_box, draw_page, geometry, has_answer, single_page
from inkengine.patterns import GENERATORS, HAS_ANSWER, NAMES, RTL_MIRRORED, vocab
from inkengine.rng import mulberry32

LANGS = ["en", "es", "fr", "pt", "de", "it", "nl", "pl", "sv", "ja", "uk", "ru", "zh", "ko", "ar", "he"]
MINE = "enormous: very big; fragile: easily broken; ancient: very old; curious: wanting to know; gloomy: dark and sad"


@pytest.fixture(autouse=True)
def app():
    QApplication.instance() or QApplication([])
    yield
    i18n.set_language("en")


class Texts(RecordingCanvas):
    """Notes each piece of text with where it starts and ends."""

    def __init__(self, *a):
        super().__init__(*a)
        self.texts = []

    def fill_text(self, text, x, y, max_width=None):
        super().fill_text(text, x, y, max_width)
        w = self.measure_text(text)
        left = {"center": x - w / 2, "right": x - w, "end": x - w}.get(self.st.text_align, x)
        self.texts.append((text, left, left + w, y, self.st.fill_style))


def _draw(c=5, solve=False, box=Box(0, 0, 2400, 3000), seed=1, **kw):
    ctx = Texts()
    out = GENERATORS["vocab"](ctx, box, mulberry32(seed), c, Settings(gen="vocab", complexity=c, **kw), lw=4,
                              dpi=300, solve=solve)
    return ctx, out


def test_it_is_a_pattern_with_an_answer_page():
    assert NAMES["vocab"] == "Vocabulary" and "vocab" in HAS_ANSWER and "vocab" in RTL_MIRRORED
    assert has_answer("vocab", Settings(gen="vocab"))


def test_your_words_are_read_as_typed():
    got = vocab.parse("Enormous: very big\nfragile：easily broken; no meaning; : no word; enormous: again; café: a place")
    assert got == [("Enormous", "very big"), ("fragile", "easily broken"), ("café", "a place")]


def test_your_words_typed_with_full_width_or_arabic_separators():
    assert vocab.parse("猫：喵喵叫；狗：汪汪叫") == [("猫", "喵喵叫"), ("狗", "汪汪叫")]
    assert vocab.parse("时间：早上：七点") == [("时间", "早上：七点")]   # a later colon stays in the meaning, as typed
    assert vocab.parse("قطة: حيوان، أليف؛ شمس: نجم") == [("قطة", "حيوان، أليف"), ("شمس", "نجم")]
    from inkengine.listsep import partition_colon
    assert partition_colon("a: b: c") == "a: b: c".partition(":") and partition_colon("x") == ("x", "", "")
    assert partition_colon("猫：喵:叫") == ("猫", "：", "喵:叫") and partition_colon("猫:喵：叫") == ("猫", ":", "喵：叫")


def test_a_meaning_given_twice_is_used_once():
    assert vocab.parse("cat: a pet; dog: a pet; fish: swims") == [("cat", "a pet"), ("fish", "swims")]


def test_what_is_typed_is_cleaned_and_capped():
    got = vocab.parse("a‮b" + "x" * 40 + ": " + "m" * 200)
    assert got[0][0] == ("ab" + "x" * 40)[:vocab.MAX_WORD] and len(got[0][1]) == vocab.MAX_MEANING


def test_complexity_sets_how_many_words_and_the_sections():
    assert [vocab.count_for(c) for c in range(1, 11)] == [4, 4, 5, 5, 6, 6, 7, 7, 8, 8]
    assert [vocab.kind_for(c) for c in (1, 3, 4, 7, 8, 10)] == ["match", "match", "write", "write", "all", "all"]
    assert vocab.kind_for(1, Settings(vocab_kind="all")) == "all"
    for c in (1, 5, 10):
        _ctx, out = _draw(c)
        assert len(out["words"]) == vocab.count_for(c) and out["kind"] == vocab.kind_for(c)


def test_each_section_is_on_the_page_for_its_kind():
    heads = {"match": "Draw a line from each word to what it means.",
             "write": "Which word? Write the word from the word bank.",
             "use": "Use it: write a sentence with each word."}
    for kind, want in (("match", {"match"}), ("write", {"match", "write"}), ("all", {"match", "write", "use"})):
        ctx, out = _draw(vocab_kind=kind)
        texts = {t[0] for t in ctx.texts}
        assert {k for k, h in heads.items() if h in texts} == want, kind
        assert len(out["use"]) == (vocab.USE_MOST if kind == "all" else 0)


def test_the_words_come_from_the_theme_or_your_own():
    _ctx, out = _draw(vocab_theme="space")
    space = [w for w, _m in vocab.parse(vocab.THEMES["space"])]
    assert set(out["words"]) <= set(space)
    _ctx, out = _draw(c=1, vocab_theme="custom", vocab_words=MINE)
    assert out["words"] == [w for w, _m in vocab.parse(MINE)]   # all of yours, whatever the complexity
    _ctx, out = _draw(vocab_theme="custom", vocab_words="one: just one")
    assert set(out["words"]) <= {w for w, _m in vocab.parse(vocab.THEMES["animals"])}   # too few: the theme's


def test_at_most_ten_of_your_words_and_the_note_says_so():
    many = "; ".join(f"word{chr(97 + k)}: meaning {chr(97 + k)}" for k in range(14))
    s = Settings(gen="vocab", vocab_theme="custom", vocab_words=many)
    _ctx, out = _draw(vocab_theme="custom", vocab_words=many)
    assert len(out["words"]) == vocab.MAX_OWN
    assert "10" in vocab.note(s)
    assert vocab.note(Settings(vocab_theme="custom", vocab_words="cat")) != ""
    assert vocab.note(Settings(vocab_theme="custom", vocab_words=MINE)) == ""
    assert vocab.note(Settings(vocab_theme="animals")) == ""


def test_meanings_to_match_are_mixed_up_so_none_sits_level():
    for seed in range(1, 30):
        sheet = vocab.make_sheet(mulberry32(seed), 5, Settings(vocab_theme="food"))
        meanings = [m for _w, m in sheet["words"]]
        assert sorted(sheet["meanings"]) == sorted(meanings)
        assert all(a != b for a, b in zip(sheet["meanings"], meanings))


def test_the_answer_page_draws_the_lines_and_writes_the_words_in_grey():
    plain, _ = _draw(vocab_kind="write")
    solved, out = _draw(vocab_kind="write", solve=True)
    grey = [t[0] for t in solved.texts if t[4] == "#666"]
    assert sorted(grey) == sorted(out["words"])
    lines = lambda ctx: sum(1 for op in ctx.ops if op[0] == "L")
    assert lines(solved) - lines(plain) == len(out["words"])


def test_the_same_seed_draws_the_same_page():
    assert _draw(seed=3)[0].ops == _draw(seed=3)[0].ops
    assert _draw(seed=3)[1] != _draw(seed=4)[1]


@pytest.mark.parametrize("orient", ["portrait", "landscape"])
@pytest.mark.parametrize("kind", ["match", "write", "all"])
def test_every_word_stays_on_the_page(orient, kind):
    for c in (1, 5, 10):
        for words in ("", MINE + "; perseverance: keeping on trying even when something is difficult or takes a long time"):
            s = Settings(gen="vocab", complexity=c, orient=orient, dpi=100, title="T", name_line=True, vocab_kind=kind,
                         vocab_theme="custom" if words else "ocean", vocab_words=words)
            g = geometry(s)
            box = design_box(g, single_page(s), s)
            ctx = Texts()
            GENERATORS["vocab"](ctx, box, mulberry32(c), c, s, lw=2, dpi=g.dpi)
            for text, left, right, y, _f in ctx.texts:
                assert box.x - 2 <= left and right <= box.x + box.w + 2 and box.y <= y <= box.y + box.h + 2, (c, text)
            draw_page(RecordingCanvas(), g, answer_page([PageSpec(gen="vocab", seed=c, c=c, label="x")]), s)


@pytest.mark.parametrize("lang", LANGS)
def test_it_draws_in_each_language_with_nothing_untranslated(lang):
    i18n.set_language(lang)
    i18n.MISSING.clear()
    for c in (2, 9):
        ctx, out = _draw(c, vocab_theme="space")
        assert len(out["words"]) == vocab.count_for(c)
        for text, left, right, _y, _f in ctx.texts:
            assert -2 <= left and right <= 2402, (lang, text)
    assert sorted(m for m in i18n.MISSING if re.search(r"[A-Za-z]{2}", m)) == []


def test_chinese_meanings_give_pinyin_only_to_the_youngest():
    i18n.set_language("zh")
    young = vocab.make_sheet(mulberry32(2), 2, Settings())
    old = vocab.make_sheet(mulberry32(2), 9, Settings())
    assert all("（" in m for _w, m in young["words"]) and not any("|" in m for _w, m in young["words"] + old["words"])
    assert not any("（" in m for _w, m in old["words"])


def test_words_to_learn_are_the_default_and_get_harder_with_complexity():
    assert Settings().vocab_theme == "words" and next(iter(vocab.SOURCES)) == "words"
    steps = [vocab.step_for(c) for c in range(1, 11)]
    assert steps == [1, 1, 1, 2, 2, 3, 3, 4, 4, 4]
    for c in (1, 4, 6, 9):
        _ctx, out = _draw(c)
        step = {w for w, _m in vocab.parse(vocab.WORDS["en"][vocab.step_for(c)])}
        assert set(out["words"]) <= step and len(out["words"]) == vocab.count_for(c)


@pytest.mark.parametrize("lang", LANGS)
def test_every_language_has_its_own_words_to_learn(lang):
    sets = vocab.WORDS[lang]
    assert sorted(sets) == [1, 2, 3, 4]
    words, meanings = [], []
    for step, text in sets.items():
        pairs = vocab.parse(text)
        assert len(pairs) == 16 and len(text.split(";")) == 16, (lang, step, len(pairs))
        for w, m in pairs:
            assert len(w) <= vocab.MAX_WORD and len(m) <= vocab.MAX_MEANING and w.lower() not in m.lower(), (lang, w)
        words += [w.lower() for w, _m in pairs]
        meanings += [m.lower() for _w, m in pairs]
    assert len(set(words)) == 64 and len(set(meanings)) == 64, lang
    if lang == "zh":
        assert all("|" in part for part in "; ".join(sets.values()).split(";"))
    if lang not in ("ja", "ko", "zh", "ar", "he"):   # older children's words are longer, on the whole
        first, last = (sum(map(len, (w for w, _m in vocab.parse(sets[s])))) for s in (1, 4))
        assert last > first, lang
    i18n.set_language(lang)
    for c in (2, 9):
        ctx, out = _draw(c)
        assert len(out["words"]) == vocab.count_for(c)
        for text, left, right, _y, _f in ctx.texts:
            assert -2 <= left and right <= 2402, (lang, text)


@pytest.mark.parametrize("lang", LANGS)
def test_inklines_meanings_read_at_or_below_their_step(lang):
    """Inkline's reading level check (readability.py) on each step's meanings, read as sentences: at most about the
    level of the step's age (1 for ages 4-6, 2 for 7-9, 3 for 10+), so a child can read what a word means."""
    from inkengine import readability
    most = {1: 1.5, 2: 2.0, 3: 2.5, 4: 3.0}
    for step, text in vocab.WORDS[lang].items():
        meanings = ". ".join(m.split("|")[0].strip() for _w, m in vocab.parse(text)) + "."
        lvl = readability.level(meanings, lang)
        assert lvl is None or lvl <= most[step], (lang, step, round(lvl, 2))
