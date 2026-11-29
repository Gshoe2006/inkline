"""The app icon: packaging/make_icon.py's drawings are the committed files, every PNG size is there at its size, the
colours are the app's accents, and the Windows .ico, the Android icons and the window icon are made from them."""

import importlib.util
import os
import struct
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name, *parts):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, *parts))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def _png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    assert head[:8] == b"\x89PNG\r\n\x1a\n" and head[12:16] == b"IHDR", path
    return struct.unpack(">II", head[16:24])


MAKE_ICON = _load("make_icon", "packaging", "make_icon.py")


def test_the_committed_svgs_are_the_generators():
    assert MAKE_ICON.SVG == _read("inkline.svg")
    assert MAKE_ICON.SMALL == _read("icons", "inkline-small.svg")
    for svg in (MAKE_ICON.SVG, MAKE_ICON.SMALL, MAKE_ICON.PROJECT, MAKE_ICON.TEMPLATE):
        root = ET.fromstring(svg)
        assert root.tag.endswith("svg") and root.get("viewBox") == "0 0 256 256"
        assert "<text" not in svg   # no words in an icon


def test_every_png_size_is_there_at_its_size():
    assert MAKE_ICON.SIZES == (16, 22, 24, 32, 48, 64, 128, 256, 512)
    for n in MAKE_ICON.SIZES:
        path = MAKE_ICON.png_path(n)
        assert os.path.exists(path), path
        assert _png_size(path) == (n, n)


def test_the_small_sizes_are_the_simplified_drawing():
    """16-32 px draw SMALL (no slit, a thicker line), larger sizes the full drawing: the two differ."""
    assert MAKE_ICON.SMALL_MAX == 32
    assert MAKE_ICON.SLIT in MAKE_ICON.SVG and MAKE_ICON.SLIT not in MAKE_ICON.SMALL
    assert MAKE_ICON.LINE_SMALL in MAKE_ICON.SMALL and 'stroke-width="26"' in MAKE_ICON.SMALL


def test_the_tile_is_in_the_apps_accent_colours():
    from inkapp import theme
    assert MAKE_ICON.ACCENT_TOP == theme.DARK.accent and MAKE_ICON.ACCENT == theme.LIGHT.accent
    graphics = _read("packaging", "android", "play", "make_graphics.py")
    assert f'TOP, BOTTOM = "{theme.DARK.accent}", "{theme.LIGHT.accent}"' in graphics   # Android's adaptive layers


def test_the_tile_is_a_group_android_can_take_off():
    """make_graphics draws the adaptive icon's foreground from inkline.svg without <g id="tile">."""
    from PySide6.QtCore import QByteArray
    from PySide6.QtSvg import QSvgRenderer
    graphics = _load("make_graphics", "packaging", "android", "play", "make_graphics.py")
    fg = graphics._foreground_svg()
    assert 'id="tile"' not in fg and MAKE_ICON.TILE not in fg and MAKE_ICON.NIB in fg
    assert QSvgRenderer(QByteArray(fg.encode())).isValid()


def test_the_file_type_icons_carry_the_mark():
    assert MAKE_ICON.NIB in MAKE_ICON.PROJECT and MAKE_ICON.NIB in MAKE_ICON.TEMPLATE
    assert "stroke-dasharray" in MAKE_ICON.TEMPLATE and "stroke-dasharray" not in MAKE_ICON.PROJECT


def test_the_windows_ico_holds_every_size_up_to_256(tmp_path):
    build = _load("win_build", "packaging", "windows", "build.py")
    out = str(tmp_path / "i.ico")
    build.make_ico(out)
    with open(out, "rb") as f:
        data = f.read()
    reserved, kind, count = struct.unpack("<HHH", data[:6])
    assert (reserved, kind) == (0, 1)
    sizes = []
    for i in range(count):
        w, h, _c, _r, _planes, _bits, length, offset = struct.unpack("<BBBBHHII", data[6 + 16 * i:22 + 16 * i])
        png = data[offset:offset + length]
        assert png[:8] == b"\x89PNG\r\n\x1a\n"
        n = struct.unpack(">I", png[16:20])[0]
        assert (w or 256) == n == (h or 256)   # 0 in the directory means 256
        sizes.append(n)
    assert sizes == [16, 24, 32, 48, 64, 128, 256]


def test_the_macos_iconset_uses_the_png_sizes():
    build = _load("mac_build", "packaging", "macos", "build.py")
    for px, _name in build.ICON_SIZES:
        assert os.path.exists(MAKE_ICON.png_path(px))


def test_the_window_icon_has_every_size():
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    inkline = _load("inkline_main", "inkline.py")
    icon = inkline.window_icon(QIcon, os.path.join(ROOT, "inkline.svg"))
    assert sorted(s.width() for s in icon.availableSizes()) == list(MAKE_ICON.SIZES)


def test_the_review_site_has_the_icon():
    import base64
    import sys
    sys.path.insert(0, os.path.join(ROOT, "packaging"))
    import translation_sheet
    url = translation_sheet.favicon()
    assert base64.b64decode(url.split(",", 1)[1]).decode() == MAKE_ICON.SMALL
    assert '<link rel="icon" type="image/svg+xml" href="{{ICON}}">' in _read("packaging", "translations", "sheet.html")
