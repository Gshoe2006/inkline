"""Worksheet packs: a week of worksheets for one age and theme, as a booklet built page by page."""

import pytest

from helpers import settle, settle_layouts
from inkapp import jobs
from inkengine import ages, book, i18n, pack
from inkengine.page import Settings

PRESET = "Worksheet pack: a week, with answers"


@pytest.mark.parametrize("age", ["4-6", "7-9", "10+"])
def test_a_week_is_five_worksheets_set_for_the_age(age):
    out = pack.week(Settings(age=age, pack_theme="space"), [11, 12, 13, 14, 15])
    pages = out["page_list"]
    assert [p["gen"] for p in pages] == ["maths", "trace", "crossword", "words", "maze"]
    assert [p["seed"] for p in pages] == [11, 12, 13, 14, 15]
    for p in pages:
        assert p["complexity"] == ages.COMPLEXITY[p["gen"]][age]
        assert p["maths_kind"] == ages.EXTRAS[age]["maths_kind"] and p["trace_source"] == ages.EXTRAS[age]["trace_source"]
        assert p["ws_theme"] == p["cross_theme"] == "space" and p["maze_shape"] == "rect" and not p["cbn"]
    assert out["booklet"] and out["key"] and out["cover"] and out["name_line"] and out["age"] == age
    assert out["weight"] == ages.EXTRAS[age]["weight"] and out["pages"] == 5 and out["gen"] == "maths"
    s = Settings(**{k: v for k, v in out.items()})
    kinds = [p.kind for p in book.book_pages(s)]
    assert kinds[0] == "cover" and kinds.count("design") == 5 and kinds[-1] == "answers"


def test_older_children_trace_the_themes_words_and_any_age_means_the_middle():
    out = pack.week(Settings(age="10+", pack_theme="food"), [1] * 5)
    assert out["page_list"][1]["trace_text"].split(", ")[:2] == ["apple", "banana"]
    assert pack.week(Settings(age="any"), [1] * 5)["age"] == pack.DEFAULT_AGE
    ocean = pack.week(Settings(pack_theme="ocean"), [1] * 5)["page_list"]
    assert ocean[2]["cross_theme"] == ocean[3]["ws_theme"] == "ocean"
    assert pack.week(Settings(pack_theme="spelling", pack_words=" , "), [1] * 5)["pack_theme"] == "animals"
    i18n.set_language("fr")
    try:
        assert pack.theme_words("food", 2) == ["pomme", "banane"]
    finally:
        i18n.set_language("en")


@pytest.fixture
def win(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path))
    from inkapp.window import Window
    w = Window("5.1.0", remember=False)
    w.show()
    settle(w)
    yield w
    w.close()
    w.deleteLater()


@pytest.mark.parametrize("lang, first, last", [("en", "Monday", "Friday"), ("de", "Montag", "Freitag"),
                                               ("ar", "الأحد", "الخميس"), ("he", "ראשון", "חמישי")])
def test_the_pack_names_the_school_week_of_its_language(lang, first, last, tmp_path, monkeypatch):
    """Sunday to Thursday where schools keep that week (Arabic, Hebrew), Monday to Friday elsewhere: the sidebar's
    five days are named so. The sheets themselves are the same five, in the same order."""
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path))
    i18n.set_language(lang)
    try:
        names = [i18n.tr(d) for d in pack.day_names()]
        assert len(names) == 5 and names[0] == first and names[-1] == last
        from inkapp.window import Window
        w = Window("5.1.0", remember=False)
        shown = [c.accessibleName() for c in w.sidebar.pack_day_combos]
        assert shown == names
        w.close()
    finally:
        i18n.set_language("en")
    assert pack.days_for(Settings(), False) == pack.DAYS   # the sheets don't depend on the language


def test_the_pack_hint_and_message_keep_german_nouns_capitalised(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path))
    i18n.set_language("de")
    try:
        from inkapp.window import Window
        w = Window("5.1.0", remember=False)
        w.show()
        settle(w)
        w.state.update(age="7-9")
        w.sidebar.load()
        settle_layouts()
        hint = w.sidebar.pack_hint.text()
        assert "7–9 Jahren" in hint and "jahre" not in hint, hint
        w.sidebar.pack_btn.click()
        settle(w)
        status = w.sidebar.status.text()
        assert "7–9 Jahren" in status and "jahre" not in status and "Tiere" in status, status
        w.close()
    finally:
        i18n.set_language("en")


def test_the_preset_makes_the_pack_for_the_age_chosen_and_undoes_in_one_step(win):
    win.state.update(age="4-6")
    win.sidebar.load()
    before = win.state.settings
    win._apply_preset("b", PRESET)
    settle(win)
    s = win.state.settings
    assert [p["gen"] for p in s.page_list] == list(pack.DAYS) and s.age == "4-6" and s.booklet
    assert win.history.undoText() == f"“{PRESET}”"
    assert "ages 4–6" in win.sidebar.status.text() and "Animals" in win.sidebar.status.text()
    assert not win.sidebar.shown(win.sidebar.pack_words_row)
    assert win.sidebar.page_list.count() == 5   # the page list shows the five pages to change
    win.history.undo()
    assert win.state.settings.page_list == before.page_list and not win.state.settings.booklet
    win.history.redo()
    again = win.state.settings.page_list
    win._apply_preset("b", PRESET)   # chosen again: new designs
    assert [p["seed"] for p in win.state.settings.page_list] != [p["seed"] for p in again]


def test_a_pack_for_every_child_with_a_teachers_answer_book(win):
    win._apply_preset("b", PRESET)
    settle(win)
    j = jobs.job(win.state, copies=3, answer_book=True)
    per_child = 1 + 5   # cover and five worksheets; the answers go to the teacher's book
    assert j.count >= 3 * per_child + 1 and j.answers >= 1


def test_the_cover_says_worksheets():
    out = pack.week(Settings(), [1] * 5)
    cover = book.book_pages(Settings(**out))[0]
    assert cover.kind == "cover" and cover.title == "Worksheets"
    assert book.book_pages(Settings(**{**out, "title": "Week 3"}))[0].title == "Week 3"


def test_spelling_words_typed_with_full_width_or_arabic_separators():
    assert pack.spelling_list("cat, dog;sun\nhat cat") == ["cat", "dog", "sun", "hat"]   # ASCII as before
    i18n.set_language("zh")
    try:
        assert pack.spelling_list("小明，小红、小华；猫") == ["小明", "小红", "小华", "猫"]
    finally:
        i18n.set_language("en")
    i18n.set_language("ar")
    try:
        assert pack.spelling_list("قطة، كلب؛ شمس") == ["قطة", "كلب", "شمس"]
    finally:
        i18n.set_language("en")


def test_a_spelling_week_uses_the_words_every_day():
    out = pack.week(Settings(age="7-9", pack_theme="spelling", pack_words="because, Friend; said\nsaid which"), [1, 2, 3, 4, 5])
    pages = out["page_list"]
    # Monday look-say-cover-write-check, Tuesday word search, Wednesday missing letters, Thursday crossword, Friday's test
    assert [p["gen"] for p in pages] == ["lscwc", "words", "scramble", "crossword", "spelltest"]
    assert pages[2]["scramble_kind"] == "missing"
    listed = "because, Friend, said, which"
    assert all(p["ws_theme"] == "custom" and p["ws_words"] == listed for p in pages)
    from inkengine.patterns import crossword
    clues = crossword.parse_entries(pages[3]["cross_words"])
    assert [w for w, _c in clues] == ["BECAUSE", "FRIEND", "SAID", "WHICH"]
    for w, clue in clues:
        letters = clue.split(": ", 1)[1].replace(" ", "")
        assert clue.startswith("Unscramble: ") and sorted(letters) == sorted(w) and letters != w


def test_the_booklet_section_makes_a_pack_from_its_own_controls(win):
    sb = win.sidebar
    win.state.update(age="10+")
    sb.load()
    sb.pack_theme.set_value("spelling")
    settle_layouts()
    assert win.sidebar.shown(sb.pack_words_row) and not sb.pack_btn.isEnabled()   # no words yet, and it says so
    assert sb.pack_hint.text() == "Type this week's spelling words to make the pack."
    sb.pack_words.setText("rain, cloud, thunder")
    sb.pack_words.editingFinished.emit()
    settle_layouts()
    assert sb.pack_btn.isEnabled() and "missing letters" in sb.pack_hint.text() and "ages 10+" in sb.pack_hint.text()
    sb.pack_btn.click()
    settle(win)
    s = win.state.settings
    assert [p["gen"] for p in s.page_list][-2:] == ["crossword", "spelltest"]
    assert s.page_list[2]["ws_words"] == "rain, cloud, thunder"
    assert win.history.undoText() == "Make a week of worksheets"


def test_a_week_of_the_teachers_own_days():
    s = Settings(age="4-6", pack_days="early,trace,bingo,clock,reading")
    w = pack.week(s, list(range(5)))
    assert [p["gen"] for p in w["page_list"]] == ["early", "trace", "bingo", "clock", "reading"]
    assert all(p["complexity"] == ages.COMPLEXITY[p["gen"]]["4-6"] for p in w["page_list"])
    sp = pack.week(Settings(pack_days="maths,trace,words,maze,spelltest", pack_theme="spelling", pack_words="sun, rain"),
                   list(range(5)))
    assert [p["gen"] for p in sp["page_list"]] == ["maths", "trace", "words", "maze", "spelltest"]
    assert sp["page_list"][2]["ws_words"] == "sun, rain"      # the word sheets still use the spelling words
    for bad in ("maths,trace", "maths,trace,words,maze,mandala", "", "a,b,c,d,e"):
        assert pack.chosen_days(bad) is None
        assert [p["gen"] for p in pack.week(Settings(pack_days=bad), list(range(5)))["page_list"]] == list(pack.DAYS)


def test_choosing_the_days_in_the_booklet_section(win):
    sb = win.sidebar
    assert [c.value() for c in sb.pack_day_combos] == list(pack.DAYS) and not sb.pack_days_reset.isEnabled()
    sb.pack_day_combos[4].set_value("bingo")                 # Friday: bingo
    settle_layouts()
    assert win.state.settings.pack_days == "maths,trace,crossword,words,bingo"
    assert "This week:" in sb.pack_hint.text() and "Bingo" in sb.pack_hint.text() and sb.pack_days_reset.isEnabled()
    assert win.state.preset_values()["pack_days"] == "maths,trace,crossword,words,bingo"   # kept in presets
    sb.pack_btn.click()
    settle(win)
    assert [p["gen"] for p in win.state.settings.page_list][-1] == "bingo"
    sb.pack_theme.set_value("spelling")                      # the teacher's days stay, whatever the theme
    settle_layouts()
    assert sb.pack_day_combos[4].value() == "bingo"
    sb.pack_days_reset.click()                               # Usual days: the spelling week's own
    settle_layouts()
    assert win.state.settings.pack_days == "" and [c.value() for c in sb.pack_day_combos] == list(pack.SPELLING_DAYS)
    sb.pack_day_combos[0].set_value("lscwc")                 # choosing the usual day again isn't a choice
    assert win.state.settings.pack_days == ""
