"""Reading level: how hard a teacher's own text is to read, under the fields it's typed in (inkengine/readability.py)."""

import pytest

from inkengine import i18n, readability
from inkengine.patterns.reading import passages
from conftest import settle

LANGS = ("ar", "de", "en", "es", "fr", "he", "it", "ja", "ko", "nl", "pl", "pt", "ru", "sv", "uk", "zh")


@pytest.mark.parametrize("lang", LANGS)
def test_the_level_is_right_for_passages_it_wasnt_fitted_on(lang, monkeypatch):
    """Each passage left out of the fit in turn: its level within half a level for most of them (the docstring's
    "about four in five"; measured from 67% (Chinese) to 90%)."""
    import numpy as np
    ps = passages(lang)
    easy = frozenset(c for p in ps if p["level"] == 1 for c in readability._cjk_chars(p["text"])) if lang == "zh" else \
        frozenset()
    x = np.array([readability._features(p["text"], lang, easy) + [1.0] for p in ps])
    y = np.array([p["level"] for p in ps], float)
    near = 0
    for i in range(len(ps)):
        keep = np.arange(len(ps)) != i
        coef, *_ = np.linalg.lstsq(x[keep], y[keep], rcond=None)
        near += abs(x[i] @ coef - y[i]) <= 0.5
    assert near >= 20, (lang, near)


def test_simple_and_hard_english():
    easy = "The cat sat on the mat. The dog ran to the park. Sam has a red hat."
    hard = ("Photosynthesis transforms sunlight into chemical energy, enabling plants to manufacture glucose. "
            "Consequently, ecosystems depend fundamentally on this extraordinary biochemical process.")
    assert readability.check(easy, "4-6", "en") == ("4-6", [])
    at, words = readability.check(hard, "7-9", "en")
    assert at == "10+" and "photosynthesis" in words and "consequently" in words


def test_too_little_text_has_no_level_but_can_have_hard_words():
    assert readability.level("A red car.", "en") is None
    assert readability.hard_words("A red car and a magnificent spaceship.", "4-6", "en") == ["magnificent", "spaceship"]


def test_names_endings_and_what_children_know_aren_t_hard():
    words = readability.hard_words("Yesterday Grandma visited Bethany. They jumped and played outside.", "4-6", "en")
    assert "Grandma" not in words and "Bethany" not in words   # names
    assert "jumped" not in words and "played" not in words      # "jump" and "play" with an ending
    assert readability.hard_words("Der Schmetterling fliegt.", "4-6", "de") == ["Schmetterling"]   # a noun, as written
    assert readability.hard_words("Elephants trumpet.", "10+", "en") == []   # long words are fine at 10+


def test_chinese_and_japanese_hard_words_are_runs_of_characters():
    words = readability.hard_words("光合成は植物が太陽の光を使って養分を作る仕組みです。", "4-6", "ja")
    assert "光合成" in words and "養分" in words


def test_the_language_in_use_is_the_default(monkeypatch):
    monkeypatch.setattr(i18n, "LANG", "de")
    assert readability.hard_words("Die Photosynthese verwandelt Licht.", "4-6") == ["Photosynthese", "verwandelt"]


# --- in the sidebar -----------------------------------------------------------------------------------------------
@pytest.fixture
def win(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path))
    from inkapp.window import Window
    w = Window("8.0.0", remember=False)
    w.show()
    settle(w)
    yield w
    w.history.setClean()
    w.close()


def _make(w, **settings):
    w.state.update(**settings)
    w.sidebar.load()
    w.sidebar.sync()


def test_a_note_under_your_sentences_says_the_level_and_the_hard_words(win):
    sb = win.sidebar
    _make(win, gen="drawread", draw_source="custom", age="4-6")
    hint = sb._reading_hints["draw_text"][0]
    assert hint.isHidden()   # nothing typed
    sb.draw_text.setText("The enormous elephant trumpeted magnificently. Everyone was astonished by the "
                         "spectacular performance in the circus tent.")
    assert hint.text().startswith("Reading level: about ages 10+, harder than ages 4–6.")
    assert "Words that may be hard for ages 4–6: enormous" in hint.text() and "and 3 more." in hint.text()
    sb.draw_text.setText("A red car; A dog in the rain; A big tree with three birds in it")
    assert hint.text() == "Reading level: about ages 4–6, the age chosen."
    _make(win, draw_source="builtin")   # Inkline's own sentences: no note
    assert hint.isHidden()


def test_word_lists_get_hard_words_only_and_only_for_an_age(win):
    sb = win.sidebar
    _make(win, gen="words", ws_theme="custom", age="4-6")
    sb.ws_words.setText("mum, dad, photosynthesis")
    hint = sb._reading_hints["ws_words"][0]
    assert hint.text() == "Words that may be hard for ages 4–6: photosynthesis."
    _make(win, age="any")
    assert hint.isHidden()


def test_fill_in_the_blanks_reads_its_sentences_and_words(win):
    sb = win.sidebar
    _make(win, gen="blanks", blanks_source="custom", age="4-6")
    sb.blanks_text.setText("jump, happy, extraordinary; The [dog] barked at the cat. A bird sang in the tall tree.")
    text = sb._reading_hints["blanks_text"][0].text()
    assert text.startswith("Reading level: about ages 4–6") and "extraordinary" in text


def test_reading_text_takes_what_children_read():
    from inkapp.sidebar import reading_text
    assert reading_text("jump; The [dog] barked.", "blanks") == "The dog barked."
    assert reading_text("cat: Says miaow; sun: Our nearest star", "clues") == "Says miaow; Our nearest star"
