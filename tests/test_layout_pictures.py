"""Pictures on a page arranged by hand: Inkline's own line pictures and the teacher's own images (inkengine/arrange.py),
drawn in their boxes, kept in projects (format 3), left out of templates when they're the teacher's own, and added,
changed and replaced from Arrange's options."""

import json
from dataclasses import replace

import numpy as np
import pytest
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication

from conftest import settle
from helpers import settle_layouts
from inkengine import arrange, output
from inkengine.page import Settings, geometry, layout_answer_page, single_page
from inkapp import project, template
from inkapp.state import State


@pytest.fixture(autouse=True)
def app():
    QApplication.instance() or QApplication([])


def picture_file(w=300, h=200):
    """A black ring on white: something with edges for every style."""
    img = QImage(w, h, QImage.Format.Format_ARGB32)
    img.fill(QColor("white"))
    p = QPainter(img)
    pen = p.pen()
    pen.setWidth(max(4, w // 25))
    p.setPen(pen)
    p.drawEllipse(w // 6, h // 6, w * 2 // 3, h * 2 // 3)
    p.end()
    return img


DATA = None


def data():
    global DATA
    DATA = DATA or arrange.image_data(picture_file())
    return DATA


def _ink(img, box):
    img = img.convertToFormat(QImage.Format.Format_Grayscale8)
    a = np.frombuffer(img.constBits(), np.uint8, img.sizeInBytes()).reshape(img.height(), img.bytesPerLine())[:, :img.width()]
    x, y, w, h = (int(round(v)) for v in box)
    part = a[max(0, y):y + h, max(0, x):x + w]
    return float((part < 128).mean()) if part.size else 0.0


def layout(style="line"):
    return [{"kind": "picture", "box": [0, 0, 0.4, 0.3], "picture": "house"},
            {"kind": "image", "box": [0.5, 0, 0.5, 0.3], "image": data(), "style": style, "name": "ring.png"},
            {"kind": "text", "box": [0, 0.5, 1, 0.1], "text": "Colour the house", "size": 18, "align": "start", "bold": False}]


def free(items, **more):
    return replace(Settings(gen="mandala", seed=5, dpi=60), sheet="free", layout=arrange.clean_layout(items), **more)


# --- the model -------------------------------------------------------------------------------------------------
def test_an_image_is_kept_grey_small_and_whole():
    big = picture_file(3000, 1500)
    d = arrange.image_data(big)
    assert d and len(d) <= arrange.MAX_IMAGE
    ph = arrange.image_photo(d)
    assert (ph.image.width(), ph.image.height()) == (arrange.IMAGE_SIDE, arrange.IMAGE_SIDE // 2)
    assert arrange.image_photo(d) is ph   # one photo per picture: the conversion cache keeps it
    assert arrange.image_data(QImage()) is None


def test_pictures_are_cleaned_like_any_other_item():
    items = arrange.clean_layout([
        {"kind": "picture", "box": [0, 0, 0.3, 0.3], "picture": "dragon"},
        {"kind": "image", "box": [0, 0, 0.3, 0.3], "image": data(), "style": "nono", "name": 7},
        {"kind": "image", "box": [0, 0, 0.3, 0.3], "image": "not base64!"},
        {"kind": "image", "box": [0, 0, 0.3, 0.3]}])
    assert items == [{"kind": "picture", "box": [0.0, 0.0, 0.3, 0.3], "picture": arrange.PICTURE},
                     {"kind": "image", "box": [0.0, 0.0, 0.3, 0.3], "image": data(), "style": arrange.IMAGE_STYLE,
                      "name": "", "brightness": 0, "contrast": 110}]
    toned = arrange.clean_item({"kind": "image", "box": [0, 0, 0.3, 0.3], "image": data(), "brightness": "500",
                                "contrast": 5.4})
    assert (toned["brightness"], toned["contrast"]) == (100, 20)
    assert arrange.clean_item({**toned, "brightness": "dark"})["brightness"] == 0
    many = arrange.clean_layout([{"kind": "image", "box": [0, 0, 0.2, 0.2], "image": data()}] * 6)
    assert len(many) == arrange.MAX_IMAGES
    assert arrange.has_pictures(items) and not arrange.has_pictures([{"kind": "line"}])


def test_a_new_image_box_takes_the_pictures_shape():
    wide = arrange.new_item("image", [], image=data(), name="a.png", aspect=2.0)
    x, y, w, h = wide["box"]
    assert w / h == pytest.approx(2.0, rel=0.01) and wide["style"] == arrange.IMAGE_STYLE and wide["name"] == "a.png"
    tall = arrange.new_item("image", [], image=data(), aspect=0.5)["box"]
    assert tall[2] / tall[3] == pytest.approx(0.5, rel=0.01) and tall[3] <= 0.5
    assert arrange.new_item("picture", [])["picture"] == arrange.PICTURE


@pytest.mark.parametrize("style", arrange.IMAGE_STYLES)
def test_pictures_draw_inside_their_boxes_in_every_style(style):
    s = free(layout(style))
    img = output.render_image(s)
    area = arrange.layout_area(geometry(s), single_page(s))
    for it in s.layout:
        assert _ink(img, arrange.item_rect(area, it["box"])) > 0.002, it["kind"]
    assert _ink(img, arrange.item_rect(area, [0, 0.65, 1, 0.34])) == 0   # nothing anywhere else
    assert output.render_image(s) == img


def test_an_image_follows_its_own_style_not_the_photo_pages():
    s = free(layout("threshold"))
    assert output.render_image(s) == output.render_image(replace(s, contrast=250, threshold=20, invert=True, style="cbn"))
    assert output.render_image(s) != output.render_image(free(layout("halftone")))


def test_an_image_has_its_own_brightness_and_contrast():
    plain = output.render_image(free(layout("fs")))
    darker = [dict(it, brightness=-60) if it["kind"] == "image" else it for it in layout("fs")]
    s = free(darker)
    area = arrange.layout_area(geometry(s), single_page(s))
    box = arrange.item_rect(area, [0.5, 0, 0.5, 0.3])
    assert _ink(output.render_image(s), box) > _ink(plain, box) + 0.05
    flat = [dict(it, contrast=20) if it["kind"] == "image" else it for it in layout("fs")]
    assert output.render_image(free(flat)) != plain


def test_an_unreadable_image_is_a_crossed_box_and_answers_keep_the_pictures():
    broken = [{"kind": "image", "box": [0, 0, 0.5, 0.5], "image": "AAAA", "style": "fs"}]
    s = free(broken)
    area = arrange.layout_area(geometry(s), single_page(s))
    assert _ink(output.render_image(s), arrange.item_rect(area, [0, 0, 0.5, 0.5])) > 0.001
    s = free([*layout(), {"kind": "design", "box": [0, 0.7, 0.4, 0.29], "n": 0, "gen": "maze"}])
    key = layout_answer_page(single_page(s))
    img = output.render_image(s, key)
    assert _ink(img, arrange.item_rect(area, [0, 0, 0.4, 0.3])) > 0.002   # the house is on the answer page too


def test_svg_and_pdf_draw_pictures(tmp_path):
    s = free(layout("engrave"))
    assert "<path" in output.svg_text(s)
    output.write_pdf(str(tmp_path / "p.pdf"), s)
    assert (tmp_path / "p.pdf").stat().st_size > 2000


# --- files -----------------------------------------------------------------------------------------------------
def test_a_project_with_pictures_is_format_3_and_keeps_them(tmp_path):
    st = State(settings=free(layout()))
    path = str(tmp_path / "p.inkline")
    project.save(path, st, "8.0.0")
    raw = json.load(open(path, encoding="utf-8"))
    assert raw["format"] == 3
    assert project.load(path).settings.layout == st.settings.layout
    plain = State(settings=free([{"kind": "line", "box": [0, 0, 1, 0.05]}]))
    assert project.file_format(plain.settings) == 2 and project.file_format(Settings()) == 1
    booklet = replace(Settings(), booklet=True, page_list=[{"gen": "maze", "layout": layout()}])
    assert project.file_format(booklet) == 3


def test_an_older_inkline_refuses_rather_than_dropping_the_pictures(tmp_path):
    st = State(settings=free(layout()))
    data_ = project.to_json(st, "8.0.0")
    data_["format"] = project.FORMAT + 1
    with pytest.raises(project.ProjectError):
        project.from_json(data_)


def test_templates_keep_inklines_pictures_and_leave_out_your_own(tmp_path):
    t = template.to_json(free(layout()), "Mine")
    kinds = [it["kind"] for it in t["settings"]["layout"]]
    assert kinds == ["picture", "text"] and t["format"] == 3
    assert "ring.png" not in json.dumps(t) and data()[:40] not in json.dumps(t)
    back = template.from_json(t)
    assert [it["kind"] for it in back.settings["layout"]] == ["picture", "text"]
    only_own = template.to_json(free([layout()[1], layout()[2]]), "Mine")
    assert only_own["format"] == 2   # nothing in it a 7.x Inkline can't read
    with pytest.raises(template.TemplateError):   # a template never holds one
        template.from_json({**t, "settings": {**t["settings"], "layout": [layout()[1]]}})
    with pytest.raises(template.TemplateError):
        template.from_json({**t, "settings": {**t["settings"], "layout": [{**layout()[0], "picture": "dragon"}]}})


# --- the window ------------------------------------------------------------------------------------------------
@pytest.fixture
def win(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path))
    from inkapp.window import Window
    w = Window("8.0.0", remember=False)
    w.resize(1280, 860)
    w.show()
    settle(w)
    st = w.state
    st.update(gen="maze", sheet="free")
    st.set_layout(arrange.with_page_keys(arrange.clean_layout(
        [{"kind": "design", "box": [0, 0, 0.5, 0.4], "n": 0, "gen": "maze"}]), st.settings))
    st.design_sel = 0
    w._arranged()
    settle(w)
    w.history.clear()
    from inkapp.window import _Snapshot
    w._last = _Snapshot(st)
    yield w
    w.close()
    w.deleteLater()
    settle_layouts()


def test_add_a_picture_choose_which_and_undo(win):
    sb = win.sidebar
    sb.arrange_add_actions["picture"].trigger()
    settle(win)
    items = win.state.layout
    assert items[-1]["kind"] == "picture" and win.state.layout_sel == len(items) - 1
    assert win.history.undoText() == "Add picture"
    assert sb.shown(sb.picture_box_opts) and not sb.shown(sb.image_box_opts) and not sb.shown(sb.text_box_opts)
    assert sb.picture_box_picture.currentText() == "Star"
    sb.picture_box_picture.set_value("fish")
    settle(win)
    assert win.state.layout[-1]["picture"] == "fish" and win.history.undoText() == "Picture"
    assert win.preview.page.arranger.items[-1]["picture"] == "fish"
    win.history.undo()
    settle(win)
    assert win.state.layout[-1]["picture"] == arrange.PICTURE


def test_add_your_own_picture_change_its_style_and_put_another_in_its_place(win, tmp_path, monkeypatch):
    from inkapp import files
    path = str(tmp_path / "ring.png")
    picture_file(400, 200).save(path)
    monkeypatch.setattr(files, "ask_open", lambda *a: path)
    sb = win.sidebar
    sb.arrange_add_actions["image"].trigger()
    settle(win)
    it = win.state.layout[-1]
    assert it["kind"] == "image" and it["name"] == "ring.png" and it["style"] == arrange.IMAGE_STYLE
    assert sb.shown(sb.image_box_opts) and win.history.undoText() == "Add your own picture"
    from inkapp.arrange import item_name
    assert item_name(it) == "Your own picture" and item_name({"kind": "picture", "picture": "fish"}) == "Fish"
    sb.image_box_style.set_value("halftone")
    settle(win)
    assert win.state.layout[-1]["style"] == "halftone" and win.history.undoText() == "Style"
    assert (sb.image_box_brightness.value(), sb.image_box_contrast.value()) == (0, 110)
    steps = win.history.count()
    for v in (10, 20, 30):   # a drag: one undo step
        sb.image_box_brightness.setValue(v)
    settle(win)
    sb.image_box_contrast.setValue(150)
    settle(win)
    it = win.state.layout[-1]
    assert (it["brightness"], it["contrast"]) == (30, 150) and win.history.undoText() == "Contrast"
    assert win.history.count() <= steps + 2
    assert sb.image_box_brightness_row.value.text() == "+30" and sb.image_box_contrast_row.value.text() == "150%"
    win.history.undo()
    settle(win)
    assert win.state.layout[-1]["contrast"] == 110 and sb.image_box_contrast.value() == 110
    box = win.state.layout[-1]["box"]
    other = str(tmp_path / "other.png")
    picture_file(100, 300).save(other)
    monkeypatch.setattr(files, "ask_open", lambda *a: other)
    sb.image_box_again.click()
    settle(win)
    it = win.state.layout[-1]
    assert it["name"] == "other.png" and it["box"] == box and it["style"] == "halftone" and it["image"] != DATA
    assert it["brightness"] == 30   # the box keeps its tone
    assert win.history.undoText() == "Choose another picture"


def test_a_file_that_isnt_a_picture_says_so(win, tmp_path, monkeypatch):
    from inkapp import files
    bad = tmp_path / "notes.png"
    bad.write_text("hello")
    monkeypatch.setattr(files, "ask_open", lambda *a: str(bad))
    before = win.state.layout
    win.sidebar.arrange_add_actions["image"].trigger()
    settle(win)
    assert win.state.layout == before and "Couldn't read notes.png as an image" in win.sidebar.status.text()


def test_a_page_holds_four_of_your_own_pictures(win):
    for _ in range(arrange.MAX_IMAGES):
        win.add_box("image", image=data(), name="ring.png", aspect=1.5)
    settle(win)
    sb = win.sidebar
    assert len(arrange.images(win.state.layout)) == arrange.MAX_IMAGES
    assert not sb.arrange_add_actions["image"].isEnabled() and sb.arrange_add_actions["picture"].isEnabled()
    win.add_box("image", image=data())
    win._duplicate_box(len(win.state.layout) - 1)
    assert len(arrange.images(win.state.layout)) == arrange.MAX_IMAGES
    assert "up to 4 of your own pictures" in sb.status.text()
