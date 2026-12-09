"""Templates (.inklinetemplate): a design to share with another teacher, without photos or names, read as untrusted."""

import json
import os
import time

import pytest
from PySide6.QtCore import QMimeData, QPointF, QUrl, Qt
from PySide6.QtGui import QColor, QDropEvent, QFileOpenEvent, QImage
from PySide6.QtWidgets import QApplication

from inkapp import project, template
from inkapp.state import BUILTIN_PRESETS, State
from inkengine import pack
from inkengine.page import Settings
from inkengine.photo import Photo
from conftest import settle


def _wait(ms):
    app = QApplication.instance()
    end = time.time() + ms / 1000
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


def _json(v):
    return json.loads(json.dumps(v))


def _file(tmp_path, data, name="t.inklinetemplate"):
    p = tmp_path / name
    p.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return str(p)


def _good(**settings):
    return {"app": "Inkline", "kind": "template", "format": 1, "version": "6.4.0", "name": "Mazes", "description": "",
            "settings": {"gen": "maze", "complexity": 4, **settings}}


# --- what kinds of work a template holds, and that it comes back the same ------------------------------------
def _single():
    return Settings(gen="mandala", complexity=7, weight=6, frame=True, title="Spring", cbn=True, cbn_colours=8, seed=1234)


def _booklet():
    pages = [{"gen": "maze", "seed": 11, "complexity": 3, "maze_shape": "heart"},
             {"gen": "words", "seed": 12, "ws_theme": "custom", "ws_words": "cat, dog, owl"},
             {"gen": "sudoku", "seed": 13, "answer": False}]
    return Settings(gen="maze", booklet=True, page_list=pages, cover=True, key=True, title="Puzzle week",
                    page_seeds={"cover": 99})


def _pack():
    s = Settings(pack_theme="spelling", pack_words="ship, shop, shell, fish, wish", age="7-9")
    return Settings(**{**s.to_dict(), **pack.week(s, [1, 2, 3, 4, 5])})


@pytest.mark.parametrize("make", [_single, _booklet, _pack], ids=["single design", "booklet", "worksheet pack"])
def test_export_then_import_gives_the_same_design(make, tmp_path):
    s = make()
    path = str(tmp_path / "x.inklinetemplate")
    template.save(path, s, "Mine", "For Year 2", "6.4.0")
    t = template.load(path)
    assert (t.name, t.description) == ("Mine", "For Year 2")
    assert t.settings == _json(template.settings_of(s))
    # imported on someone else's work: the design is the template's; their paper is theirs
    theirs = Settings(paper="a4", orient="landscape", margin=0.25, dpi=150, gen="dots", booklet=not s.booklet)
    got = template.apply(theirs, t)
    assert _json(template.settings_of(got)) == _json(template.settings_of(s))
    assert (got.paper, got.orient, got.margin, got.dpi) == ("a4", "landscape", 0.25, 150)


def test_every_built_in_preset_round_trips():
    for name, p in BUILTIN_PRESETS.items():
        st = State()
        if p.get("pack"):
            st.update(**pack.week(st.settings, [1, 2, 3, 4, 5]))
        else:
            st.apply_preset(p)
        t = template.loads(json.dumps(template.to_json(st.settings, name)))
        assert t.settings == _json(template.settings_of(st.settings)), name


def test_the_file_says_what_it_is(tmp_path):
    data = template.to_json(_booklet(), "Puzzle week", "Five puzzles", "6.4.0")
    assert {k: data[k] for k in ("app", "kind", "format", "version", "name", "description", "what")} == {
        "app": "Inkline", "kind": "template", "format": 1, "version": "6.4.0", "name": "Puzzle week",
        "description": "Five puzzles", "what": "booklet"}
    assert template.to_json(_single(), "x")["what"] == "design"


# --- nothing personal goes in -----------------------------------------------------------------------------------
def test_names_photos_paths_and_paper_are_left_out(tmp_path):
    pages = [{"gen": "name", "seed": 1, "name_text": "Maya Jones"}, {"gen": "maze", "seed": 2, "maze_shape": "word",
                                                                      "maze_word": "Maya"}]
    s = Settings(gen="name", name_text="Maya Jones", maze_word="Maya", booklet=True, page_list=pages, paper="a4",
                 testpage=True)
    st = State(s, photos=[Photo(QImage(4, 4, QImage.Format.Format_ARGB32), name="/home/teacher/Pictures/maya.jpg")])
    path = str(tmp_path / "t.inklinetemplate")
    template.save(path, st.settings, "Names", "")
    text = open(path, encoding="utf-8").read()
    for personal in ("Maya", "maya.jpg", "/home/", "Pictures", "a4", "testpage", "photos", "classSet", "png"):
        assert personal not in text, personal
    data = json.loads(text)
    assert set(data) == {"app", "kind", "format", "version", "name", "description", "what", "settings"}
    assert not set(data["settings"]) & template.LEFT_OUT
    assert all(not set(p) & set(template.PERSONAL_KEYS) for p in data["settings"]["page_list"])


def test_a_class_set_never_goes_in(win, tmp_path, monkeypatch):
    win.sidebar.copies_names.setText("Ada Lovelace, Alan Turing")
    path = str(tmp_path / "t.inklinetemplate")
    _export(win, monkeypatch, path, ("Class", ""))
    assert "Ada" not in open(path, encoding="utf-8").read()


def test_a_name_or_description_is_one_plain_line():
    data = template.to_json(Settings(), "Mazes‮\n\x00evil", "line one\nline two⁦" + "x" * 500)
    assert data["name"] == "Mazes evil"
    assert data["description"].startswith("line one line two") and len(data["description"]) == template.MAX_DESCRIPTION


# --- untrusted files: refused with a reason ------------------------------------------------------------------------
@pytest.mark.parametrize("settings, why", [
    ({"complexity": "lots"}, "can't use (complexity)"),                 # wrong type
    ({"complexity": 5.5}, "can't use (complexity)"),
    ({"frame": "yes"}, "can't use (frame)"),
    ({"complexity": 10 ** 30}, "can't use (complexity)"),               # huge numbers
    ({"seed": -1}, "can't use (seed)"),
    ({"overlap": 1e308 * 10}, "damaged"),                               # inf isn't JSON
    ({"weight": 0}, "can't use (weight)"),                              # out of range
    ({"gen": "virus"}, "doesn't have (virus)"),                         # unknown pattern
    ({"page_list": [{"gen": "nope"}]}, "doesn't have (nope)"),
    ({"maths_kind": "calculus"}, "can't use (maths_kind)"),             # not one of its choices
    ({"title": "x" * 81}, "can't use (title)"),                         # too long
    ({"page_list": [{"gen": "maze"}] * 41}, "can't use (page_list)"),   # too many pages
    ({"page_list": ["maze"]}, "can't use (page_list)"),
    ({"page_list": {"gen": "maze"}}, "can't use (page_list)"),
    ({"page_seeds": {"../etc": 1}}, "can't use (page_seeds)"),
    ({"page_seeds": {"cover": "1"}}, "can't use (page_seeds)"),
    ({"page_list": [{"gen": "maze", "answer": "no"}]}, "can't use (page_list)"),
])
def test_hostile_settings_are_refused(tmp_path, settings, why):
    with pytest.raises(template.TemplateError) as e:
        template.load(_file(tmp_path, _good(**settings)))
    assert why in e.value.text()


@pytest.mark.parametrize("content, why", [
    ("not json at all", "or it's damaged"),
    ('{"app": "Inkline", "kind": "template", "format": 1, "settings": {"overlap": NaN}}', "or it's damaged"),
    ("[" * 100000 + "]" * 100000, "or it's damaged"),                       # deeply nested
    (json.dumps({"app": "Inkline", "kind": "template", "format": 1, "settings": {"gen": [[[[[]]]]]}}), "can't use (gen)"),
    (json.dumps([1, 2]), "isn't an Inkline template"),
    (json.dumps({"app": "Other", "kind": "template"}), "isn't an Inkline template"),
    (json.dumps({"app": "Inkline", "format": 1, "settings": {}, "photos": []}), "is a project, not a template"),
    (json.dumps({"app": "Inkline", "kind": "template", "format": "1", "settings": {}}), "or it's damaged"),
    (json.dumps({"app": "Inkline", "kind": "template", "format": 1, "settings": []}), "or it's damaged"),
    (json.dumps({"app": "Inkline", "kind": "template", "format": 1}), "or it's damaged"),
    (json.dumps({"app": "Inkline", "kind": "template", "format": 1, "name": 5, "settings": {}}), "or it's damaged"),
    ("\udcff", "or it's damaged"),
])
def test_files_that_arent_templates_say_why(tmp_path, content, why):
    p = tmp_path / "t.inklinetemplate"
    p.write_bytes(content.encode("utf-8", "surrogateescape"))
    with pytest.raises(template.TemplateError) as e:
        template.load(str(p))
    assert why in e.value.text()


def test_a_file_too_big_is_refused_before_it_is_read(tmp_path):
    big = _good(title="x")
    big["padding"] = " " * (template.MAX_BYTES + 1)
    with pytest.raises(template.TemplateError) as e:
        template.load(_file(tmp_path, big))
    assert "too big" in e.value.text()


def test_unknown_and_left_out_keys_are_skipped(tmp_path):
    t = template.load(_file(tmp_path, {**_good(futureSetting=[1, 2], paper="a4", name_text="Maya", testpage=True,
                                               page_list=[{"gen": "maze", "seed": 3, "future": {}, "name_text": "Maya"}]),
                                       "somethingNew": {"x": 1}}))
    assert "futureSetting" not in t.settings and not set(t.settings) & template.LEFT_OUT
    assert t.settings["page_list"] == [{"gen": "maze", "seed": 3}]


def test_a_template_from_a_newer_inkline_says_so(tmp_path):
    with pytest.raises(template.TemplateError) as e:
        template.load(_file(tmp_path, {**_good(), "format": template.FORMAT + 1, "version": "9.0.0"}))
    assert e.value.text() == "was made by a newer Inkline (9.0.0). Update Inkline to import it"
    with pytest.raises(template.TemplateError) as e:
        template.load(_file(tmp_path, {**_good(), "format": template.FORMAT + 1, "version": {"x": 1}}))
    assert e.value.text() == "was made by a newer Inkline. Update Inkline to import it"
    assert template.load(_file(tmp_path, {**_good(), "version": "9.0.0"})).settings["gen"] == "maze"   # same format


def test_an_unnamed_template_is_named_after_its_file(tmp_path):
    assert template.load(_file(tmp_path, {**_good(), "name": ""}, "Week 3.inklinetemplate")).name == "Week 3"


# --- in the window -----------------------------------------------------------------------------------------------
@pytest.fixture
def win(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path / "config"))
    from inkapp.window import Window
    w = Window("6.4.0", remember=True)
    w.show()
    settle(w)
    w.msgs = []
    w.status.connect(w.msgs.append)
    yield w
    w.history.setClean()
    w.close()
    w.deleteLater()
    _wait(50)


class _Dialog:
    def __init__(self, values, ok=True):
        self._values, self._ok = values, ok

    def exec(self):
        return 1 if self._ok else 0

    def values(self):
        return self._values


def _export(w, monkeypatch, path, values, preset=None):
    monkeypatch.setattr(w, "_export_dialog", lambda name: _Dialog(values))
    monkeypatch.setattr(w, "_ask_path", lambda *a: path)
    return w.export_template(preset=preset)


def test_the_file_menu_has_both(win):
    file_menu = win.menuBar().actions()[0].menu()
    texts = [a.text() for a in file_menu.actions()]
    assert "&Import template…" in texts and "Export te&mplate…" in texts
    assert texts.index("&Import template…") > texts.index("Save project &as…")


def test_export_and_import_in_the_window_with_undo(win, tmp_path, monkeypatch):
    win.state.settings = _booklet()
    path = str(tmp_path / "week.inklinetemplate")
    assert _export(win, monkeypatch, path, ("Puzzle week", "Five puzzles"))
    assert "Exported the template week.inklinetemplate" in win.msgs[-1]
    win._apply_preset("b", "Start fresh (defaults)")
    before = win.state.settings
    asked = []
    monkeypatch.setattr(win, "_confirm_template", lambda t: (asked.append(t.name), (True, False))[1])
    assert win.import_template(path)
    assert asked == ["Puzzle week"]
    shown = State(_booklet())
    shown.mirror()   # the Design section shows the booklet's first page
    assert _json(template.settings_of(win.state.settings)) == _json(template.settings_of(shown.settings))
    assert win.history.undoText() == "Import template"
    assert "Undo takes it back" in win.msgs[-1]
    win.history.undo()
    assert win.state.settings.to_dict() == before.to_dict()
    win.history.redo()
    assert len(win.state.settings.page_list) == 3


def test_cancelling_the_question_changes_nothing(win, tmp_path, monkeypatch):
    path = _file(tmp_path, _good(complexity=9))
    before = win.state.settings
    monkeypatch.setattr(win, "_confirm_template", lambda t: (False, True))
    assert not win.import_template(path)
    assert win.state.settings is before and not win.saved_presets


def test_the_question_shows_the_files_words_as_plain_text(win, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QLabel, QMessageBox
    seen = {}

    def exec_(box):
        info = box.findChild(QLabel, "qt_msgbox_informativelabel")
        seen.update(text=box.text(), fmt=box.textFormat(), info=info.text(), info_fmt=info.textFormat(),
                    check=box.checkBox().text())
        return 0
    monkeypatch.setattr(QMessageBox, "exec", exec_)
    t = template.Template("<b>Bold</b>", "<img src='x'>", {"gen": "maze", "booklet": True, "page_list": [{}] * 5})
    assert win._confirm_template(t) == (False, False)
    assert seen["text"] == "Import “<b>Bold</b>”?" and seen["fmt"] == Qt.TextFormat.PlainText
    assert seen["info"].startswith("<img src='x'>\n\nA booklet of 5 pages.") and seen["info_fmt"] == Qt.TextFormat.PlainText
    assert seen["check"] == "Add to Presets"


def test_add_to_presets(win, tmp_path, monkeypatch):
    path = _file(tmp_path, {**_good(complexity=9, seed=5, page_seeds={"cover": 7}), "name": "Mazes"})
    monkeypatch.setattr(win, "_confirm_template", lambda t: (True, True))
    assert win.import_template(path)
    assert set(win.saved_presets) == {"Mazes"}
    kept = win.saved_presets["Mazes"]
    assert kept["complexity"] == 9 and "seed" not in kept and "page_seeds" not in kept   # as Save preset keeps one
    assert json.load(open(tmp_path / "config" / "presets.json", encoding="utf-8"))["Mazes"] == kept
    assert win.sidebar.preset.value() == "s:Mazes"
    assert "added it to Presets as “Mazes”" in win.msgs[-1]
    # imported again, or under a built-in name: a new preset, numbered, never over one that's there
    assert win.import_template(path)
    assert set(win.saved_presets) == {"Mazes", "Mazes 2"}
    builtin = next(iter(BUILTIN_PRESETS))
    assert win.import_template(_file(tmp_path, {**_good(), "name": builtin}, "b.inklinetemplate"))
    assert f"{builtin} 2" in win.saved_presets and win.saved_presets is not BUILTIN_PRESETS
    # and the preset applies as the template did
    win._apply_preset("b", "Start fresh (defaults)")
    win._apply_preset("s", "Mazes")
    assert (win.state.settings.gen, win.state.settings.complexity) == ("maze", 9)


def test_a_saved_preset_is_shared_from_the_presets_panel(win, tmp_path, monkeypatch):
    sb = win.sidebar
    assert not sb.preset_share_btn.isEnabled()
    win.state.settings = Settings(gen="spot", complexity=3, seed=8)
    sb.preset_name.setText("Spot it")
    win._save_preset("Spot it")
    assert sb.preset.value() == "s:Spot it" and sb.preset_share_btn.isEnabled()
    sb.preset.setCurrentIndex(sb.preset.findData(f"b:{next(iter(BUILTIN_PRESETS))}"))
    sb._preset_picked(0)
    assert not sb.preset_share_btn.isEnabled()   # built-in presets are everyone's already
    sb.preset.setCurrentIndex(sb.preset.findData("s:Spot it"))
    sb._preset_picked(0)
    path = str(tmp_path / "spot.inklinetemplate")
    names = []
    monkeypatch.setattr(win, "_export_dialog", lambda name: (names.append(name), _Dialog(("Spot it", "")))[1])
    monkeypatch.setattr(win, "_ask_path", lambda *a: path)
    win.state.settings = Settings(gen="maze")   # the preset is shared, not what's open
    sb.preset_share_btn.click()
    assert names == ["Spot it"]
    t = template.load(path)
    assert (t.name, t.settings["gen"], t.settings["complexity"]) == ("Spot it", "spot", 3)


def test_a_broken_template_leaves_the_work_alone(win, tmp_path):
    before = win.state.settings
    assert not win.import_template(_file(tmp_path, _good(gen="virus"), "bad.inklinetemplate"))
    assert win.state.settings is before
    assert win.msgs[-1] == ("Couldn't import bad.inklinetemplate: it uses a pattern this Inkline "
                                                "doesn't have (virus). Update Inkline to import it.")
    assert not win.import_template(str(tmp_path / "gone.inklinetemplate"))
    assert "Couldn't find gone.inklinetemplate" in win.msgs[-1]


def test_a_photo_style_template_brings_the_sample_photo(win, tmp_path, monkeypatch):
    win.state.photos = []
    monkeypatch.setattr(win, "_confirm_template", lambda t: (True, False))
    assert win.import_template(_file(tmp_path, _good(mode="convert", style="halftone")))
    assert win.state.settings.mode == "convert" and len(win.state.photos) == 1


def test_a_template_keeps_the_photos_and_class_set(win, tmp_path, monkeypatch):
    img = QImage(8, 8, QImage.Format.Format_ARGB32)
    img.fill(QColor("#468"))
    win.add_photos([Photo(img, name="kid.png")], False)
    win.sidebar.copies_names.setText("Ada, Alan")
    monkeypatch.setattr(win, "_confirm_template", lambda t: (True, False))
    assert win.import_template(_file(tmp_path, _good()))
    assert [p.name for p in win.state.photos] == ["kid.png"] and win.sidebar.copies_names.text() == "Ada, Alan"


def _drop(w, path):
    md = QMimeData()
    md.setUrls([QUrl.fromLocalFile(path)])
    w.dropEvent(QDropEvent(QPointF(5, 5), Qt.DropAction.CopyAction, md, Qt.MouseButton.LeftButton,
                           Qt.KeyboardModifier.NoModifier))


def test_dropped_or_opened_from_the_file_manager(win, tmp_path, monkeypatch):
    asked = []
    monkeypatch.setattr(win, "_confirm_template", lambda t: (asked.append(t.name), (True, False))[1])
    _drop(win, _file(tmp_path, {**_good(complexity=2), "name": "Dropped"}, "d.inklinetemplate"))
    assert asked == ["Dropped"] and win.state.settings.complexity == 2
    # named at start (a double-click in the file manager), or sent by macOS's Finder as an event
    assert win.open_file(_file(tmp_path, {**_good(complexity=3), "name": "Started"}, "s.INKLINETEMPLATE"))
    from inkapp.window import FileOpener
    opener = FileOpener(win)
    path = _file(tmp_path, {**_good(complexity=6), "name": "Finder"}, "f.inklinetemplate")
    assert opener.eventFilter(QApplication.instance(), QFileOpenEvent(path))
    assert asked == ["Dropped", "Started", "Finder"] and win.state.settings.complexity == 6
    # and a project still opens as a project
    proj = str(tmp_path / "p.inkline")
    project.save(proj, State(Settings(gen="dots")))
    win.history.setClean()
    assert win.open_file(proj) and win.project_path == os.path.abspath(proj)


def test_the_export_dialog(win):
    from inkapp.template_dialog import ExportDialog
    d = ExportDialog(win, "")
    assert not d.ok.isEnabled()
    d.name.setText("  Week 1 ")
    d.description.setText("Five days ")
    assert d.ok.isEnabled() and d.values() == ("Week 1", "Five days")
    assert d.name.maxLength() == template.MAX_NAME and d.description.maxLength() == template.MAX_DESCRIPTION
    d.close()


def test_the_file_name_offered_is_safe(win, tmp_path, monkeypatch):
    offered = []
    monkeypatch.setattr(win, "_export_dialog", lambda name: _Dialog(('a/b\\c:d*?"<>|', "")))
    monkeypatch.setattr(win, "_ask_path", lambda title, name, ext, filt: offered.append((name, ext)))
    win.export_template()
    assert offered == [("a-b-c-d------", "inklinetemplate")]
