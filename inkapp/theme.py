"""Inkline's look, in one place: colour tokens, fonts, corners and sizes as a Qt palette and stylesheet (7.0's look,
to match the pen-nib icon; docs/look.md describes the tokens).

Every widget gets its colours, type and spacing from here (by object name or a "role" property),
never from literals of its own. Light and dark follow the desktop's colour scheme, as 2.x followed
the system's.
"""

from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QPalette


@dataclass(frozen=True)
class Tokens:
    bg: str            # the window's ground: the menu bar's and the toolbar's surroundings ("canvas" in docs/look.md)
    panel: str         # the options and every card: the surface text mostly sits on ("surface")
    ink: str           # text
    muted: str         # secondary text
    line: str          # borders and dividers
    accent: str        # process cyan: primary buttons, sliders, focus, selection
    accent_ink: str    # text on the accent
    table: str         # the "light table" the page sits on
    field: str         # inputs and plain buttons' fill: a step off the surface ("raised")
    off: str           # a disabled control's text and marks: plainly fainter than muted (High contrast's line is black)
    rail: str          # the rail of pages: a step below the options, so the window reads rail → options → page
    tint: str          # the accent, washed into the surface: what's chosen (the rail's page, a gallery tile, a list
                       # entry) and what the pointer is over (a button)
    accent_text: str   # the accent as text on the surface and on the tint: at least 4.5:1 on both (WCAG AA)


# 7.0's look: the icon's two cyans (its tile runs from dark's accent to light's) as the accents, the surfaces washed
# with a little of the same hue, the rail a step below the options (docs/look.md)
LIGHT = Tokens(bg="#eef2f5", panel="#ffffff", ink="#14191f", muted="#56606c", line="#d6dee5",
               accent="#0b7ea6", accent_ink="#ffffff", table="#dfe6ec", field="#f4f7f9", off="#a2abb5",
               rail="#eef2f5", tint="#e2f2f8", accent_text="#0a6a8c")
DARK = Tokens(bg="#0f1317", panel="#171c21", ink="#e6eaee", muted="#9aa4af", line="#2a323b",
              accent="#4dc2e6", accent_ink="#06222c", table="#0a0d10", field="#1f262d", off="#58616b",
              rail="#12171b", tint="#16323d", accent_text="#4dc2e6")
# more looks, under Edit → Settings → Appearance (each turned on there to be offered); every text colour on its
# background is at least 4.5:1 (WCAG AA), High contrast's at least 10:1 (its tint and rail stay white and light grey:
# no wash takes away contrast)
CONTRAST = Tokens(bg="#ffffff", panel="#ffffff", ink="#000000", muted="#2b2b2b", line="#000000",
                  accent="#003f8a", accent_ink="#ffffff", table="#c8c8c8", field="#ededed", off="#8a8a8a",
                  rail="#ffffff", tint="#ededed", accent_text="#002a5c")
WARM = Tokens(bg="#efe7da", panel="#fbf7f0", ink="#2b2219", muted="#62564a", line="#d8cbb6",
              accent="#9a4a12", accent_ink="#ffffff", table="#e2d6c3", field="#f6efe4", off="#ab9d89",
              rail="#f3ece1", tint="#f5e4d4", accent_text="#8a4210")
SLATE = Tokens(bg="#18202b", panel="#202a37", ink="#e6ebf2", muted="#a3afbf", line="#364357",
               accent="#7db3ff", accent_ink="#0a1830", table="#111821", field="#283444", off="#5f6d82",
               rail="#1b2430", tint="#253a56", accent_text="#7db3ff")
THEMES = {"light": LIGHT, "dark": DARK, "contrast": CONTRAST, "warm": WARM, "slate": SLATE}
THEME_NAMES = {"system": "Follow the system", "light": "Light", "dark": "Dark", "contrast": "High contrast",
               "warm": "Warm paper", "slate": "Slate"}
EXTRA_THEMES = ("contrast", "warm", "slate")   # offered only once turned on in Settings
CHOSEN = {"name": "system"}                    # the theme in use: a THEMES key, or "system" (light or dark as it is)

FONT_UI = ["Inter", "Cantarell", "Noto Sans", "Segoe UI", "sans-serif"]
FONT_HEAD = ["Space Grotesk", "Inter", "Cantarell", "Noto Sans", "sans-serif"]
FONT_MONO = ["JetBrains Mono", "IBM Plex Mono", "DejaVu Sans Mono", "monospace"]

# Sizes, in pixels, as 2.x set them.
SIDEBAR_WIDTH = 330
MAX_SIDEBAR_WIDTH = 480   # px: a desktop style with wide controls widens the sidebar this far at most
PAD_X = 20            # sidebar's side padding
SECTION_GAP = 18      # between sections
ROW_GAP = 10          # between rows in a section
HEADING_GAP = 8       # a section's heading to its first row
LABEL_GAP = 4         # a label to its control
SUB_INDENT = 12       # sub-options' indent, beside a 2 px line
PAIR_GAP = 8          # two controls side by side
STAGE_PAD = 24        # round the page in the preview
SHADOW_BLUR = 30      # the page's shadow
SHADOW_COLOUR = (0, 0, 0, 46)   # its colour: black at 18%, as 2.x's (rgb(0 0 0 / .18))
# Corner radii (7.0): small marks, the controls, the rail's buttons, and the larger cards and tiles
RADIUS_MARK = 4       # a checkbox's box, the focus round a checkbox
RADIUS = 8            # buttons, lists, fields, list entries
RADIUS_RAIL = 10      # the rail's buttons
RADIUS_CARD = 12      # gallery tiles, popups, the tour's card
PAPER_COLOUR = "#ffffff"   # pages are white paper in both themes (the preview's page, the page list's pictures)

# Touch screens (Android, or Edit → Settings → Appearance): every control at least as tall as a rail button, and a
# window narrower than ONE_COLUMN_WIDTH laid out in one column (the options page and the preview take turns): phones,
# and tablets held upright; beside the rail and the options page a narrower window would leave the preview too little
TOUCH_TARGET = 48          # px: the rail buttons' height, for every control
ONE_COLUMN_WIDTH = 1000    # px: narrower than this, one column
# A tablet held sideways (touch, at least ONE_COLUMN_WIDTH wide): its height is what limits a portrait page, so the
# page gets a narrower margin on the light table, and the options get the room beside the page it can't use, up to
# TOUCH_SIDEBAR_WIDTH (touch-sized lists show more of their text; at 1024 px the preview keeps over half the width)
TOUCH_STAGE_PAD = 12       # px: round the page in the preview, on a touch screen (STAGE_PAD otherwise)
TOUCH_SIDEBAR_WIDTH = 380  # px: the options' width on a tablet, at most
TOUCH = {"on": False}


def _families(fams):
    """A CSS font-family list; in Japanese, Chinese and Korean, with the language's fonts (Inkline's own Noto Sans JP,
    SC or KR among them, registered here) before the generic fallback, so the window's text has a font wherever it
    runs; in Arabic and Hebrew, with Inkline's Noto Naskh Arabic and Noto Sans Hebrew (they have no Latin letters, so
    Latin text keeps its font). Always with Inkline Symbols, for the symbols the other fonts lack."""
    from inkengine import i18n, qt
    if qt.register_symbols():   # the symbols the other fonts lack (▾ ✕ ❐ ↺ ↻), before the generic fallback
        fams = fams[:-1] + [qt.SYMBOLS_FAMILY] + fams[-1:]
    if i18n.LANG in ("ja", "zh", "ko"):
        from inkengine import qt
        qt.cjk_family(i18n.LANG)
        fams = fams[:-1] + qt.cjk_families(i18n.LANG) + fams[-1:]
    elif i18n.is_rtl():
        from inkengine import qt
        qt.make_font(10)   # (registers them)
        fams = fams[:-1] + qt.RTL_FAMILIES + fams[-1:]
    return ", ".join(f'"{f}"' if " " in f else f for f in fams)


def apply_direction(app):
    """The application's layout direction for its language: right to left in Arabic and Hebrew (Qt mirrors every
    layout, and the few places Inkline draws or places things itself ask is_rtl()), left to right otherwise."""
    from inkengine import i18n
    want = Qt.LayoutDirection.RightToLeft if i18n.is_rtl() else Qt.LayoutDirection.LeftToRight
    if app is not None and app.layoutDirection() != want:
        app.setLayoutDirection(want)


def is_rtl():
    """Whether the window is laid out right to left (Arabic, Hebrew)."""
    app = QGuiApplication.instance()
    return app is not None and app.layoutDirection() == Qt.LayoutDirection.RightToLeft


def is_dark():
    app = QGuiApplication.instance()
    try:
        return app.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except AttributeError:   # Qt before 6.5
        return False


def tokens(dark=None):
    """The colours to use: dark or light when asked (the self-test), else the theme chosen, else the system's."""
    if dark is None and CHOSEN["name"] in THEMES:
        return THEMES[CHOSEN["name"]]
    return DARK if (is_dark() if dark is None else dark) else LIGHT


def contrast(a, b):
    """WCAG's contrast ratio of two "#rrggbb" colours (1 to 21)."""
    def lum(c):
        ch = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        ch = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in ch]
        return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


PAPER_MARK_CONTRAST = 3.0   # a mark drawn on the paper (a box's outline and handles): at least this on white (WCAG's
                            # 3:1 for what you need to see to use a control)


def paper_accent(t=None):
    """The accent for marks drawn on the page (the arranged boxes' outlines, handles and name tag, a poster's sheet
    outlines): the theme's own where it shows on white paper, else the light theme's (dark's and Slate's light cyan and
    blue are about 2:1 there), as the printer's dead strip is hatched in the light theme's grey."""
    t = t or tokens()
    return t.accent if contrast(t.accent, PAPER_COLOUR) >= PAPER_MARK_CONTRAST else LIGHT.accent


def paper_accent_ink(t=None):
    """Text on paper_accent (a box's or a sheet's name tag)."""
    t = t or tokens()
    return t.accent_ink if paper_accent(t) == t.accent else LIGHT.accent_ink


def offered(shown=()):
    """The themes to choose from: following the system, light and dark, then the extras turned on, in order."""
    return ["system", "light", "dark"] + [k for k in EXTRA_THEMES if k in (shown or ())]


def restore(prefs):
    """At start: the theme chosen last time, if it's still offered (an extra turned off since goes back to the
    system's)."""
    name = prefs.get("theme")
    CHOSEN["name"] = name if name in offered(prefs.get("themes_offered") or ()) else "system"


def use_theme(app, name):
    """Switch to a theme (a THEME_NAMES key) and restyle."""
    CHOSEN["name"] = name if name in THEME_NAMES else "system"
    return apply(app)


def palette(t):
    p = QPalette()
    c = QColor
    for role, value in ((QPalette.ColorRole.Window, t.bg), (QPalette.ColorRole.WindowText, t.ink),
                        (QPalette.ColorRole.Base, t.field), (QPalette.ColorRole.AlternateBase, t.panel),
                        (QPalette.ColorRole.Text, t.ink), (QPalette.ColorRole.Button, t.field),
                        (QPalette.ColorRole.ButtonText, t.ink), (QPalette.ColorRole.Highlight, t.accent),
                        (QPalette.ColorRole.HighlightedText, t.accent_ink), (QPalette.ColorRole.ToolTipBase, t.panel),
                        (QPalette.ColorRole.ToolTipText, t.ink), (QPalette.ColorRole.PlaceholderText, t.muted),
                        (QPalette.ColorRole.Mid, t.line), (QPalette.ColorRole.Link, t.accent)):
        p.setColor(role, c(value))
    for role in (QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText, QPalette.ColorRole.WindowText):
        p.setColor(QPalette.ColorGroup.Disabled, role, c(t.off))
    return p


_ARROW_DIR = None


def _arrow(colour):
    """A small down-pointing triangle in the given colour, as an image file the stylesheet can use (Qt
    stylesheets can't draw one from borders, as 2.x's CSS could)."""
    from PySide6.QtCore import QPointF
    from PySide6.QtGui import QPolygonF

    def draw(p):
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(colour))
        p.drawPolygon(QPolygonF([QPointF(1, 1), QPointF(19, 1), QPointF(10, 11)]))
    return _icon(f"arrow-{colour.lstrip('#')}", 20, 12, draw)


def _tick(colour):
    """A check mark in the given colour, for a ticked checkbox's box."""
    from PySide6.QtCore import QPointF
    from PySide6.QtGui import QPen

    def draw(p):
        p.setPen(QPen(QColor(colour), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawPolyline([QPointF(2, 6.5), QPointF(5, 9.5), QPointF(10.5, 2.5)])
    return _icon(f"tick-{colour.lstrip('#')}", 12, 12, draw)


def _icon(name, w, h, draw):
    """An image file drawn by draw(painter), for the stylesheet. Drawn fresh into this run's own temporary folder, so
    a stale or someone else's file is never picked up."""
    import os
    import tempfile
    from PySide6.QtGui import QImage, QPainter
    global _ARROW_DIR
    if _ARROW_DIR is None:
        import atexit
        import shutil
        _ARROW_DIR = tempfile.mkdtemp(prefix="inkline-")
        atexit.register(shutil.rmtree, _ARROW_DIR, True)   # gone when Inkline quits
    path = os.path.join(_ARROW_DIR, f"{name}.png")
    if not os.path.exists(path):
        img = QImage(w, h, QImage.Format.Format_ARGB32)
        img.fill(0)
        p = QPainter(img)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        draw(p)
        p.end()
        img.save(path, "PNG")
    return path.replace("\\", "/")


def touch_wanted(prefs, platform=None, env=None):
    """Whether to lay Inkline out for a finger: always on Android, iPhone and iPad, else as Settings (or
    INKLINE_TOUCH=1) says."""
    return touch_forced(platform, env) or prefs.get("touch") is True


def touch_forced(platform=None, env=None):
    """Touch mode that Settings can't turn off: on Android and iOS (iPhone, iPad), or with INKLINE_TOUCH=1."""
    import os
    import sys
    env = os.environ if env is None else env
    return (platform or sys.platform) in ("android", "ios") or env.get("INKLINE_TOUCH") == "1"


def stylesheet(t, touch=None):
    touch = TOUCH["on"] if touch is None else touch
    sheet = _stylesheet(t) + (touch_rules(t) if touch else "")
    from inkengine import i18n
    return mirror_css(sheet) if i18n.is_rtl() else sheet


def mirror_css(sheet):
    """A stylesheet for a window laid out right to left: Qt mirrors layouts but not a stylesheet's sides, so left and
    right swap in borders, padding, margins and text-align (the rail's accent bar goes to its outer, right edge), four
    padding values swap their right and left, and letter-spacing goes (spaced letters would break Arabic's joins)."""
    import re
    sheet = re.sub(r"\b(border|padding|margin)-(left|right)\b",
                   lambda m: f"{m.group(1)}-{'right' if m.group(2) == 'left' else 'left'}", sheet)
    sheet = re.sub(r"text-align: (left|right)",
                   lambda m: "text-align: " + ("right" if m.group(1) == "left" else "left"), sheet)
    sheet = re.sub(r"padding: ([^\s;]+) ([^\s;]+) ([^\s;]+) ([^\s;]+);", r"padding: \1 \4 \3 \2;", sheet)
    return re.sub(r"\s*letter-spacing: [^;]+;", "", sheet)


def touch_rules(t):
    """Touch mode's additions: controls a finger can hit (TOUCH_TARGET tall), larger handles and boxes, and text one
    step up the type sizes the stylesheet already uses (13 → 14, 14 → 16)."""
    h = TOUCH_TARGET
    return f"""
* {{ font-size: 16px; }}
QLabel[role="label"], QCheckBox, QComboBox, QLineEdit, QPushButton, QToolButton#toolbarMenu {{ font-size: 14px; }}
QComboBox, QLineEdit, QPushButton, QToolButton#toolbarMenu, QToolButton#foldHead {{ min-height: {h - 2 * 10}px; }}
QComboBox, QLineEdit, QPushButton, QToolButton#toolbarMenu {{ padding: 10px 10px; }}
QPushButton:focus, QComboBox:focus, QLineEdit:focus, QToolButton#toolbarMenu:focus {{ padding: 9px 9px; }}
QPushButton#newDesign {{ padding: 10px 14px; }}
QPushButton#newDesign:focus {{ padding: 9px 13px; }}
QPushButton[role="mini"] {{ font-size: 13px; padding: 10px 12px; }}
QPushButton[role="mini"]:focus {{ padding: 9px 11px; }}
QToolButton#foldHead {{ font-size: 12px; padding: 10px 0; }}
QToolButton#sectionHelp {{ font-size: 13px; border-radius: 12px; margin: {(h - 24) // 2}px; min-width: 22px; max-width: 22px;
  min-height: 22px; max-height: 22px; }}
QToolButton#sectionHelp:focus {{ min-width: 20px; max-width: 20px; min-height: 20px; max-height: 20px; }}
QToolButton#railButton {{ font-size: 13px; min-height: {h}px; }}
QToolButton#bottomButton {{ background: transparent; border: 0; border-top: 3px solid transparent; color: {t.muted};
  font-size: 13px; font-weight: 600; min-height: {h}px; padding: 2px 4px; }}
QToolButton#bottomButton:checked {{ border-top-color: {t.accent}; color: {t.accent_text}; }}
QToolButton#bottomButton:hover {{ color: {t.ink}; }}
QToolButton#bottomButton:focus {{ border: 2px solid {t.ink}; border-top-width: 3px; padding: 0 2px; }}
QToolButton#bottomButton:disabled {{ color: {t.off}; }}
QFrame#bottomBar {{ background: {t.panel}; border-top: 1px solid {t.line}; }}
QCheckBox::indicator {{ width: 22px; height: 22px; }}
QSlider {{ min-height: {h}px; }}
QSlider::groove:horizontal {{ height: 6px; border-radius: 3px; }}
QSlider::handle:horizontal {{ width: 24px; height: 24px; margin: -9px 0; border-radius: 12px; }}
QScrollBar:vertical {{ width: 12px; }}
QMenu::item {{ padding: 12px 24px; }}
QListWidget#helpContents, QListWidget#wordListNames {{ font-size: 14px; }}
QListWidget#helpContents::item, QListWidget#wordListNames::item {{ padding: 10px; min-height: {h - 2 * 10 - 2}px; }}
"""


def _filled_choice(t):
    """Where borders are as dark as the text (High contrast), the rail's chosen page is filled with the accent: an
    accent bar alone is hard to tell from the keyboard's black focus ring."""
    if t.line != t.ink:
        return ""
    return f"""
QToolButton#railButton:checked {{ background: {t.accent}; border-color: {t.accent}; color: {t.accent_ink}; }}
QToolButton#railButton:checked:focus {{ border: 2px solid {t.ink}; border-left: 4px solid {t.ink}; }}"""


def _stylesheet(t):
    ui, head, mono = _families(FONT_UI), _families(FONT_HEAD), _families(FONT_MONO)
    return f"""
* {{ font-family: {ui}; font-size: 14px; color: {t.ink}; }}
QMainWindow, QWidget#central {{ background: {t.bg}; }}

QFrame#sidebar {{ background: {t.panel}; border-right: 1px solid {t.line}; }}
QFrame#sidebar QWidget#sidebarColumn {{ background: {t.panel}; }}
QScrollArea#sidebarScroll {{ background: {t.panel}; border: 0; }}
QFrame#brand, QFrame#footer {{ background: {t.panel}; }}
QFrame#brand {{ border-bottom: 1px solid {t.line}; }}
QFrame#footer {{ border-top: 1px solid {t.line}; }}
QLabel#brandName {{ font-family: {head}; font-size: 20px; font-weight: 700; }}
QFrame#toolbar {{ background: {t.panel}; border-bottom: 1px solid {t.line}; }}
QFrame#toolbar QFrame#brand {{ border: 0; background: transparent; }}
QFrame#rail {{ background: {t.rail}; border-right: 1px solid {t.line}; }}
QFrame#railLine {{ background: {t.line}; border: 0; }}
QToolButton#railButton {{ background: transparent; border: 1px solid transparent; border-radius: {RADIUS_RAIL}px; color: {t.muted};
  font-size: 12px; font-weight: 600; padding: 4px; }}
QToolButton#railButton:hover {{ border-color: {t.line}; color: {t.ink}; }}
QToolButton#railButton:checked {{ background: {t.tint}; border-color: {t.tint}; border-left: 4px solid {t.accent};
  color: {t.accent_text}; padding-left: 1px; }}
QToolButton#railButton:focus {{ border: 2px solid {t.ink}; padding: 3px; }}
QToolButton#railButton:checked:focus {{ border: 2px solid {t.ink}; border-left: 4px solid {t.accent}; padding: 3px 3px 3px 1px; }}
QToolButton#railButton:disabled {{ color: {t.off}; }}{_filled_choice(t)}
QToolButton#galleryItem {{ background: {t.panel}; border: 1px solid {t.line}; border-radius: {RADIUS_CARD}px; font-size: 11px;
  padding: 4px; }}
QToolButton#galleryItem:hover {{ border-color: {t.accent}; }}
QToolButton#galleryItem:checked {{ border: 2px solid {t.accent}; background: {t.tint}; padding: 3px; }}
QToolButton#galleryItem:focus {{ border: 2px solid {t.ink}; padding: 3px; }}
QLabel#starterName {{ font-weight: 600; }}   /* a starter template's name on its card, over its description */
QToolButton#foldHead {{ background: transparent; border: 0; color: {t.ink}; font-size: 11px; font-weight: 600;
  letter-spacing: 1px; padding: 2px 0; text-align: left; }}
QToolButton#foldHead:hover {{ color: {t.accent_text}; }}
QToolButton#foldHead:focus {{ color: {t.accent_text}; text-decoration: underline; }}
QToolButton#sectionHelp {{ background: transparent; border: 1px solid {t.line}; border-radius: 9px; color: {t.muted};
  font-size: 11px; font-weight: 700; padding: 0; min-width: 16px; max-width: 16px; min-height: 16px; max-height: 16px; }}
QToolButton#sectionHelp:hover {{ border-color: {t.accent}; color: {t.ink}; }}
QToolButton#sectionHelp:focus {{ border: 2px solid {t.accent}; color: {t.accent}; min-width: 14px; max-width: 14px;
  min-height: 14px; max-height: 14px; }}
QFrame#tourCard {{ background: {t.panel}; border: 1px solid {t.accent}; border-radius: {RADIUS_CARD}px; }}
QFrame#tourOutline {{ background: transparent; border: 3px solid {t.accent}; border-radius: {RADIUS_CARD}px; }}
QLabel#tourTitle {{ font-family: {head}; font-size: 16px; font-weight: 700; }}
QFrame#popupPanel {{ background: {t.panel}; border: 1px solid {t.line}; border-radius: {RADIUS_CARD}px; }}
QToolButton#toolbarMenu {{ font-size: 13px; font-weight: 600; background: {t.panel}; border: 1px solid {t.line};
  border-radius: {RADIUS}px; padding: 7px 9px; }}
QToolButton#toolbarMenu:hover {{ background: {t.tint}; border-color: {t.accent}; }}
QToolButton#toolbarMenu:focus {{ border: 2px solid {t.accent}; padding: 6px 8px; }}
QToolButton#toolbarMenu::menu-indicator {{ image: none; width: 0; }}   /* its text ends in ▾, as Presets' does */
QToolButton#toolbarMenu:disabled {{ color: {t.off}; background: {t.panel}; }}
QLabel#brandTag {{ color: {t.muted}; font-size: 12px; }}
QLabel#brandVersion {{ color: {t.muted}; font-family: {mono}; font-size: 11px; }}

QLabel[role="legend"] {{ color: {t.ink}; font-size: 11px; font-weight: 600; letter-spacing: 1px; }}
QLabel[role="label"], QCheckBox {{ font-size: 13px; }}
QLabel[role="value"] {{ color: {t.muted}; font-family: {mono}; font-size: 12px; }}
QLabel[role="hint"], QLabel[role="status"] {{ color: {t.muted}; font-size: 12px; }}
QLabel[role="keys"] {{ color: {t.muted}; font-size: 11px; }}
QLabel[role="seed"] {{ color: {t.muted}; font-family: {mono}; font-size: 12px; }}
QLabel[role="pager"] {{ color: {t.muted}; font-family: {mono}; font-size: 12px; }}
QFrame[role="sub"] {{ border: 0; border-left: 2px solid {t.line}; }}

QComboBox, QLineEdit, QPushButton {{
  font-size: 13px; background: {t.field}; border: 1px solid {t.line}; border-radius: {RADIUS}px; padding: 7px 9px; }}
QPushButton {{ font-weight: 600; background: {t.panel}; }}
QPushButton:hover, QComboBox:hover {{ border-color: {t.accent}; }}
QPushButton:hover {{ background: {t.tint}; }}
QPushButton:focus, QComboBox:focus, QLineEdit:focus {{ border: 2px solid {t.accent}; padding: 6px 8px; }}
QCheckBox:focus {{ border: 2px solid {t.accent}; border-radius: {RADIUS_MARK}px; }}
QCheckBox::indicator {{ width: 14px; height: 14px; border: 1px solid {t.muted}; border-radius: {RADIUS_MARK}px; background: {t.field}; }}
QCheckBox::indicator:hover {{ border-color: {t.accent}; }}
QCheckBox::indicator:checked {{ background: {t.accent}; border-color: {t.accent}; image: url("{_tick(t.accent_ink)}"); }}
QCheckBox::indicator:disabled {{ background: {t.panel}; border-color: {t.off}; }}
QCheckBox::indicator:checked:disabled {{ background: {t.off}; border-color: {t.off}; image: url("{_tick(t.panel)}"); }}
QSlider::handle:horizontal:focus {{ border: 2px solid {t.ink}; }}
QComboBox::drop-down {{ border: 0; width: 22px; }}
QComboBox::down-arrow {{ image: url("{_arrow(t.muted)}"); width: 10px; height: 6px; margin-right: 8px; }}
QPushButton[role="primary"] {{ background: {t.accent}; color: {t.accent_ink}; border-color: {t.accent}; }}
QPushButton[role="primary"]:hover {{ background: {t.accent}; border-color: {t.ink}; }}
QPushButton:disabled, QPushButton[role="primary"]:disabled {{ background: {t.panel}; color: {t.off}; border-color: {t.line}; }}
QComboBox:disabled, QLineEdit:disabled {{ background: {t.panel}; color: {t.off}; border-color: {t.line}; }}
QComboBox::down-arrow:disabled {{ image: url("{_arrow(t.off)}"); }}
QLabel[role="label"]:disabled, QCheckBox:disabled, QLabel[role="value"]:disabled {{ color: {t.off}; }}
QSlider::sub-page:horizontal:disabled, QSlider::handle:horizontal:disabled {{ background: {t.off}; }}
QPushButton[role="mini"] {{ font-size: 12px; padding: 3px 8px; }}
QPushButton[role="mini"]:focus {{ padding: 2px 7px; }}
QPushButton[role="mini"]::menu-indicator {{ image: none; width: 0; }}
QPlainTextEdit {{ font-size: 13px; background: {t.field}; border: 1px solid {t.line}; border-radius: {RADIUS}px; padding: 4px 6px; }}
QPlainTextEdit:focus {{ border: 2px solid {t.accent}; padding: 3px 5px; }}
QPlainTextEdit:disabled {{ background: {t.panel}; color: {t.off}; border-color: {t.line}; }}
QPushButton#newDesign {{ padding: 7px 14px; }}
QPushButton#newDesign:focus {{ padding: 6px 13px; }}
QComboBox QAbstractItemView {{ background: {t.panel}; border: 1px solid {t.line}; selection-background-color: {t.accent};
  selection-color: {t.accent_ink}; }}
QSlider::groove:horizontal {{ height: 4px; background: {t.line}; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {t.accent}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: {t.accent}; width: 14px; height: 14px; margin: -5px 0; border-radius: 7px; }}
QProgressBar {{ background: {t.field}; border: 0; border-radius: 3px; max-height: 6px; }}
QProgressBar::chunk {{ background: {t.accent}; border-radius: 3px; }}


QListWidget#photoList, QListWidget#pageList, QListWidget#helpContents, QListWidget#wordListNames {{ background: {t.panel}; border: 2px solid transparent; border-radius: {RADIUS}px;
  font-size: 12px; }}
QListWidget#photoList:focus, QListWidget#pageList:focus, QListWidget#helpContents:focus, QListWidget#wordListNames:focus {{ border-color: {t.accent}; }}
QListWidget#photoList::item, QListWidget#pageList::item, QListWidget#helpContents::item, QListWidget#wordListNames::item {{ border: 1px solid {t.line}; border-radius: {RADIUS}px; padding: 4px; margin-bottom: 4px; }}
QListWidget#helpContents, QListWidget#wordListNames {{ font-size: 13px; }}
QListWidget#helpContents::item, QListWidget#wordListNames::item {{ padding: 6px 8px; }}
QListWidget#photoList::item:selected, QListWidget#pageList::item:selected,
QListWidget#helpContents::item:selected, QListWidget#wordListNames::item:selected {{ border-color: {t.accent}; background: {t.tint}; color: {t.ink}; }}
QFrame#drop {{ border: 2px dashed {t.line}; border-radius: {RADIUS}px; }}
QLabel#dropText {{ color: {t.muted}; font-size: 13px; }}
QLabel#dropText[named="true"] {{ color: {t.ink}; font-weight: 600; }}
QLabel#photoName, QLabel#pageName {{ font-size: 12px; }}
QLabel#pageThumb {{ background: {PAPER_COLOUR}; border: 1px solid {t.line}; }}
QTextBrowser#whatsNew, QTextBrowser#helpPage {{ background: {t.panel}; border: 1px solid {t.line}; border-radius: {RADIUS}px; padding: 8px; }}
QTextBrowser#about {{ background: {t.panel}; border: 1px solid {t.line}; border-radius: {RADIUS}px; padding: 8px; }}   /* (as What's new) */
QToolButton#designOption {{ background: {PAPER_COLOUR}; color: {LIGHT.muted}; border: 1px solid {t.line}; border-radius: {RADIUS}px; padding: 1px; }}   /* "Drawing…" on white paper, in both themes */
QToolButton#designOption:hover, QToolButton#designOption:focus {{ border: 2px solid {t.accent}; padding: 0; }}

QFrame#infoBar {{ background: {t.panel}; border-bottom: 1px solid {t.line}; }}
QLabel[role="info"] {{ color: {t.muted}; font-family: {mono}; font-size: 12px; }}
QLabel[role="infoBold"] {{ color: {t.ink}; font-family: {mono}; font-size: 12px; font-weight: 600; }}
QWidget#stage {{ background: {t.table}; border: 3px dashed transparent; }}
QWidget#stage[over="true"] {{ border-color: {t.accent}; }}
QLabel#busy {{ background: {t.panel}; color: {t.muted}; font-family: {mono}; font-size: 12px; border: 1px solid {t.line};
  border-radius: 10px; padding: 4px 10px; }}
QMenuBar {{ background: {t.panel}; }}
QMenu {{ background: {t.panel}; border: 1px solid {t.line}; }}
QMenu::item:selected {{ background: {t.accent}; color: {t.accent_ink}; }}
QMenu::item:disabled {{ color: {t.off}; }}
"""


# The desktop's own look, as Qt found it before Inkline styled anything (remember_desktop), and whether to use it
# instead of Inkline's (View → Use my desktop's style). Only a copy of Inkline that runs on the system's Qt can
# load the desktop's style (Breeze, Union...); the Flatpak, AppImage and .deb bring their own Qt, which has
# only its plain Fusion style.
DESKTOP = {"style": None, "palette": None, "on": False}
PLAIN = {"fusion", "windows"}   # Qt's own styles: what a copy without the desktop's style plugins finds


def remember_desktop(app):
    """Note the style and colours Qt chose from the desktop, before apply() replaces them."""
    if DESKTOP["style"] is None:
        DESKTOP["style"] = app.style().name()
        DESKTOP["palette"] = QPalette(app.palette())


def desktop_style_name():
    """The desktop's style, as Qt names it ("breeze"), or "" when this copy of Inkline can't load one."""
    name = (DESKTOP["style"] or "").lower()
    return "" if name in PLAIN else name


def apply(app, dark=None):
    """Style the whole application; returns the tokens used (the preview draws its light table with them).
    With the desktop's style on, the widgets keep the desktop's look and colours; the preview's paper and table
    still come from the tokens. Asked for the look the application already has, it changes nothing: setting a
    style or stylesheet again restyles every widget there is (half a second once the window is built)."""
    t = tokens(dark)
    if DESKTOP["on"] and DESKTOP["style"] and not TOUCH["on"]:   # touch sizes are Inkline's own stylesheet
        if _APPLIED["look"] == "desktop" and app.style() is _APPLIED["style"] and not app.styleSheet():
            return t
        app.setStyleSheet("")
        app.setStyle(DESKTOP["style"])
        app.setPalette(DESKTOP["palette"] if DESKTOP["palette"] is not None else app.style().standardPalette())
        _APPLIED.update(look="desktop", style=app.style())
        return t
    pal, sheet = palette(t), stylesheet(t)
    if (_APPLIED["look"] == "inkline" and app.style() is _APPLIED["style"] and app.styleSheet() == sheet
            and app.palette() == pal):
        return t
    app.setStyle("Fusion")
    app.setPalette(pal)
    app.setStyleSheet(sheet)
    _APPLIED.update(look="inkline", style=app.style())
    return t


_APPLIED = {"look": None, "style": None}   # what apply() last left the application with: "inkline" or "desktop"


def use_desktop(app, on):
    """Switch between Inkline's look and the desktop's style."""
    DESKTOP["on"] = bool(on)
    return apply(app)


def follow_system(app, changed=None):
    """Restyle when the desktop switches between light and dark, as 2.x followed the system."""
    def again(*_a):
        apply(app)
        if changed:
            changed()
    try:
        app.styleHints().colorSchemeChanged.connect(again)
    except AttributeError:   # Qt before 6.5: no live switching
        pass
