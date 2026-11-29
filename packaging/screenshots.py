#!/usr/bin/env python3
"""Inkline's screenshots for the README and the Flathub listing (docs/screenshots/), made the same way every time.

    python3 packaging/screenshots.py                  every scene, into docs/screenshots/ (same names: links work)
    python3 packaging/screenshots.py OUT [SCENE ...]  into the folder OUT, only the scenes named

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


SCENES = {"colouring-page": colouring_page, "spot-the-difference": spot_the_difference,
          "photo-halftone": photo_halftone, "worksheet-pack": worksheet_pack, "all-patterns": all_patterns,
          "poster": poster, "names": names, "dark-theme": dark_theme, "tablet": tablet}


def main(argv):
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
