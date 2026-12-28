"""Term planner: several weeks of worksheet packs in one booklet, getting harder week by week, without repeats."""

import pytest

from helpers import settle, settle_layouts

from inkengine import ages, book, i18n, pack, term
from inkengine.page import Settings


def seeds(n=40):
    return [1000 + k for k in range(n)]


def make(**kw):
    return term.term(Settings(**kw), seeds())


def test_a_term_is_five_sheets_a_week_and_one_booklet_with_its_answers():
    out = make(age="7-9", pack_theme="animals", pack_weeks=6)
    pages = out["page_list"]
    assert len(pages) == out["pages"] == 30
    assert [p["gen"] for p in pages] == list(pack.DAYS) * 6
    assert [p["seed"] for p in pages] == seeds(30)
    assert out["booklet"] and out["cover"] and out["key"] and out["name_line"] and out["page_nums"]
    kinds = [p.kind for p in book.book_pages(Settings(**out))]
    assert kinds[0] == "cover" and kinds.count("design") == 30 and kinds[-1] == "answers"


def test_each_week_has_the_next_theme_starting_with_the_one_chosen():
    pages = make(pack_theme="space", pack_weeks=8)["page_list"]
    assert [p["ws_theme"] for p in pages[3::5]] == ["space", "ocean", "weather", "sports", "animals", "food", "space", "ocean"]
    assert all(p["cross_theme"] == p["ws_theme"] for p in pages)
    assert term.themes("halloween", 3) == ["halloween", "animals", "food"]


@pytest.mark.parametrize("age", ["4-6", "7-9", "10+"])
def test_the_weeks_get_harder_from_the_ages_level(age):
    n = 8
    pages = make(age=age, pack_theme="food", pack_weeks=n)["page_list"]
    for d, gen in enumerate(pack.DAYS):
        levels = [p["complexity"] for p in pages[d::5]]
        assert levels[0] == ages.COMPLEXITY[gen][age]
        assert levels == sorted(levels) and levels[-1] > levels[0] and levels[-1] <= 10
    assert all(p["maths_kind"] == ages.EXTRAS[age]["maths_kind"] for p in pages)   # the age's sums all term


def test_sight_words_dont_repeat_until_the_list_has_gone_round():
    pages = make(pack_theme="sight1", pack_weeks=8)["page_list"]
    weeks = [pack.spelling_list(p["ws_words"]) for p in pages[1::5]]
    assert all(len(w) == pack.SIGHT_WEEK for w in weeks)
    pool = set(term.words.THEMES["sight1"].split())
    seen = []
    for w in weeks:
        assert set(w) <= pool and len(set(w)) == len(w)
        if len(seen) + len(w) <= len(pool):
            assert not set(seen) & set(w)   # nothing again until every word has had a week
        seen += w
    assert make(pack_theme="sight1", pack_weeks=8)["pack_theme"] == "sight1"


def test_spelling_words_are_separated_week_by_week():
    text = "cat, dog, hat; sun moon star;; red, blue"
    assert term.week_lists("cat dog\nsun; red") == [["cat", "dog"], ["sun"], ["red"]]
    assert term.week_lists(text) == [["cat", "dog", "hat"], ["sun", "moon", "star"], ["red", "blue"]]
    i18n.set_language("zh")
    try:   # full-width semicolons between weeks, full-width and enumeration commas between words
        assert term.week_lists("猫，狗；太阳、月亮") == [["猫", "狗"], ["太阳", "月亮"]]
    finally:
        i18n.set_language("en")
    out = make(pack_theme="spelling", pack_words=text, pack_weeks=8)
    assert out["pages"] == 15 and out["pack_theme"] == "spelling"
    assert [p["ws_words"] for p in out["page_list"][1::5]] == ["cat, dog, hat", "sun, moon, star", "red, blue"]
    assert make(pack_theme="spelling", pack_words=text, pack_weeks=2)["pages"] == 10
    assert term.weeks_for(Settings(pack_theme="spelling", pack_words=text, pack_weeks=8)) == 3
    empty = make(pack_theme="spelling", pack_words=" \n ", pack_weeks=3)
    assert empty["pages"] == 15 and empty["page_list"][3]["ws_theme"] == "animals"


def test_the_teachers_own_days_are_kept_every_week():
    days = ("clock", "bonds", "logic", "sudoku", "maze")
    pages = make(pack_theme="ocean", pack_days=",".join(days), pack_weeks=3)["page_list"]
    assert [p["gen"] for p in pages] == list(days) * 3


def test_a_term_is_made_the_same_way_every_time_and_is_kept_as_saved():
    a = make(pack_theme="sight2", pack_weeks=5)
    assert a == make(pack_theme="sight2", pack_weeks=5)
    back = Settings.from_dict(Settings(**a).to_dict())
    assert back.page_list == a["page_list"] and back.pack_weeks == 1   # pack_weeks isn't part of the booklet made
    assert Settings.from_dict({"packWeeks": 99}).pack_weeks == term.MAX_WEEKS


def test_terms_follow_the_language():
    i18n.set_language("fr")
    try:
        pages = make(pack_theme="sight1", pack_weeks=2)["page_list"]
        pool = set(term.words.THEMES_BY_LANGUAGE["fr"]["sight1"].split())
        assert set(pack.spelling_list(pages[1]["ws_words"])) <= pool
    finally:
        i18n.set_language("en")


@pytest.fixture
def win(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path))
    from inkapp.window import Window
    w = Window("8.0.0", remember=False)
    w.show()
    settle(w)
    yield w
    w.close()
    w.deleteLater()


def test_weeks_turns_the_pack_button_into_a_term_and_undo_brings_back_what_was_there(win):
    sb = win.sidebar
    assert sb.pack_btn.text() == "Make a week of worksheets"
    win.state.update(age="4-6", pack_theme="ocean", pack_weeks=4)
    sb.load()
    settle_layouts()
    assert sb.pack_btn.text() == "Make 4 weeks of worksheets" and sb.pack_btn.isEnabled()
    assert sb.pack_hint.text().startswith("4 weeks, each a little harder than the last")
    before = win.state.settings
    sb.pack_btn.click()
    settle(win)
    s = win.state.settings
    assert len(s.page_list) == 20 and s.booklet and s.pack_weeks == 4
    assert [p["ws_theme"] for p in s.page_list[3::5]] == ["ocean", "weather", "sports", "animals"]
    assert sb.page_list.count() == 20
    assert win.history.undoText() == "Make 4 weeks of worksheets"
    assert "Made 4 weeks of worksheets for ages 4–6" in sb.status.text()
    win.history.undo()
    assert win.state.settings.page_list == before.page_list


def test_a_spelling_term_needs_a_week_of_words_and_says_how_to_add_more(win):
    sb = win.sidebar
    win.state.update(pack_theme="spelling", pack_words="", pack_weeks=6)
    sb.load()
    settle_layouts()
    assert not sb.pack_btn.isEnabled() and ";" in sb.pack_hint.text()
    assert "between weeks" in sb.pack_words.placeholderText()
    win.state.update(pack_words="cat, hat; sun, fun")
    sb.load()
    settle_layouts()
    assert sb.pack_btn.text() == "Make 2 weeks of worksheets"
    assert "for more weeks" in sb.pack_hint.text()
    win.state.update(pack_weeks=1)
    sb.load()
    assert sb.pack_btn.text() == "Make a week of worksheets" and "between weeks" not in sb.pack_words.placeholderText()


def test_the_week_preset_stays_a_week_whatever_weeks_says(win):
    win.state.update(pack_weeks=5)
    win.sidebar.load()
    win._apply_preset("b", "Worksheet pack: a week, with answers")
    settle(win)
    assert len(win.state.settings.page_list) == 5
