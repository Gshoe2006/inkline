"""Each child's copy at their own level: a level after a name ("Ava (4-6)") or chosen in Names and levels…, and that
child's copy (a page, or a whole booklet or worksheet pack) made at it, with answers to match; kept in saved class
lists and projects."""

import json
from dataclasses import replace

import pytest
from PySide6.QtWidgets import QApplication, QDialog

from inkapp import classset, jobs, project, render
from inkapp.classset import ClassSet
from inkapp.state import State
from inkengine import ages
from inkengine.page import Settings


def _specs(job):
    """(settings, spec) each page of a job draws."""
    seen = []
    real = jobs.draw_page
    jobs.draw_page = lambda ctx, g, spec, s: seen.append((s, spec))
    try:
        for i in range(job.count):
            job.draw(None, i)
    finally:
        jobs.draw_page = real
    return seen


# --- typing a level ----------------------------------------------------------------------------------------------
def test_a_level_after_a_name_is_read_and_written_back():
    rows = classset.parse_class("Ava (4-6), Ben (7–9); Cara\n Dan [10+] , Sam (B), Eve ( 7 - 9 ), (4-6)")
    assert rows == [("Ava", "4-6"), ("Ben", "7-9"), ("Cara", ""), ("Dan", "10+"), ("Sam (B)", ""), ("Eve", "7-9"),
                    ("(4-6)", "")]   # brackets that aren't a level stay in the name; a level alone is a name
    assert classset.parse_names("Ava (4-6), Ben") == ["Ava", "Ben"]   # the level isn't printed
    assert classset.class_text(rows[:4]) == "Ava (4-6), Ben (7-9), Cara, Dan (10+)"
    assert classset.parse_class(classset.class_text(rows)) == rows
    assert classset.parse_class("Ava (12+)") == [("Ava (12+)", "")]   # not an age level Inkline has
    assert len(classset.parse_class(", ".join(f"N{i} (4-6)" for i in range(150)))) == classset.MAX_COPIES


def test_names_typed_with_full_width_or_arabic_commas_and_semicolons_are_each_a_name():
    assert classset.parse_names("小明，小红、小华；小丽") == ["小明", "小红", "小华", "小丽"]
    assert classset.parse_class("小明 (4-6)，小红") == [("小明", "4-6"), ("小红", "")]
    assert classset.parse_names("أحمد، سارة؛ ليلى") == ["أحمد", "سارة", "ليلى"]
    assert classset.parse_names(" Ana, Ben ;\nCara,, ") == ["Ana", "Ben", "Cara"]   # ASCII as before
    from inkapp import class_dialog, roster
    assert roster.clean("小明，小红") == class_dialog.clean_name("小明，小红") == "小明 小红"   # one name stays one


def test_the_pager_and_answers_call_a_level_by_its_age():
    cs = ClassSet(count=3, names=["Ava", "Ben", "Cara"], levels=["4-6", "", "10+"])
    assert [cs.label(i) for i in range(3)] == ["Copy 1 of 3 · Ava · Ages 4–6", "Copy 2 of 3 · Ben",
                                               "Copy 3 of 3 · Cara · Ages 10+"]
    assert ClassSet(count=2, names=["Ava", "Ben"]).label(1) == "Copy 2 of 2 · Ben"   # without levels, as before


# --- a copy at a level -------------------------------------------------------------------------------------------
@pytest.mark.parametrize("gen", ["maze", "words", "sudoku", "maths", "crossword", "bingo"])
def test_each_childs_page_is_made_at_their_level(gen):
    s = Settings(gen=gen, complexity=5, name_line=True, seed=7)
    j = jobs.job(State(s), names=["Ava", "Ben", "Cara", "Dan"], levels=["4-6", "7-9", "", "10+"], vary=True)
    drawn = _specs(j)
    want = [ages.COMPLEXITY[gen]["4-6"], ages.COMPLEXITY[gen]["7-9"], 5, ages.COMPLEXITY[gen]["10+"]]
    assert [spec.c for _s, spec in drawn] == want
    assert [st.complexity for st, _spec in drawn] == want   # drawn with that level's settings too
    assert [spec.filled_name for _s, spec in drawn] == ["Ava", "Ben", "Cara", "Dan"]


def test_a_level_changes_how_hard_not_what():
    s = Settings(gen="maths", maths_kind="times", complexity=5, weight=4, cbn_colours=9)
    at = classset.level_settings(s, "4-6")
    assert at.complexity == ages.COMPLEXITY["maths"]["4-6"]
    assert replace(at, complexity=5) == s   # the sums, the line weight, the crayons: as the teacher set them
    assert classset.level_settings(s, "") is s and classset.level_settings(s, "nope") is s


def test_answers_follow_each_copy_at_its_level():
    s = Settings(gen="maze", complexity=5, name_line=True, seed=11)
    j = jobs.job(State(s), names=["Ava", "Ben", "Cara"], levels=["4-6", "10+", ""], vary=True, answers=True)
    drawn = _specs(j)
    copies, keys = [sp for _s, sp in drawn[:3]], [sp for _s, sp in drawn[3:]]
    solved = [d for k in keys for d in k.items]
    assert [(d.seed, d.c) for d in solved] == [(c.seed, c.c) for c in copies]   # each answer is its copy's
    assert [d.key_label for d in solved] == ["Ava", "Ben", "Cara"]


def test_alike_copies_share_one_answer_for_each_level():
    s = Settings(gen="maze", complexity=5, name_line=True, seed=11)
    j = jobs.job(State(s), names=["Ava", "Ben", "Cara", "Dan"], levels=["4-6", "", "4-6", "10+"], vary=False,
                 answers=True)
    drawn = _specs(j)
    solved = [d for _s, k in drawn[4:] for d in k.items]
    assert [(d.c, d.key_label) for d in solved] == [(2, "Ages 4–6"), (5, "Page's level"), (8, "Ages 10+")]
    # one level for all: one answer for every copy, as before
    j = jobs.job(State(s), names=["Ava", "Ben"], levels=["7-9", "7-9"], vary=False, answers=True)
    solved = [d for _s, k in _specs(j)[2:] for d in k.items]
    assert [(d.c, d.key_label) for d in solved] == [(5, "Every copy")]


def test_bingo_has_a_callers_sheet_for_each_levels_cards():
    s = Settings(gen="bingo", complexity=5, name_line=True)
    j = jobs.job(State(s), names=["Ava", "Ben", "Cara"], levels=["4-6", "4-6", "10+"], answers=True)
    keys = [d for _s, k in _specs(j)[3:] for d in k.items]
    assert [(d.c, d.key_label) for d in keys] == [(1, "Caller's sheet for Ages 4–6"), (9, "Caller's sheet for Ages 10+")]


def test_each_childs_booklet_is_made_at_their_level():
    s = Settings(gen="maze", booklet=True, pages=3, ramp=False, complexity=5, cover=True, key=True, name_line=True)
    j = jobs.job(State(s), names=["Ava", "Ben"], levels=["4-6", "10+"], vary=True)
    designs = [(st, sp) for st, sp in _specs(j) if sp.kind == "design"]
    assert [sp.c for _st, sp in designs] == [2, 2, 2, 8, 8, 8]
    assert [sp.filled_name for _st, sp in designs] == ["Ava"] * 3 + ["Ben"] * 3
    keys = [(st, sp) for st, sp in _specs(j) if sp.kind == "answers"]
    assert [d.c for _st, k in keys for d in k.items] == [2, 2, 2, 8, 8, 8]   # each booklet's answers are its own


def test_a_booklet_built_page_by_page_has_each_page_at_the_childs_level():
    pages = [{"gen": "maze", "seed": 1, "complexity": 6}, {"gen": "sudoku", "seed": 2, "complexity": 6},
             {"gen": "ruled", "seed": 3, "complexity": 6}]
    s = Settings(gen="maze", booklet=True, page_list=pages, cover=False, key=True, name_line=True)
    j = jobs.job(State(s), names=["Ava", "Ben"], levels=["4-6", ""], answer_book=True)
    drawn = _specs(j)
    designs = [sp for _st, sp in drawn if sp.kind == "design"]
    assert [(d.gen, d.c) for d in designs] == [("maze", 2), ("sudoku", 1), ("ruled", 2), ("maze", 6), ("sudoku", 6),
                                               ("ruled", 6)]
    # the teacher's book, after them all: each child's answers at that child's level
    book = [d for _st, sp in drawn if sp.kind == "answers" for d in sp.items]
    assert [(d.gen, d.c) for d in book] == [("maze", 2), ("sudoku", 1), ("maze", 6), ("sudoku", 6)]


def test_a_worksheet_pack_for_each_child_at_their_level():
    from inkengine import pack
    s = replace(Settings(), **pack.week(Settings(), [1, 2, 3, 4, 5], theme="animals"))
    j = jobs.job(State(s), names=["Ava", "Ben"], levels=["4-6", "10+"])
    designs = [sp for _st, sp in _specs(j) if sp.kind == "design"]
    n = len(designs) // 2
    assert [d.c for d in designs[:n]] == [ages.COMPLEXITY[d.gen]["4-6"] for d in designs[:n]]
    assert [d.c for d in designs[n:]] == [ages.COMPLEXITY[d.gen]["10+"] for d in designs[n:]]


def test_the_preview_shows_each_copy_at_its_level():
    QApplication.instance() or QApplication([])
    s = Settings(gen="maze", complexity=5, name_line=True, dpi=36)
    cs = ClassSet(count=2, vary=False, names=["Ava", "Ben"], levels=["4-6", "10+"])
    a, b = (render.shown_copy(State(s, copy=i, class_set=cs)) for i in range(2))
    assert (a[0].complexity, a[3]) == (2, "Copy 1 of 2 · Ava · Ages 4–6")
    assert (b[0].complexity, b[3]) == (8, "Copy 2 of 2 · Ben · Ages 10+")
    shown = [render.render_view(State(s, copy=i, class_set=cs)) for i in range(2)]
    assert shown[0].image != shown[1].image and shown[1].view.copy_label.endswith("Ages 10+")
    # a booklet: the copy's own pages at its level
    v = render.view(State(replace(s, booklet=True, pages=2, ramp=False), copy=1, class_set=cs))
    assert [p.c for p in v.pages if p.kind == "design"] == [8, 8]


# --- saved class lists and projects ------------------------------------------------------------------------------
def test_saved_class_lists_keep_the_levels_and_old_lists_load():
    lists = {"Class 3": "Ava (4-6), Ben, Cara (10+)", "Plain": "Ana, Bo"}
    data = classset.class_lists_json(lists)
    assert data == {"version": 2, "lists": {"Class 3": "Ava, Ben, Cara", "Plain": "Ana, Bo"},
                    "levels": {"Class 3": ["4-6", "", "10+"]}}   # names as an older Inkline reads them
    assert classset.read_class_lists(json.loads(json.dumps(data))) == lists
    assert classset.read_class_lists({"lists": {"Old": "Ana, Ben"}}) == {"Old": "Ana, Ben"}   # version 1
    # levels for other names than these (an older Inkline changed the list) aren't theirs; odd values are left out
    assert classset.read_class_lists({"version": 2, "lists": {"A": "Ana, Ben, Cara", 3: "x", "B": 5},
                                      "levels": {"A": ["4-6", "7-9"]}}) == {"A": "Ana, Ben, Cara"}
    assert classset.read_class_lists({"lists": {"A": "Ana, Ben"}, "levels": {"A": ["4-6", "evil"]}}) == \
        {"A": "Ana (4-6), Ben"}
    assert classset.read_class_lists({"lists": []}) == {} and classset.read_class_lists([]) == {}


def test_a_project_keeps_the_levels(tmp_path):
    QApplication.instance() or QApplication([])
    path = str(tmp_path / "class.inkline")
    cs = {"copies": 1, "names": "Ava (4-6), Ben", "vary": True, "answers": True, "answer_book": False}
    project.save(path, State(Settings(gen="maze", name_line=True)), "7.0.0", project.class_set_json(cs))
    data = json.load(open(path, encoding="utf-8"))
    assert data["format"] == 2 and data["classSet"]["names"] == "Ava (4-6), Ben"
    assert project.load(path).class_set == cs
    # without a level it's still format 1, which an older Inkline opens
    project.save(path, State(Settings()), "7.0.0", project.class_set_json({**cs, "names": "Ava, Ben"}))
    assert json.load(open(path, encoding="utf-8"))["format"] == 1
    # an older project opens as it did
    old = {"app": "Inkline", "format": 1, "version": "6.6.0", "settings": {"gen": "maze"},
           "classSet": {"copies": 1, "names": "Ana, Ben", "vary": False}}
    assert project.from_json(old).class_set["names"] == "Ana, Ben"


def test_a_template_never_holds_names_or_levels():
    from inkapp import template
    data = json.dumps(template.to_json(Settings(gen="maze", name_line=True), "T"))
    assert "Ava" not in data and "4-6" not in data and "classSet" not in data


# --- the window --------------------------------------------------------------------------------------------------
@pytest.fixture
def win(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path))
    from inkapp.window import Window
    w = Window("7.0.0", remember=False)
    w.show()
    yield w
    w.close()
    w.deleteLater()


def _set(w, **kw):
    w.state.update(**kw)
    w.sidebar.load()


def test_names_and_levels_edits_the_names_as_a_table(win, monkeypatch):
    sb = win.sidebar
    _set(win, gen="maze", name_line=True)
    sb.copies_names.setText("Ava (4-6), Ben, Cara (10+)")
    assert sb.shown(sb.class_levels_btn) and sb.class_levels_btn.text() == "Names and levels…"
    seen = {}

    def run(d):
        seen["rows"] = d.class_rows()
        field, level, _remove = d.rows[1]
        level.set_value("7-9")
        d.remove_row(d.rows[2][0])
        new = d.add_row(focus=True)
        new.setText("Dan, the; second")   # separators can't split a name
        d.rows[-1][1].set_value("10+")
        return QDialog.DialogCode.Accepted
    monkeypatch.setattr(QDialog, "exec", run)
    sb.class_levels_btn.click()
    assert seen["rows"] == [("Ava", "4-6"), ("Ben", ""), ("Cara", "10+")]
    assert sb.copies_names.text() == "Ava (4-6), Ben (7-9), Dan the second (10+)"
    assert sb.copies_levels_list() == ["4-6", "7-9", "10+"]
    assert "get their copy at that level" in sb.copies_hint.text()
    # Cancel leaves the names as they were
    monkeypatch.setattr(QDialog, "exec", lambda d: (d.rows[0][0].setText("Zed"), QDialog.DialogCode.Rejected)[1])
    sb.class_levels_btn.click()
    assert sb.copies_names.text().startswith("Ava (4-6)")


def test_the_table_dialog_starts_with_one_empty_row_and_enter_adds_the_next():
    from inkapp.class_dialog import ClassLevelsDialog
    d = ClassLevelsDialog(None, "")
    assert len(d.rows) == 1 and d.text() == ""
    d.rows[0][0].setText("Ava")
    d.rows[0][0].returnPressed.emit()
    assert len(d.rows) == 2 and d.rows[1][0].accessibleName() == "Name 2"
    assert d.rows[1][1].accessibleName() == "Level for name 2" and d.rows[1][1].currentText() == "Page's level"
    d.remove_row(d.rows[0][0])
    d.remove_row(d.rows[0][0])
    assert len(d.rows) == 1   # never no row at all
    d.close()


ALL_LANGUAGES = ["en", "es", "fr", "pt", "de", "it", "nl", "pl", "sv", "ja", "uk", "ru", "zh", "ko", "ar", "he"]


@pytest.mark.parametrize("lang", ALL_LANGUAGES)
def test_the_level_list_shows_every_entry_whole_at_the_opening_size(lang, ui_font):
    """Names and levels, as it opens with a few names: each row's Level list shows its longest entry whole ("Page's
    level" is long in Italian, Dutch and Russian), in every language and in Inkline's font and CI's DejaVu Sans."""
    from PySide6.QtWidgets import QStyle, QStyleOptionComboBox
    from helpers import settle_layouts
    from inkapp.class_dialog import ClassLevelsDialog
    from inkengine import i18n
    try:
        i18n.set_language(lang)
        d = ClassLevelsDialog(None, "Ava (4-6), Ben, Cara (10+)")
        d.show()
        settle_layouts()
        for _field, c, remove in d.rows:
            opt = QStyleOptionComboBox()
            c.initStyleOption(opt)
            room = c.style().subControlRect(QStyle.ComplexControl.CC_ComboBox, opt,
                                            QStyle.SubControl.SC_ComboBoxEditField, c).width()
            fm = c.fontMetrics()
            cut = [c.itemText(i) for i in range(c.count()) if fm.horizontalAdvance(c.itemText(i)) > room - 2]
            assert not cut, (lang, ui_font, cut, room)
            assert remove.geometry().right() <= remove.parentWidget().width(), (lang, ui_font)   # not off the edge
        d.close()
    finally:
        i18n.set_language("en")


def test_print_makes_each_childs_copy_at_their_level(win):
    sb = win.sidebar
    _set(win, gen="sudoku", name_line=True, complexity=5)
    sb.copies_names.setText("Ava (4-6), Ben (10+)")
    j = win._job(State(win.state.settings))
    assert [sp.c for _s, sp in _specs(j) if sp.kind == "design"] == [1, 6]
    # the copy pager shows each at its level
    cs = sb.class_set_view()
    assert cs.levels == ["4-6", "10+"] and cs.label(1) == "Copy 2 of 2 · Ben · Ages 10+"


def test_a_saved_class_list_keeps_its_levels(win, monkeypatch):
    from PySide6.QtWidgets import QInputDialog
    from inkapp import config
    sb = win.sidebar
    _set(win, gen="maze", name_line=True)
    sb.copies_names.setText("Ava (4-6), Ben")
    monkeypatch.setattr(QInputDialog, "getText", lambda *a, **k: ("Class 3", True))
    sb.class_list_save_btn.click()
    assert config.read("class-lists.json")["levels"] == {"Class 3": ["4-6", ""]}
    sb.copies_names.setText("")
    sb.class_list.setCurrentIndex(sb.class_list.findData("Class 3"))
    sb.class_list.activated.emit(sb.class_list.currentIndex())
    assert sb.copies_names.text() == "Ava (4-6), Ben"
