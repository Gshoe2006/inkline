"""Arabic and Hebrew: the window mirrored, pages of text laid out from the right with each piece the right way round,
text direction and bidi, the bundled fonts (PDF embedding, SVG outlines), the alphabets and puzzle letters, the
calendar, money, digits and handwriting conventions, and every page drawn in both."""

import os
import re

import pytest
from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtGui import QImage, QKeyEvent, QPainter, QPdfWriter
from PySide6.QtWidgets import QApplication

from helpers import settle_layouts, wait_until
from inkengine import i18n, linebreak, pictures, qt
from inkengine.box import Box
from inkengine.canvas import QtCanvas, RecordingCanvas, SvgCanvas, text_path
from inkengine.page import Settings, draw_page, geometry, single_page
from inkengine.patterns import (GENERATORS, RTL_MIRRORED, crossword, cryptogram, logic, money, phonics, planner,
                                reading, trace, words)
from inkengine.rng import mulberry32

RTL = ["ar", "he"]
ARABIC = re.compile("[؀-ۿ]")
HEBREW = re.compile("[֐-׿]")


@pytest.fixture(params=RTL)
def rtl(request):
    i18n.set_language(request.param)
    yield request.param
    i18n.set_language("en")


@pytest.fixture
def hebrew_window(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path))
    from inkapp import theme
    i18n.set_language("he")
    app = QApplication.instance()
    theme.apply(app)
    from inkapp.window import Window
    w = Window("7.0.0", remember=False)
    w.resize(1280, 820)
    w.show()
    settle_layouts()
    try:
        yield w
    finally:
        w.close()
        w.deleteLater()
        i18n.set_language("en")
        theme.apply_direction(app)
        theme.apply(app)


def _texts(ctx):
    return [op[1] for op in ctx.ops if op[0] in ("text", "stroke_text")]


# --- the languages ------------------------------------------------------------------------------------------------

def test_arabic_and_hebrew_are_languages_written_right_to_left():
    assert i18n.LANGUAGES["ar"] == "العربية" and i18n.LANGUAGES["he"] == "עברית"
    assert i18n.system_language("ar_EG") == i18n.system_language("ar-SA") == "ar"
    assert i18n.system_language("he_IL") == "he"
    assert i18n.is_rtl("ar") and i18n.is_rtl("he") and not i18n.is_rtl("ja") and not i18n.is_rtl("en")
    assert len(i18n.ALPHABETS["ar"]) == 28 and len(i18n.ALPHABETS["he"]) == 22
    assert set(words.THEMES_BY_LANGUAGE["ar"]) == set(words.THEMES) == set(words.THEMES_BY_LANGUAGE["he"])


# --- the window ---------------------------------------------------------------------------------------------------

def test_the_window_is_mirrored(hebrew_window):
    w = hebrew_window
    from inkapp import theme
    from inkapp.layout import closed_arrow
    assert QApplication.instance().layoutDirection() == Qt.LayoutDirection.RightToLeft and theme.is_rtl()
    rail = w.sidebar.rail.mapTo(w, QPoint(0, 0)).x()
    preview = w.preview.mapTo(w, QPoint(0, 0)).x()
    options = w.sidebar.mapTo(w, QPoint(0, 0)).x()
    assert rail > options > preview   # the rail on the right, the options beside it, the preview on the left
    assert closed_arrow() == Qt.ArrowType.LeftArrow
    assert w.menuBar().actions()[0].text() == "&קובץ"
    # the stylesheet: the rail's accent bar on its outer (right) edge, no letter spacing (it breaks Arabic's joins)
    sheet = QApplication.instance().styleSheet()
    assert "railButton:checked" in sheet and "border-right: 4px" in sheet and "letter-spacing" not in sheet


def _dark_columns(img, rows):
    """The x of every column with a dark pixel in those rows (the arrow's and the title's ink)."""
    return [x for x in range(img.width()) if any(img.pixelColor(x, y).lightness() < 128 for y in rows)]


def test_a_folds_arrow_is_just_before_its_title_right_to_left(hebrew_window):
    """A fold's heading reads from the right: its arrow at the right, next to the title, not at the far left by the
    "?" (Qt draws a tool button's arrow at its left whatever the direction)."""
    head = hebrew_window.sidebar.folds["copies"].head
    hebrew_window.sidebar.show_page("print")
    settle_layouts()
    from PySide6.QtCore import QRect
    img = hebrew_window.grab(QRect(head.mapTo(hebrew_window, QPoint(0, 0)), head.size())).toImage()
    ink = _dark_columns(img, range(img.height()))
    assert ink and ink[-1] > img.width() * 0.9                 # the arrow at the right edge
    gaps = [b - a for a, b in zip(ink, ink[1:])]
    assert max(gaps) < 2 * head.fontMetrics().height(), gaps   # arrow and title together, no wide gap between them


def test_an_age_range_reads_left_to_right_as_the_names_field_writes_it(rtl):
    """The Age list, the copy pager and the answer pages write "4–6" as the Names field and its hint do ("(4-6)"),
    left to right: the range in a left-to-right isolate, or a right-to-left line turns it round into 6–4."""
    from inkapp.classset import LEVELS, level_name
    from inkengine import ages
    for key in LEVELS:
        for english in (ages.AGES[key], ages.AGES_IN_TEXT[key]):
            text = i18n.tr(english)
            number = english.split(" ")[-1]
            assert i18n.ltr(number) in text, (rtl, english, text)
        assert i18n.ltr(ages.AGES[key].split(" ")[-1]) in level_name(key)
    hint = i18n.tr("Names with a level, such as Ava (4-6), get their copy at that level.")
    assert "(4-6)" in hint   # a hyphen between digits stays left to right: the form a name is typed in


def test_the_stylesheet_is_mirrored_side_for_side():
    from inkapp.theme import mirror_css
    out = mirror_css("a { border-left: 4px; padding-right: 1px; text-align: left; letter-spacing: 1px; "
                     "padding: 3px 3px 3px 1px; padding: 2px 0; }")
    assert out == "a { border-right: 4px; padding-left: 1px; text-align: right; padding: 3px 1px 3px 3px; padding: 2px 0; }"


def test_the_pagers_arrows_point_the_way_they_go(hebrew_window):
    from inkapp.widgets import Pager, arrows
    assert arrows() == ("›", "‹")
    p = Pager()
    assert p.back.text() == "›" and p.forward.text() == "‹"


def test_left_turns_to_the_next_page_right_to_left(hebrew_window, monkeypatch):
    w = hebrew_window
    steps = []
    monkeypatch.setattr(w, "step_page", lambda d: steps.append(d) or True)
    monkeypatch.setattr(w, "isActiveWindow", lambda: True)
    for key in (Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_PageDown):
        w.eventFilter(w, QKeyEvent(QEvent.Type.KeyPress, key, Qt.KeyboardModifier.NoModifier))
    assert steps == [1, -1, 1]


def test_an_arranged_page_shows_its_boxes_mirrored_and_left_and_right_as_on_the_page(hebrew_window):
    """A page arranged by hand is drawn mirrored right to left: the preview's boxes are where they're drawn, a drag
    there is kept the layout's way round, and the text box's Alignment says Right for its start."""
    from conftest import settle
    from inkengine import arrange
    w = hebrew_window
    st = w.state
    st.update(gen="maze", sheet="free")
    st.set_layout(arrange.with_page_keys(arrange.clean_layout(
        [{"kind": "design", "box": [0, 0, 0.4, 0.4], "n": 0, "gen": "maze"},
         {"kind": "text", "box": [0, 0.5, 0.5, 0.1], "text": "שלום", "size": 16, "align": "start"}]), st.settings))
    st.design_sel = 0
    st.layout_sel = 1
    w._arranged()
    settle(w)
    ar = w.preview.page.arranger
    assert ar.items[0]["box"][0] == 0.6 and ar.items[1]["box"][0] == 0.5   # where they're drawn: at the right
    moved = [dict(it) for it in ar.items]
    moved[0] = {**moved[0], "box": [0.5, 0, 0.4, 0.4]}   # dragged to the left on screen
    w._layout_changed(moved, "move")
    settle(w)
    assert st.settings.layout[0]["box"][0] == 0.1 and ar.items[0]["box"][0] == 0.5
    w.sidebar._sync_arrange(st.settings)
    labels = [w.sidebar.text_box_align.itemText(i) for i in range(3)]
    assert labels == [i18n.tr("Right"), i18n.tr("Centre"), i18n.tr("Left")]


def test_a_box_is_resized_from_its_left_edge_and_named_at_its_right_right_to_left(hebrew_window):
    """Right to left a box ends on the left: Alt+← makes it wider there (its start, on the right, stays put), the box's
    menu writes Wider as Alt+←, and its name tag sits at its right corner."""
    from conftest import settle
    from inkengine import arrange
    w = hebrew_window
    st = w.state
    st.update(gen="maze", sheet="free")
    st.set_layout(arrange.with_page_keys(arrange.clean_layout(
        [{"kind": "design", "box": [0, 0, 0.4, 0.4], "n": 0, "gen": "maze"}]), st.settings))
    st.design_sel = 0
    w._arranged()
    settle(w)
    page = w.preview.page
    ar = page.arranger
    ar.select(0)
    shown = list(ar.items[0]["box"])
    QApplication.sendEvent(page, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Left, Qt.KeyboardModifier.AltModifier))
    settle(w)
    x, _y, wd, _h = ar.items[0]["box"]
    assert x < shown[0] and x + wd == pytest.approx(shown[0] + shown[2], abs=1e-3)   # the left edge went left
    stored = st.settings.layout[0]["box"]
    assert stored[0] == 0 and stored[2] > 0.4                                      # the start (right) edge kept
    w._box_menu(0, ar.rect_of(0).center())
    m = w._box_menu_shown
    size = next(a.menu() for a in m.actions() if a.menu() is not None)
    keys = [a.text().split("\t")[1] for a in size.actions()]   # each in a left-to-right isolate: never ←+Alt
    assert [k.strip("\u2066\u2069") for k in keys] == ["Alt+←", "Alt+→", "Alt+↓", "Alt+↑"]
    assert all(k.startswith("\u2066") and k.endswith("\u2069") for k in keys)
    m.close()
    r = ar.rect_of(0)
    tag = ar.tag_rect(r, 60, 18)
    assert tag.right() == pytest.approx(r.right() - ar.handle_size())
    assert tag.left() >= page.page_rect().left() - 1e-6


def test_the_gallerys_arrow_keys_start_at_the_top_right_and_go_where_they_point(hebrew_window):
    w = hebrew_window
    w.sidebar.show_page("make")
    settle_layouts()
    g = w.sidebar.gallery
    keys = g.keys if hasattr(g, "keys") else None
    from inkapp.layout import ArrowKeys
    keys = keys or next(o for o in g.children() if isinstance(o, ArrowKeys))
    first = keys.first()
    xs = [b.mapTo(w, b.rect().center()).x() for b in g.buttons if b.isVisible()]
    assert first.mapTo(w, first.rect().center()).x() == max(xs)   # reading order starts at the right
    left = keys.nearest(first, -1, 0)
    assert left is not None and left.mapTo(w, left.rect().center()).x() < first.mapTo(w, first.rect().center()).x()


def test_the_tour_card_goes_beside_the_rail_on_its_left(hebrew_window):
    w = hebrew_window
    t = w.show_tour()
    settle_layouts()
    try:
        rail = w.sidebar.rail.mapTo(w, QPoint(0, 0)).x()
        assert t.geometry().right() < rail
    finally:
        t.finish()


def test_the_guide_reads_right_to_left(hebrew_window):
    w = hebrew_window
    w.show_guide("printing")
    g = w._guide
    wait_until(lambda: g.isVisible())
    opt = g.view.document().defaultTextOption()
    assert opt.textDirection() == Qt.LayoutDirection.RightToLeft
    assert g.back_btn.text() == "›" and "הדפסה" in g.view.toPlainText()
    assert g.contents.mapTo(g, QPoint(0, 0)).x() > g.view.mapTo(g, QPoint(0, 0)).x()   # contents on the right
    g.close()


# --- pages ----------------------------------------------------------------------------------------------------------

def _ink_columns(img, y0, y1, x0=0, x1=None, light=128):
    """The x of each column with ink (pixels darker than light) between rows y0 and y1."""
    x1 = x1 or img.width()
    return [x for x in range(x0, x1) if any(img.pixelColor(x, y).lightness() < light for y in range(y0, y1))]


def test_the_title_is_on_the_right_and_the_name_line_on_the_left(rtl):
    from inkengine.output import render_image
    s = Settings(gen="ruled", dpi=60, name_line=True, title="כותרת" if rtl == "he" else "عنوان")
    g = geometry(s)
    img = render_image(s)
    band = int(g.box.y), int(g.box.y + g.dpi * 0.3)
    title = _ink_columns(img, *band, x0=int(g.box.x + g.box.w * 0.6))
    assert title and max(title) > g.box.x + g.box.w * 0.9           # the title ends at the right margin
    line = _ink_columns(img, *band, x1=int(g.box.x + g.box.w * 0.3), light=240)   # (a thin grey line)
    assert line and min(line) < g.box.x + 3                          # the name line starts at the left margin


def test_text_pages_are_drawn_mirrored_and_maths_is_not(rtl):
    for gen, mirrored in (("reading", True), ("crossword", True), ("calendar", True), ("maths", False), ("clock", False)):
        s = Settings(gen=gen, seed=3, dpi=50)
        ctx = RecordingCanvas()
        draw_page(ctx, geometry(s), single_page(s), s)
        flips = [op for op in ctx.ops if op[0] == "transform" and op[1] == -1]
        assert len(flips) == 1 + mirrored, gen   # the title band's, and the design's when it's mirrored
    assert {"reading", "crossword", "words", "trace", "calendar"} <= RTL_MIRRORED and "maths" not in RTL_MIRRORED


def test_a_mirrored_line_of_text_ends_at_the_columns_right_edge():
    img = QImage(400, 100, QImage.Format.Format_RGB32)
    img.fill(0xffffff)
    p = QPainter(img)
    ctx = QtCanvas(p, 400, 100)
    ctx.save()
    ctx.mirror(200)
    ctx.set_font(30)
    ctx.text_align = "left"
    ctx.fill_text("שלום", 20, 60)   # at the column's left edge: mirrored, it ends 20 px from the right
    ctx.restore()
    p.end()
    cols = _ink_columns(img, 30, 70)
    assert 370 <= max(cols) <= 381 and min(cols) > 250


def test_right_to_left_lines_and_isolated_numbers():
    assert linebreak.is_rtl("יש לי 3 תפוחים.") and linebreak.is_rtl("عندي 3 تفاحات.")
    assert not linebreak.is_rtl("3 + 4 = 7") and not linebreak.is_rtl("Hello")
    assert not linebreak.is_rtl("⁦3.60 ر.س⁩ + ⁦1.20 ر.س⁩ = ")   # an isolated amount doesn't count
    assert not linebreak.is_rtl("٣ + ٤ = ٧")   # Eastern Arabic digits keep a sum left to right
    i18n.set_language("he")
    try:
        assert i18n.ltr("(5, 10)") == "⁦(5, 10)⁩" and i18n.rtl_start() == "‏"
        from inkengine.patterns import coords
        assert coords._point((5, 10)) == "⁦(5, 10)⁩"
    finally:
        i18n.set_language("en")
    assert i18n.ltr("(5, 10)") == "(5, 10)" and i18n.rtl_start() == ""


def test_outlines_lay_right_to_left_text_out_as_drawn():
    font = qt.make_font(40)
    for text in ("יש לי 3 תפוחים אדומים.", "ذهب أحمد إلى المدرسة يوم 12."):
        path = text_path(text, font)
        assert not path.isEmpty()
        ctx = RecordingCanvas()
        ctx.set_font(40)
        assert abs(path.boundingRect().right() - ctx.measure_text(text)) < 8   # the whole line, from 0 to its width


def test_wrapped_passages_break_at_spaces_and_fit(rtl):
    ctx = RecordingCanvas()
    ctx.set_font(40)
    for p in reading.passages(rtl)[20:]:
        for para in p["text"].split("\n\n"):
            lines = linebreak.wrap(ctx.measure_text, para, 900)
            assert " ".join(lines) == " ".join(para.split())
            assert all(ctx.measure_text(ln) <= 900 for ln in lines)


# --- fonts ----------------------------------------------------------------------------------------------------------

def test_the_bundled_fonts_load_and_dont_change_latin_text():
    for f in qt.RTL_FILES + tuple(qt.RTL_HANDS.values()) + ("OFL-NotoNaskhArabic.txt", "OFL-NotoSansHebrew.txt",
                                                            "OFL-PlaypenSans.txt"):
        assert os.path.isfile(os.path.join(qt.FONTS_DIR, f)), f
    assert qt.FONT_FAMILIES[:4] == ["Cantarell", "Noto Sans", "Inter", "DejaVu Sans"]
    assert qt.rtl_hand_family("ar") == "Playpen Sans Arabic" and qt.rtl_hand_family("he") == "Playpen Sans Hebrew"
    from PySide6.QtGui import QRawFont, QFont
    qt.make_font(10)
    for family, sample in (("Noto Naskh Arabic", "ابت"), ("Noto Sans Hebrew", "אבג₪")):
        raw = QRawFont.fromFont(QFont(family))
        assert all(raw.supportsCharacter(ord(c)) for c in sample) and not raw.supportsCharacter(ord("A")), family
    i18n.set_language("ar")
    try:
        fams = qt.font_families()
        assert fams.index("Noto Naskh Arabic") < fams.index("DejaVu Sans")   # before DejaVu's own Arabic
    finally:
        i18n.set_language("en")
    assert qt.font_families().index("Noto Naskh Arabic") > qt.font_families().index("DejaVu Sans")


def test_a_pdf_embeds_the_arabic_and_hebrew_fonts(tmp_path):
    i18n.set_language("ar")
    path = str(tmp_path / "rtl.pdf")
    pdf = QPdfWriter(path)
    pdf.setResolution(300)
    p = QPainter(pdf)
    ctx = QtCanvas(p, 2550, 3300)
    ctx.set_font(60)
    ctx.fill_text("البحث عن الكلمات", 200, 300)
    ctx.fill_text("תפזורת", 200, 500)
    p.end()
    i18n.set_language("en")
    data = open(path, "rb").read()
    names = [n.decode() for n in re.findall(rb"/FontName\s*/(?:[A-Z]{6}\+)?([^\s/>\]]+)", data)]
    assert any("Naskh" in n for n in names) and any("Hebrew" in n for n in names), names
    assert b"/FontFile2" in data


def test_an_svg_writes_arabic_and_hebrew_as_outlines():
    svg = SvgCanvas(400, 200, 4, 2)
    svg.set_font(40)
    svg.fill_text("قطة", 10, 80)
    svg.fill_text("חתול", 10, 140)
    svg.fill_text("cat", 10, 190)
    out = str(svg)
    assert not ARABIC.search(out) and not HEBREW.search(out) and out.count("<path") >= 2 and ">cat</text>" in out


# --- puzzles and words ------------------------------------------------------------------------------------------------

def test_arabic_grid_letters_are_unjoined_letters_without_marks():
    i18n.set_language("ar")
    try:
        assert i18n.grid_letters("مَدْرَسَة") == "مدرسة" and i18n.grid_letters("أسد") == "أسد"
        assert words.clean_word("سُلحفاة") == "سلحفاة" and words.shown("سلحفاة") == "سُلحفاة"
        ws = words.make_word_search(mulberry32(4), 6, words.word_pool(mulberry32(4), 6, "animals"))
        letters = set("".join(ws["grid"]))
        assert letters <= set(i18n.alphabet()) | set("ءآأؤإئةى") and len(ws["placed"]) >= 8
        assert cryptogram.letters_of("أ") == "ا" and cryptogram.letters_of("ة") == "ه"
        assert len(cryptogram._alphabet()) == 28 <= cryptogram.SYMBOLS and cryptogram.note(Settings(crypto_code="symbols")) == ""
    finally:
        i18n.set_language("en")


def test_hebrew_grids_write_final_letters_in_their_usual_form():
    i18n.set_language("he")
    try:
        assert i18n.grid_letters("שָׁלוֹם") == "שלומ" and i18n.grid_letters("ארץ") == "ארצ"
        assert words.clean_word("שלום") == "שלומ" and words.shown("שלומ") == "שלום"
        assert cryptogram.letters_of("ך") == "כ" and len(cryptogram._alphabet()) == 22
        for theme, text in crossword.THEMES_BY_LANGUAGE["he"].items():
            assert all(not set(w) & set("ךםןףץ") for w, _clue in crossword.parse_entries(text)), theme
    finally:
        i18n.set_language("en")


def test_crosswords_cross_and_word_lists_are_in_the_script(rtl):
    script = ARABIC if rtl == "ar" else HEBREW
    for theme, text in words.THEMES_BY_LANGUAGE[rtl].items():
        assert all(script.search(w) for w in text.split()), theme
    for theme in crossword.THEMES_BY_LANGUAGE[rtl]:
        assert len(crossword.parse_entries(crossword.THEMES_BY_LANGUAGE[rtl][theme])) >= 12, theme
        out = crossword.draw(RecordingCanvas(), Box(0, 0, 2400, 3000), mulberry32(7), 6,
                             Settings(cross_theme=theme), dpi=300)
        assert out and len(out["clues"]) >= 5, theme
    assert set(pictures.WORDS[rtl]) == set(pictures.PICTURES)
    assert len(reading.passages(rtl)) == 30 and all(script.search(p["title"]) for p in reading.passages(rtl))


def test_logic_clues_dont_follow_the_childs_gender(rtl):
    p = logic.make_puzzle(mulberry32(2), 9)
    for clue in p["clues"]:
        text = logic.sentence(p, clue)
        assert "{" not in text and text.endswith(".") and linebreak.is_rtl(text)


def test_sound_sorts_cut_their_words_by_sound(rtl):
    how, table = phonics.SOUNDS[rtl][2]
    assert how == "in"
    if rtl == "he":   # the final letters, at a word's end
        assert set(table) == set("ךםןףץ") and all(w.endswith(s) for s, ws in table.items() for w in ws)


def test_reading_choices_are_lettered_in_the_alphabet(rtl):
    ctx = RecordingCanvas()
    reading.draw(ctx, Box(0, 0, 2400, 3000), mulberry32(1), 2, Settings(), dpi=300)
    lead = [t.split()[0] for t in _texts(ctx) if re.match(r"^\S\s\s", t)]
    assert lead and set(lead) <= set({"ar": "أبجد", "he": "אבגד"}[rtl])


# --- calendar, money, digits, handwriting ----------------------------------------------------------------------------

def test_weeks_start_on_saturday_in_arabic_and_sunday_in_hebrew():
    for lang, first in (("ar", 5), ("he", 6)):
        i18n.set_language(lang)
        try:
            assert planner.first_weekday(Settings()) == first
            assert planner.first_weekday(Settings(cal_start="mon")) == 0
        finally:
            i18n.set_language("en")
    assert planner.first_weekday(Settings(cal_start="sat")) == 5 and "sat" in planner.WEEK_STARTS


@pytest.mark.parametrize("lang,cur", [("he", "ILS"), ("ar", "SAR")])
def test_shekel_and_riyal_sums_add_up(lang, cur):
    i18n.set_language(lang)
    try:
        assert money.currency("auto") == cur

        def cents(text):
            return round(float(re.search(r"\d+(?:\.\d+)?", text).group()) * 100)
        for c in range(1, 11):
            for _ in range(5):
                a, sign, b, answer, _blank = money.make_sum(mulberry32(c * 7 + _), c, cur)
                if sign == "coins":
                    assert set(b) <= set(money.COINS[cur]) and cents(answer) == sum(b)
                    continue
                assert not linebreak.is_rtl(f"{a} {sign} {b} = ")   # an isolated amount: the sum reads left to right
                got = cents(a) + cents(b) if sign == "+" else cents(a) - cents(b)
                assert got == cents(answer)
                if cur == "ILS":
                    assert cents(a) % 10 == cents(b) % 10 == 0   # no coin under 10 agorot
    finally:
        i18n.set_language("en")


def test_eastern_arabic_digits_are_an_arabic_page_setting():
    s = Settings(gen="maths", digits="eastern", dpi=40)
    assert Settings.from_dict({"digits": "nonsense"}).digits == "western"
    ctx = RecordingCanvas()
    i18n.set_language("ar")
    try:
        draw_page(ctx, geometry(s), single_page(s), s)
        assert ctx.eastern_digits and ctx.shown("12.50 + 3") == "١٢٫٥٠ + ٣"
    finally:
        i18n.set_language("en")
    draw_page(ctx, geometry(s), single_page(s), s)
    assert not ctx.eastern_digits and ctx.shown("12") == "12"   # other languages print Western digits


def test_handwriting_in_arabic_and_hebrew(rtl):
    rows = trace.lines_to_trace(mulberry32(1), 5, Settings(trace_source="lower"))
    if rtl == "ar":   # a letter's shapes: alone, starting, in the middle of and ending a word
        assert all(r.split()[0] in i18n.alphabet() and "ـ" in r for r in rows)
        assert trace.arabic_forms("ب") == "ب بـ ـبـ ـب" and trace.arabic_forms("د") == "د ـد"
    else:             # the alphabet with its final letters
        assert set(rows) <= set(trace.HEBREW_WITH_FINALS)
    family, _w = trace.font_for(Settings(trace_style="joined"))
    assert family == qt.rtl_hand_family(rtl)
    asc, xh, desc = trace.guide_lines("", 500)
    assert 0 < xh < asc and desc > 0


# --- every page -------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("gen", sorted(GENERATORS))
def test_every_page_draws_in_arabic_and_hebrew(rtl, gen):
    s = Settings(gen=gen, seed=3, dpi=50, name_line=True, title="")
    ctx = RecordingCanvas()
    draw_page(ctx, geometry(s), single_page(s), s)
    texts = _texts(ctx)
    english = [t for t in texts if re.search(r"[A-Za-z]{4}", t) and not (ARABIC.search(t) or HEBREW.search(t))]
    if gen not in ("ladder", "name"):   # the ladder's English words are the fallback; "Hello" is the name typed
        assert english == [], english
    svg = SvgCanvas(*geometry(s).box[2:], 8.5, 11)
    draw_page(svg, geometry(s), single_page(s), s)
    assert "<svg" in str(svg)
