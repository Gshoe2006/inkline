#!/usr/bin/env python3
"""Inkline's screenshots for the README and the Flathub listing (docs/screenshots/), made the same way every time.

    python3 packaging/screenshots.py                  every scene, into docs/screenshots/ (same names: links work)
    python3 packaging/screenshots.py OUT [SCENE ...]  into the folder OUT, only the scenes named
    python3 packaging/screenshots.py guide [LANG ...] [PICTURE ...] [--out DIR]
                                                      the user guide's pictures, in every language (or those named)

The guide's pictures (GUIDE_SCENES) are small and focused: one part of the window (the rail, the gallery, a section),
cut out at its own size (each 2× pixel is drawn at half size in the guide), with a 1 px border of the light theme's
line colour (so it stands out on the guide's dark themes too), into inkapp/help/<code>/img/<name>.png, each in that
language (the window's words as the page names them), each under GUIDE_BUDGET bytes. The app's icon is in none of
them (it may change). They come out the same, byte for byte, each time (tests/test_guide.py checks).

The window is built offscreen (no display needed), with fresh settings in a temporary folder (so no first-start
question, tour or What's new), in English, at 1280 × 820 (the tablet at 1366 × 1024), in the light theme and
Inkline's own font (Inter; it says so when Inter isn't installed and the shots would come out in another font), with
fixed design numbers, at twice the pixels (a device pixel ratio of 2, for sharp text on high-density screens), then
saved as optimised PNGs (256 colours with Pillow when it's installed, then optipng when it's on the PATH).

The Google Play phone and tablet screenshots aren't made here: they come from the Android workflow's emulator
(packaging/android/screenshots.sh, the play-screenshots download).
"""

import json
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "docs", "screenshots")
SIZE = (1280, 820)
TABLET = (1366, 1024)
SCALE = 2
NAMES = "Ava, Ben, Cara, Dev, Ellie, Finn, Grace, Hugo, Isla, Jack, Kira, Leo"

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_SCALE_FACTOR"] = str(SCALE)
os.environ["INKLINE_CONFIG_DIR"] = tempfile.mkdtemp(prefix="inkline-shots-")
with open(os.path.join(os.environ["INKLINE_CONFIG_DIR"], "preferences.json"), "w", encoding="utf-8") as f:
    json.dump({"tour_seen": True, "update_check": False, "language": "en", "theme": "light"}, f)
sys.path.insert(0, ROOT)

from PySide6.QtCore import QPoint, QRect  # noqa: E402
from PySide6.QtGui import QColor, QFontDatabase, QPainter  # noqa: E402
from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

app = QApplication([])
# closing a scene's window with its work unsaved asks "Save changes?", which would wait for ever offscreen
QMessageBox.exec = lambda _box: QMessageBox.StandardButton.Discard
from inkapp import gcguard, theme  # noqa: E402
gcguard.install(app)
from inkengine import i18n  # noqa: E402

i18n.set_language("en")
theme.CHOSEN["name"] = "light"
theme.apply(app)


def wait(seconds):
    end = time.time() + seconds
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


def settle(w, extra=0.4):
    """Until the preview is drawn and nothing more is coming (the gallery's pictures, a fold's slide)."""
    end = time.time() + 60
    wait(0.2)
    while time.time() < end and not w.preview_settled:
        wait(0.05)
    wait(extra)


def window(size=SIZE):
    from inkapp.window import Window
    version = open(os.path.join(ROOT, "VERSION"), encoding="utf-8").read().strip()
    w = Window(version, remember=False)
    w.resize(*size)
    w.show()
    wait(0.5)
    return w


def design(w, page="make", **settings):
    w.state.update(**settings)
    w.sidebar.load()
    for key in settings:
        w._changed(key)
    w.schedule()
    w.sidebar.show_page(page)
    settle(w)


def save(pixmap, name, out):
    path = os.path.join(out, name + ".png")
    pixmap.save(path, "PNG")
    try:   # 256 colours: the window is flat colours and black lines, so it looks the same at a third of the size
        from PIL import Image
        with Image.open(path) as im:
            im.convert("RGB").quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(
                path, optimize=True)
    except ImportError:
        pass
    if os.system(f'optipng -quiet -o2 "{path}" >/dev/null 2>&1') != 0:
        pass   # optipng isn't installed: the PNG as it is
    print(f"{name}.png  {pixmap.width()}×{pixmap.height()}  {os.path.getsize(path) // 1024} KB")


# --- the scenes: (name, what it shows) ------------------------------------------------------------------------------

def colouring_page(w):
    """Create: a mandala, with the gallery of patterns over its options."""
    design(w, gen="mandala", complexity=6, weight=5, seed=4321)


def spot_the_difference(w):
    design(w, gen="spot", spot_base="truchet", complexity=5, seed=2026)


def worksheet_pack(w):
    """Booklet → Worksheet pack: a week of worksheets for 7–9 year olds, the page list showing the five days."""
    design(w, page="booklet", age="7-9", pack_theme="animals")
    w.sidebar.book_folds["pack"].set_open(True)
    from inkapp import window as win_module
    seeds = iter([101, 202, 303, 404, 505, 606])
    real = win_module.new_seed
    win_module.new_seed = lambda: next(seeds)
    try:
        w._make_pack("Make a week of worksheets")
    finally:
        win_module.new_seed = real
    w.sidebar.show_page("booklet")
    w.sidebar.book_folds["pack"].set_open(True)
    w.state.page = 1   # Monday's sheet, not the cover
    w.schedule()
    settle(w, 0.8)


def photo_halftone(w):
    """Photo: the sample photo as halftone dots."""
    from inkapp.sample import sample_photo
    w.add_photos([sample_photo()], False)
    wait(0.3)
    design(w, page="photo", mode="convert", style="halftone")


def poster(w):
    """Poster: flow lines across 2 × 2 sheets, with the sheet labels and trim marks."""
    design(w, page="poster", gen="flow", seed=77, poster=True, grid="2x2")


def names(w):
    """Print → Copies and names: a maths drill for each child in a class, each with its own sums and name."""
    design(w, page="print", gen="maths", age="7-9", seed=5)
    w.sidebar.folds["copies"].set_open(True)
    w.sidebar.copies_names.setText(NAMES)
    w.sidebar.copies_names.setCursorPosition(0)   # the names from the first
    w.schedule()
    settle(w, 0.8)


def all_patterns(w):
    """All patterns…: every pattern as a picture, by kind, over the window."""
    design(w, gen="maze", seed=11)
    from inkapp.layout import show_all_patterns
    from inkapp.sidebar import GEN_OPTIONS
    from inkengine.patterns import NAMES as PATTERN_NAMES
    d = show_all_patterns(w, PATTERN_NAMES, dict(GEN_OPTIONS), "maze", lambda _g: None)
    d.resize(720, 700)
    d.show()
    wait(0.3)
    d.grid.search.clearFocus()
    end = time.time() + 30   # its pictures, drawn in the background
    while time.time() < end and any(b.icon().isNull() for b in d.grid.buttons.values()):
        wait(0.1)
    wait(0.3)
    shot = w.grab()
    card = d.grab()
    p = QPainter(shot)
    at = QPoint((w.width() - d.width()) // 2, (w.height() - d.height()) // 2)
    p.fillRect(QRect(0, 0, w.width(), w.height()), QColor(0, 0, 0, 70))   # the window behind, dimmed
    for i in range(1, 9):   # a soft shadow round the card
        p.fillRect(QRect(at.x() - i, at.y() - i + 4, d.width() + 2 * i, d.height() + 2 * i), QColor(0, 0, 0, 7))
    p.drawPixmap(at, card)
    p.end()
    d.reject()
    return shot


def dark_theme(w):
    """The dark theme: a month calendar with a mandala to colour (a fixed month: "Next month" changes)."""
    theme.use_theme(app, "dark")
    w.preview.page.update()
    design(w, gen="calendar", cal_kind="month", cal_month=5, cal_year=2027, cal_art="mandala", seed=8)


def tablet(w):
    """The touch-screen layout on a tablet held sideways (1366 × 1024): finger-sized controls, the menus in the
    toolbar."""
    w.set_touch(True, save=False)
    design(w, gen="maze", maze_shape="heart", complexity=4, seed=31)


# --- the user guide's pictures: (name, what it shows) -> (the widget, the part of it) --------------------------------

GUIDE_BUDGET = 60 * 1024     # bytes: each guide picture at most
GUIDE_COLOURS = 64           # a part of the window is a few flat colours and text: 64 look as 256 do, smaller
PHONE = (400, 720)           # the touch picture's window: a phone held upright


def column_part(w, page, last, first=None, pad=10):
    """The options page's column, from its top (or from first) to under last: (widget, rect)."""
    from PySide6.QtCore import QRect
    w.sidebar.show_page(page)
    col = w.sidebar._columns[page]
    wait(0.3)
    top = 0 if first is None else max(0, first.mapTo(col, first.rect().topLeft()).y() - pad)
    bottom = last.mapTo(col, last.rect().bottomLeft()).y() + pad
    return col, QRect(0, top, col.width(), bottom - top)


def g_rail(w):
    """The rail: Create and Photo, then Booklet, Poster and Print."""
    from PySide6.QtCore import QRect
    rail = w.sidebar.rail
    return rail, QRect(0, 0, rail.width(), rail.buttons["print"].geometry().bottom() + 12)


def g_gallery(w):
    """Create: the gallery of the patterns used last, the Pattern list with All patterns…, and Age."""
    design(w, gen="mandala", seed=4321)
    return column_part(w, "make", w.sidebar.age)


def g_page_list(w):
    """Booklet, page by page: the page list, each page with its picture."""
    design(w, page="booklet", gen="maze", booklet=True, pages=3, mix=True, seed=12)
    w.sidebar.pages_edit.emit(True)
    w.sidebar.show_page("booklet")
    settle(w, 1.5)
    return column_part(w, "booklet", w.sidebar.page_change_btn, first=w.sidebar.book_folds["booklet"].head)


def g_copies(w):
    """Print → Copies and names, with a class's names typed."""
    design(w, page="print", gen="maths", age="7-9", seed=5)
    w.sidebar.folds["copies"].set_open(True)
    w.sidebar.copies_names.setText(NAMES)
    w.sidebar.copies_names.setCursorPosition(0)
    w.schedule()
    settle(w, 0.5)
    return column_part(w, "print", w.sidebar.copies_answers, first=w.sidebar.folds["copies"].head)


def g_paper(w):
    """Print → Paper: size, orientation, margin and resolution."""
    design(w, page="print", gen="mandala", seed=4321)
    return column_part(w, "print", w.sidebar.folds["paper"].body)


def g_poster(w):
    """Poster: Print it big, with the sheets and their overlap."""
    design(w, page="poster", gen="flow", seed=77, poster=True, grid="2x2")
    return column_part(w, "poster", w.sidebar.poster_opts)


def g_presets(w):
    """The toolbar's Presets panel, open (without the focus ring on its list)."""
    from PySide6.QtCore import QRect
    design(w, gen="mandala", seed=4321)
    w.sidebar.presets_btn.open()
    wait(0.4)
    frame = w.sidebar.presets_btn.frame
    frame.setFocus()
    wait(0.2)
    return frame, QRect(0, 0, frame.width(), frame.height())


def g_touch(w):
    """The touch-screen layout on a phone: one column, the rail's pages along the bottom, the menus in the toolbar."""
    from PySide6.QtCore import QRect
    design(w, gen="maze", maze_shape="heart", complexity=4, seed=31)   # drawn while the preview is in view
    w.set_touch(True, save=False)
    w.resize(*PHONE)   # one column: the options shown, the preview taking turns with them (it never settles there)
    wait(1.0)
    return w, QRect(0, 0, w.width(), w.height())


GUIDE_SCENES = {"rail": g_rail, "gallery": g_gallery, "page-list": g_page_list, "copies": g_copies,
                "paper": g_paper, "poster": g_poster, "presets": g_presets, "touch": g_touch}


def save_guide(widget, rect, path):
    """The part of the widget, with a 1 px border (2 px at twice the pixels), as a small PNG: (width, height, bytes)."""
    import subprocess
    from PySide6.QtGui import QPen
    pix = widget.grab(rect)
    p = QPainter(pix)
    p.setPen(QPen(QColor(theme.LIGHT.line), 1))
    p.drawRect(0, 0, rect.width() - 1, rect.height() - 1)   # in the widget's units: 1 is 2 pixels
    p.end()
    pix.save(path, "PNG")
    try:
        from PIL import Image
        with Image.open(path) as im:
            im.load()
            small = im.convert("RGB").quantize(GUIDE_COLOURS, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        small.save(path, optimize=True)
    except ImportError:
        pass
    try:
        subprocess.run(["optipng", "-quiet", "-o5", "-strip", "all", path], check=False)
    except OSError:
        pass   # optipng isn't installed: the PNG as it is
    return pix.width(), pix.height(), os.path.getsize(path)


def guide_pictures(langs, names=None, out=None):
    """The guide's pictures in each language, into inkapp/help/<code>/img/ (or out/<code>/img/)."""
    names = names or list(GUIDE_SCENES)
    total = 0
    for code in langs:
        i18n.set_language(code)
        folder = os.path.join(out or os.path.join(ROOT, "inkapp", "help"), code, "img")
        os.makedirs(folder, exist_ok=True)
        for name in names:
            theme.CHOSEN["name"] = "light"
            theme.TOUCH["on"] = False
            theme.apply(app)
            w = window()
            widget, rect = GUIDE_SCENES[name](w)
            wd, ht, size = save_guide(widget, rect, os.path.join(folder, name + ".png"))
            total += size
            print(f"{code}/img/{name}.png  {wd}×{ht}  {size / 1024:.1f} KB" +
                  (f"  (over {GUIDE_BUDGET // 1024} KB)" if size > GUIDE_BUDGET else ""))
            w.sidebar.presets_btn.close()
            w.close()
            w.deleteLater()
            wait(0.1)
            gcguard.collect()
    i18n.set_language("en")
    print(f"total {total / 1024:.0f} KB")


SCENES = {"colouring-page": colouring_page, "spot-the-difference": spot_the_difference,
          "photo-halftone": photo_halftone, "worksheet-pack": worksheet_pack, "all-patterns": all_patterns,
          "poster": poster, "names": names, "dark-theme": dark_theme, "tablet": tablet}


def main(argv):
    if argv[:1] == ["guide"]:
        args = argv[1:]
        out = None
        if "--out" in args:   # elsewhere than inkapp/help (the test that it comes out the same each time)
            at = args.index("--out")
            out, args = args[at + 1], args[:at] + args[at + 2:]
        langs = [a for a in args if a in i18n.LANGUAGES] or list(i18n.LANGUAGES)
        names = [a for a in args if a in GUIDE_SCENES]
        if len(langs) > 1:   # each language in a process of its own: a closed window lingers, and would be restyled
            import subprocess  # with every later one (each language slower than the last)
            for code in langs:
                subprocess.run([sys.executable, os.path.abspath(__file__), "guide", code, *names] +
                               (["--out", out] if out else []), check=True)
            return
        guide_pictures(langs, names or None, out)
        return
    out = argv[0] if argv else OUT
    chosen = argv[1:] or list(SCENES)
    unknown = [s for s in chosen if s not in SCENES]
    if unknown:
        sys.exit(f"No such scene: {', '.join(unknown)} (the scenes: {', '.join(SCENES)})")
    if "Inter" not in QFontDatabase.families():
        print("Inter isn't installed, so the screenshots are in another font (fonts-inter, or rsms.me/inter).")
    os.makedirs(out, exist_ok=True)
    for name in chosen:   # each in a window of its own, so one scene's settings don't leak into the next
        theme.CHOSEN["name"] = "light"
        theme.TOUCH["on"] = False
        theme.apply(app)
        w = window(TABLET if name == "tablet" else SIZE)
        shot = SCENES[name](w)
        save(shot if shot is not None else w.grab(), name, out)
        w.close()
        w.deleteLater()
        wait(0.1)
        gcguard.collect()


if __name__ == "__main__":
    main(sys.argv[1:])
