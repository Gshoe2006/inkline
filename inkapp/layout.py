"""6.0's window layout: a rail of what you're working on, the options for it, and a toolbar over the preview.

- Rail: Make · Photo (the two modes) and Booklet · Poster · Print (more options for what's made); each shows its own
  page of options beside it.
- Fold: a section of options that opens and closes; every page holds its options in folds, and the folds on a page
  take turns, one open at a time, so a page fits without scrolling.
- Gallery: the patterns used last as pictures, to choose one by sight (the Pattern list under it has them all).
- Popup: a toolbar button whose panel holds real controls (Presets).
- HelpButton: the small "?" at the right of a fold's heading (and beside Presets' list): the user guide at the page
  and heading about that section.
- Touch screens (theme.TOUCH): BottomBar, the rail's entries along the bottom of a phone-width window, with Preview
  (the options page and the preview take turns there); MenuButton, the menu bar's menus in the toolbar, as Android
  has no menu bar.
"""

from itertools import accumulate

from PySide6.QtCore import QEvent, QObject, QSize, Qt, Signal
from PySide6.QtGui import QAction, QIcon, QPixmap
from PySide6.QtWidgets import (QComboBox, QFrame, QGridLayout, QHBoxLayout, QMenu, QScrollArea, QStyle,
                               QStyleOptionComboBox, QToolButton, QVBoxLayout, QWidget)

from inkengine import linebreak
from inkengine.i18n import tr

from . import theme

RAIL = [("make", "Create"), ("photo", "Photo"), ("booklet", "Booklet"), ("poster", "Poster"), ("print", "Print")]
RAIL_WIDTH = 100
GALLERY = 6                     # patterns shown as pictures
GALLERY_START = ["mandala", "maze", "words", "maths", "crossword", "bingo"]   # before any have been used


class Rail(QFrame):
    """The column of what you're working on. chosen(key) when one is clicked."""
    chosen = Signal(str)

    def __init__(self):
        super().__init__()
        self.setObjectName("rail")
        self.setFixedWidth(RAIL_WIDTH)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 12, 8, 12)
        lay.setSpacing(theme.PAIR_GAP)
        self.buttons = {}
        for i, (key, text) in enumerate(RAIL):
            if i == 2:   # the modes, then what's made from them
                line = QFrame()
                line.setObjectName("railLine")
                line.setFixedHeight(1)
                lay.addWidget(line)
            b = QToolButton()
            b.setObjectName("railButton")
            b.setText(tr(text))
            b.setToolTip(tr("{name} ({keys})").format(name=tr(text), keys=f"Ctrl+{i + 1}"))   # the window's shortcut
            b.setCheckable(True)   # not exclusive buttons: those switch on the arrow keys, changing the mode by accident
            # the focus ring is the keyboard's: Tab reaches the rail, a click doesn't put a ring on it (_click moves a
            # ring that's already there to the page clicked)
            b.setFocusPolicy(Qt.FocusPolicy.TabFocus)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
            b.setMinimumHeight(48)
            b.clicked.connect(lambda _c=False, k=key: self._click(k))
            lay.addWidget(b)
            self.buttons[key] = b
        lay.addStretch(1)
        self.fit_width()

    def _click(self, key):
        from PySide6.QtWidgets import QApplication
        if QApplication.focusWidget() in self.buttons.values():   # the keyboard was on the rail: it follows the click
            self.buttons[key].setFocus(Qt.FocusReason.TabFocusReason)
        self.chosen.emit(key)

    def fit_width(self):
        """As wide as RAIL_WIDTH, or wider when a label needs it (a longer language, a wider font)."""
        need = max(b.fontMetrics().horizontalAdvance(b.text()) for b in self.buttons.values()) + 16 + 16
        w = max(RAIL_WIDTH, need)
        if self.width() != w or self.minimumWidth() != w:
            self.setFixedWidth(w)
        for b in self.buttons.values():
            b.setFixedWidth(w - 16)

    def changeEvent(self, ev):
        from PySide6.QtCore import QEvent
        if ev.type() in (QEvent.Type.StyleChange, QEvent.Type.FontChange, QEvent.Type.PolishRequest):
            self.fit_width()
        super().changeEvent(ev)

    def showEvent(self, ev):
        self.fit_width()   # once the stylesheet has set the labels' font
        super().showEvent(ev)

    def show_key(self, key):
        """Mark one as chosen (clicking the one already chosen keeps it so)."""
        for k, b in self.buttons.items():
            if b.isChecked() != (k == key):
                b.setChecked(k == key)


class BottomBar(QFrame):
    """The rail's entries along the bottom of a phone-width window, and Preview: chosen(key) when one is tapped
    ("preview" for Preview). The one shown is marked as the rail marks it."""
    chosen = Signal(str)

    def __init__(self):
        super().__init__()
        self.setObjectName("bottomBar")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(4, 0, 4, 0)
        lay.setSpacing(0)
        self.buttons = {}
        for i, (key, text) in enumerate(RAIL + [("preview", "Preview")]):
            b = QToolButton()
            b.setObjectName("bottomButton")
            b.setText(tr(text))
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
            b.setSizePolicy(b.sizePolicy().horizontalPolicy().Expanding, b.sizePolicy().verticalPolicy())
            b.setMinimumHeight(theme.TOUCH_TARGET)
            b.clicked.connect(lambda _c=False, k=key: self.chosen.emit(k))
            lay.addWidget(b, 1)
            self.buttons[key] = b

    def show_key(self, key):
        for k, b in self.buttons.items():
            if b.isChecked() != (k == key):
                b.setChecked(k == key)


class MenuButton(QToolButton):
    """The menu bar's menus (File, Edit, View, Help: the same menus, so their shortcuts and ticks stay one) from a
    toolbar button, for a touch screen with no menu bar."""

    def __init__(self, menus):
        super().__init__()
        self.setObjectName("toolbarMenu")   # as Presets and More designs
        self.setText(tr("Menu") + "  ▾")   # as Popup's buttons (Presets)
        self.setAccessibleName(tr("Menu"))
        self.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.panel = QMenu(self)
        self.presets = QAction(tr("Presets"), self)   # on a phone, where the toolbar has no room for it
        self.panel.addAction(self.presets)
        self.presets.setVisible(False)
        self.panel.addSeparator()
        for m in menus:
            self.panel.addAction(m.menuAction())   # (addMenu would make PySide think the panel owns m)
        self.setMenu(self.panel)

    @staticmethod
    def _strip(opt):
        """No style's own arrow (the text ends in ▾): the stylesheet hides it, and so does this with any other."""
        from PySide6.QtWidgets import QStyleOptionToolButton
        f = QStyleOptionToolButton.ToolButtonFeature
        opt.features &= ~(f.HasMenu | f.MenuButtonPopup)

    def paintEvent(self, _event):
        from PySide6.QtWidgets import QStyleOptionToolButton, QStylePainter
        from .widgets import paint_with_arrow
        opt = QStyleOptionToolButton()
        self.initStyleOption(opt)
        self._strip(opt)
        p = QStylePainter(self)
        paint_with_arrow(self, p, opt, lambda o: p.drawComplexControl(QStyle.ComplexControl.CC_ToolButton, o))


class HelpButton(QToolButton):
    """A small "?" for a section: wanted(page, anchor) asks for the user guide at that page and heading (guide.anchors).
    A circle in the heading's muted colour, as quiet as the fold's own arrow, at a finger's size with touch (its
    margin is part of what can be tapped); with the desktop's style, a plain raised-on-hover tool button. Reached
    with Tab, after the heading it belongs to (as the heading itself is), never by a click."""
    wanted = Signal(str, str)

    def __init__(self, section, page, anchor=""):
        super().__init__()
        self.setObjectName("sectionHelp")
        self.page, self.anchor = page, anchor
        self.setText("?")
        self.setAccessibleName(tr("Help: {section}").format(section=section))
        self.setToolTip(tr("Read about this in the user guide"))
        self.setAutoRaise(True)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clicked.connect(lambda: self.wanted.emit(self.page, self.anchor))


class FoldHead(QToolButton):
    """A fold's heading: its arrow just before the title, at the right of the heading in Arabic and Hebrew. Qt draws a
    tool button's arrow (setArrowType) at its left whatever the direction, though it mirrors an icon; so the arrow is
    painted as an icon, in the muted colour (the accent's text colour under the mouse or the keyboard's focus, as the
    title is; the desktop's text colour in its style), and setArrowType still says which way it points and sizes the
    button."""

    def paintEvent(self, _event):
        from PySide6.QtCore import QPointF
        from PySide6.QtGui import QPainter, QPalette, QPolygonF
        from PySide6.QtWidgets import QStyleOptionToolButton, QStylePainter
        opt = QStyleOptionToolButton()
        self.initStyleOption(opt)
        arrow = self.arrowType()
        if arrow != Qt.ArrowType.NoArrow:
            colour = opt.palette.color(QPalette.ColorRole.ButtonText)
            if theme._APPLIED["look"] == "inkline":   # muted, as quiet as the "?" beside it; the accent when the title is
                from PySide6.QtGui import QColor
                lit = opt.state & (QStyle.StateFlag.State_MouseOver | QStyle.StateFlag.State_HasFocus)
                t = theme.tokens()
                colour = QColor(t.accent_text if lit and self.isEnabled() else t.muted)
            size, ratio = opt.iconSize, self.devicePixelRatioF()
            pix = QPixmap(size * ratio)
            pix.setDevicePixelRatio(ratio)
            pix.fill(Qt.GlobalColor.transparent)
            p = QPainter(pix)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(colour)
            mid, r = QPointF(size.width() / 2, size.height() / 2), min(size.width(), size.height()) * 0.25
            points = {Qt.ArrowType.DownArrow: [(-r, -r / 2), (r, -r / 2), (0, r / 2)],
                      Qt.ArrowType.UpArrow: [(-r, r / 2), (r, r / 2), (0, -r / 2)],
                      Qt.ArrowType.RightArrow: [(-r / 2, -r), (r / 2, 0), (-r / 2, r)],
                      Qt.ArrowType.LeftArrow: [(r / 2, -r), (-r / 2, 0), (r / 2, r)]}[arrow]
            p.drawPolygon(QPolygonF([mid + QPointF(x, y) for x, y in points]))
            p.end()
            opt.icon = QIcon(pix)
            opt.arrowType = Qt.ArrowType.NoArrow
            opt.features &= ~QStyleOptionToolButton.ToolButtonFeature.Arrow
        QStylePainter(self).drawComplexControl(QStyle.ComplexControl.CC_ToolButton, opt)


class Fold(QWidget):
    """A section that opens and closes (its heading is the button). Same .add() as widgets.Section. With guide=(page,
    anchor), a HelpButton (.help) at the heading's right opens the user guide there."""
    opened = Signal()

    def __init__(self, title, open_=False, guide=None):
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(theme.HEADING_GAP)
        self.title = tr(title)
        self.head = FoldHead()
        self.head.setObjectName("foldHead")
        self.head.setCheckable(True)
        self.head.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.head.setArrowType(Qt.ArrowType.DownArrow if open_ else closed_arrow())
        self.head.setText(self.title.upper())   # as Section's legend
        self.head.setAccessibleName(self.title)
        self.head.setCursor(Qt.CursorShape.PointingHandCursor)
        self.head.setSizePolicy(self.head.sizePolicy().horizontalPolicy().Expanding,
                                self.head.sizePolicy().verticalPolicy())
        self.help = HelpButton(self.title, *guide) if guide else None
        if self.help is None:
            outer.addWidget(self.head)
        else:
            top = QHBoxLayout()
            top.setContentsMargins(0, 0, 0, 0)
            top.setSpacing(theme.PAIR_GAP)
            top.addWidget(self.head, 1)
            top.addWidget(self.help, 0, Qt.AlignmentFlag.AlignVCenter)
            outer.addLayout(top)
        self.body = QWidget()
        lay = QVBoxLayout(self.body)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(theme.ROW_GAP)
        self._lay = lay
        outer.addWidget(self.body)
        self.head.toggled.connect(self._toggled)
        self.head.setChecked(open_)
        self.body.setVisible(open_)

    def add(self, *widgets):
        for w in widgets:
            self._lay.addWidget(w)
        return widgets[0] if len(widgets) == 1 else widgets

    def is_open(self):
        return self.head.isChecked()

    def set_open(self, on):
        self.head.setChecked(bool(on))

    def _toggled(self, on):
        self.body.setVisible(on)
        self.head.setArrowType(Qt.ArrowType.DownArrow if on else closed_arrow())
        if on:
            self.opened.emit()


def closed_arrow():
    """A closed fold's arrow: pointing the way text reads (left in Arabic and Hebrew: Qt doesn't turn arrows round)."""
    return Qt.ArrowType.LeftArrow if theme.is_rtl() else Qt.ArrowType.RightArrow


class ArrowKeys(QObject):
    """The keyboard in a grid of picture buttons (the gallery's patterns): the arrow keys move to the nearest one that
    way, as they're laid out on the screen (so a search that hides some, or a row that's short, still works), and
    Enter or Return chooses the one focused, as a click does. Up from the top row goes to `above`, if given (All
    patterns' search box); `scroll` is scrolled to keep the focused button in view. Right to left (Arabic, Hebrew),
    the grid is mirrored and the keys still go the way they point on the screen: ← to the next picture in reading
    order, → back towards the first, which is the top right one."""

    DIRS = {Qt.Key.Key_Left: (-1, 0), Qt.Key.Key_Right: (1, 0), Qt.Key.Key_Up: (0, -1), Qt.Key.Key_Down: (0, 1)}

    def __init__(self, parent, buttons, above=None, scroll=None):
        super().__init__(parent)
        self.buttons, self.above, self._scroll = list(buttons), above, scroll
        for b in self.buttons:
            b.installEventFilter(self)
        if above is not None:
            above.installEventFilter(self)

    def add(self, buttons):
        """More buttons, after the first (the shared templates, once their list has come)."""
        for b in buttons:
            if b not in self.buttons:
                self.buttons.append(b)
                b.installEventFilter(self)

    @property
    def scroll(self):
        """The scroll area given, else the one the buttons sit in (the gallery, in the sidebar's), if any."""
        if self._scroll is None and self.buttons:
            w = self.buttons[0].parentWidget()
            while w is not None and not isinstance(w, QScrollArea):
                w = w.parentWidget()
            return w
        return self._scroll

    def first(self):
        """The first button shown, in reading order (the top left one; the top right one right to left)."""
        shown = [b for b in self.buttons if b.isVisibleTo(b.window()) and b.isEnabled()]
        side = -1 if theme.is_rtl() else 1
        return min(shown, key=lambda b: (b.mapTo(b.window(), b.rect().topLeft()).y(),
                                         side * b.mapTo(b.window(), b.rect().center()).x()), default=None)

    def eventFilter(self, obj, e):
        if obj is self.above and e.type() == QEvent.Type.KeyPress and e.key() == Qt.Key.Key_Down:
            b = self.first()   # down from the search box: into the pictures
            if b is not None:
                b.setFocus(Qt.FocusReason.TabFocusReason)
                if self.scroll is not None:
                    self.scroll.ensureWidgetVisible(b)
                return True
        if e.type() == QEvent.Type.KeyPress and obj in self.buttons and \
                not e.modifiers() & ~Qt.KeyboardModifier.KeypadModifier:
            if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                obj.click()
                return True
            if e.key() in self.DIRS:
                target = self.nearest(obj, *self.DIRS[e.key()])
                if target is None and e.key() == Qt.Key.Key_Up and self.above is not None:
                    target = self.above
                if target is not None:
                    target.setFocus(Qt.FocusReason.TabFocusReason)
                    if self.scroll is not None and target in self.buttons:
                        self.scroll.ensureWidgetVisible(target)
                return True   # at the edge: stay (rather than the window turning a booklet's page)
        return super().eventFilter(obj, e)

    def nearest(self, b, dx, dy):
        """The button next to b that way: the nearest along it, keeping to its row or column."""
        top = b.window()
        here = b.mapTo(top, b.rect().center())
        best, score = None, None
        for c in self.buttons:
            if c is b or not c.isVisibleTo(top) or not c.isEnabled():
                continue
            p = c.mapTo(top, c.rect().center()) - here
            along, across = p.x() * dx + p.y() * dy, abs(p.x() * dy - p.y() * dx)
            if along > 2 and (score is None or along + 3 * across < score):
                best, score = c, along + 3 * across
        return best


def one_open(folds):
    """Folds that take turns: opening one closes the others."""
    for f in folds:
        f.opened.connect(lambda f=f: [g.set_open(False) for g in folds if g is not f])


class Gallery(QWidget):
    """The patterns as pictures: picked(gen) when one is clicked."""
    picked = Signal(str)

    def __init__(self, names, descriptions=None):
        super().__init__()
        self.names, self.descriptions = names, descriptions or {}
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(theme.PAIR_GAP)
        self.buttons = []
        for i in range(GALLERY):
            b = Tile(64, 86, 108)   # room for a name on two lines
            b.setAutoExclusive(False)
            b.clicked.connect(lambda _c=False, i=i: self._click(i))
            grid.addWidget(b, i // 3, i % 3)
            self.buttons.append(b)
        self.keys = ArrowKeys(self, self.buttons)
        self.gens = []

    def show_gens(self, gens, current):
        """Which patterns, in order, and the one in use (checked, if it's among them)."""
        self.gens = list(gens)[:GALLERY]
        for b, gen in zip(self.buttons, self.gens):
            b.set_name(tr(self.names.get(gen, gen)))
            b.setToolTip(tr(self.descriptions.get(gen) or self.names.get(gen, gen)))   # what it is, as All patterns says
            b.setChecked(gen == current)

    def set_picture(self, gen, img):
        if gen in self.gens and img is not None:
            self.buttons[self.gens.index(gen)].setIcon(QIcon(QPixmap.fromImage(img)))

    def _click(self, i):
        if i < len(self.gens):
            for k, b in enumerate(self.buttons):   # the one clicked stays chosen, even clicked again
                b.setChecked(k == i)
            self.picked.emit(self.gens[i])


# where a pattern's one-word name (in any language) breaks when it's wider than its picture: at the joins of its parts
JOINS = ["Belohnungs-tafel", "Belonings-kaart", "Buchstaben-salat", "Compren-sione", "Compré-hension", "compre-hension",
         "Crypto-gramme", "Critto-gramma", "Geheim-schrift", "Hussel-woorden", "Koordinaten-system", "Kreuzwort-rätsel",
         "Kruiswoord-puzzel", "Lese-verständnis", "Memory-kaarten", "Nono-gramma", "Rechen-übungen",
         "Reken-oefeningen", "Schüttel-wörter", "Vlecht-patroon", "desorde-nadas", "embara-lhadas"]
_JOINS = {j.replace("-", ""): [len(p) for p in accumulate(j.split("-"))][:-1] for j in JOINS}


def _cut(word, metrics, width):
    """(head, tail) of a word too wide for one line: after a hyphen it has, at a join (JOINS), or else as far in as
    fits leaving at least four letters to the second line; None when nothing fits."""
    def fits(k, mark):
        return metrics.horizontalAdvance(word[:k] + mark) <= width
    hyphens = [i + 1 for i, c in enumerate(word) if c == "-" and 0 < i < len(word) - 1]
    for k in reversed(hyphens):
        if fits(k, ""):
            return word[:k], word[k:]
    for k in reversed(_JOINS.get(word, [])):
        if fits(k, "-"):
            return word[:k] + "-", word[k:]
    k = max((k for k in range(4, len(word) - 3) if fits(k, "-")), default=0)
    return (word[:k] + "-", word[k:]) if k else None


def two_lines(text, metrics, width):
    """A picture button's name on up to two lines that fit width (px), broken between words; what doesn't fit on
    the second ends in …. A long name is no longer cut in the middle ("Tellin…e time")."""
    if linebreak.has_cjk(text):   # Japanese: broken between characters where its rules allow (no hyphen)
        lines = linebreak.wrap(metrics.horizontalAdvance, text, width)
        if len(lines) <= 1:
            return lines[0] if lines else text
        rest = text[len(lines[0]):].strip()
        return lines[0] + "\n" + metrics.elidedText(rest, Qt.TextElideMode.ElideRight, width)
    words, first = text.split(), ""
    for i, w in enumerate(words):
        t = f"{first} {w}".strip()
        if metrics.horizontalAdvance(t) <= width:
            first = t
            continue
        if not first:   # one word wider than the button (German's long nouns): broken where its parts join
            cut = _cut(w, metrics, width)
            if cut is None:
                return metrics.elidedText(text, Qt.TextElideMode.ElideRight, width)
            first, words[i] = cut
        rest = " ".join(words[i:])
        return first + ("\n" + metrics.elidedText(rest, Qt.TextElideMode.ElideRight, width) if rest else "")
    return first


class Tile(QToolButton):
    """A pattern as a picture with its name under it, on two lines when it needs them (two_lines)."""

    def __init__(self, icon_px, min_w, min_h):
        super().__init__()
        self.setObjectName("galleryItem")
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.setIconSize(QSize(icon_px, icon_px))
        self.setMinimumSize(min_w, min_h)
        self.name = ""

    def set_name(self, name):
        self.name = name
        self.setAccessibleName(name)
        self._relabel()

    def _relabel(self):
        self.setText(two_lines(self.name, self.fontMetrics(), max(self.width(), self.minimumWidth()) - 12))

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        self._relabel()

    def changeEvent(self, ev):
        super().changeEvent(ev)
        if ev.type() in (QEvent.Type.StyleChange, QEvent.Type.FontChange):
            self._relabel()


def recent_patterns(used, known):
    """The gallery's patterns: those used last (newest first), then the starting ones, without repeats."""
    out = []
    for g in list(used or []) + GALLERY_START:
        if g in known and g not in out:
            out.append(g)
    return out[:GALLERY]


def fit_first_entries(panel):
    """Each list in a panel (that has room to grow, as a popup has) at least as wide as its first entry ("Choose a
    preset…"), in the font it has now (a touch screen's is larger): never shown cut short."""
    for c in panel.findChildren(QComboBox):
        if not c.count():
            continue
        c.ensurePolished()
        opt = QStyleOptionComboBox()
        c.initStyleOption(opt)
        fm = c.fontMetrics()
        text = QSize(fm.horizontalAdvance(c.itemText(0)) + 4, fm.height())   # Qt elides a pixel or two early
        c.setMinimumWidth(c.style().sizeFromContents(QStyle.ContentsType.CT_ComboBox, opt, text, c).width())


class Popup(QToolButton):
    """A toolbar button that opens a panel of real controls under it (Presets). The panel is a popup window of its
    own, so Tab moves through its controls and Escape or a click outside closes it."""

    def __init__(self, text, panel):
        super().__init__()
        self.setText(tr(text) + "  ▾")
        self.setAccessibleName(tr(text))   # without the arrow
        self.setObjectName("toolbarMenu")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        # never narrower than its text, as the toolbar's push buttons ("Réglages…strés" was cut short)
        self.setSizePolicy(self.sizePolicy().horizontalPolicy().Minimum, self.sizePolicy().verticalPolicy())
        self.frame = QFrame(self, Qt.WindowType.Popup)
        self.frame.setObjectName("popupPanel")
        lay = QVBoxLayout(self.frame)
        lay.setContentsMargins(theme.PAD_X // 2 + 4, theme.PAD_X // 2 + 4, theme.PAD_X // 2 + 4, theme.PAD_X // 2 + 4)
        lay.addWidget(panel)
        self.frame.setMinimumWidth(320)
        self.panel = panel
        self.clicked.connect(lambda: self.open())

    def paintEvent(self, _event):
        """Its ▾ drawn, not typed (widgets.paint_with_arrow: Android's fonts have none)."""
        from PySide6.QtWidgets import QStyleOptionToolButton, QStylePainter
        from .widgets import paint_with_arrow
        opt = QStyleOptionToolButton()
        self.initStyleOption(opt)
        p = QStylePainter(self)
        paint_with_arrow(self, p, opt, lambda o: p.drawComplexControl(QStyle.ComplexControl.CC_ToolButton, o))

    def open(self, under=None):
        """Show the panel under the button (or under another widget: the Menu button, on a phone), kept on the
        screen, with the focus on its first control."""
        under = under or self
        fit_first_entries(self.panel)
        self.frame.ensurePolished()   # touch switched on since it was last shown: measured in the look it has now
        self.frame.layout().invalidate()
        self.frame.layout().activate()
        self.frame.adjustSize()
        pos = under.mapToGlobal(under.rect().bottomLeft())
        if theme.is_rtl():   # right to left: its right edge under the button's
            pos = under.mapToGlobal(under.rect().bottomRight())
            pos.setX(pos.x() - self.frame.width() + 1)
        screen = under.screen().availableGeometry() if under.screen() else None
        if screen is not None:
            pos.setX(max(screen.left(), min(pos.x(), screen.right() - self.frame.width())))
        self.frame.move(pos)
        self.frame.show()
        self.frame.raise_()
        self.frame.activateWindow()
        self.panel.focusNextChild() if self.panel.focusWidget() is None else None

    def close(self):
        self.frame.hide()


# --- every pattern, as pictures ------------------------------------------------------------------------------------
GROUP_NAMES = {"art": "Colouring and art", "puzzles": "Puzzles", "maths": "Maths", "literacy": "Reading and writing",
               "classroom": "Classroom"}
GROUPS = [("art", ["mandala", "truchet", "contour", "flow", "name", "symmetry", "glass", "gridcopy"]),
          ("puzzles", ["maze", "dots", "words", "crossword", "sudoku", "kakuro", "nonogram", "spot", "scramble", "logic",
                       "cryptogram", "calcudoku", "futoshiki", "skyscrapers", "killer", "numberpath"]),
          ("maths", ["maths", "speed", "bonds", "early", "clock", "fractions", "coords", "column", "charts"]),
          ("literacy", ["trace", "spelltest", "lscwc", "phonics", "wordday", "vocab", "blanks", "reading", "drawread", "ladder", "frames"]),
          ("classroom", ["bingo", "memory", "reward", "ruled", "calendar", "loopcards"])]
# more words a search finds a pattern by, besides its name and description (in this language or in English)
KEYWORDS = {"logic": "Einstein, reasoning, deduction, clues", "cryptogram": "Secret code, cipher, decode, quote, proverb",
            "ladder": "Words, spelling, letters, doublets", "calendar": "Month, week, planner, diary, schedule, dates",
            "lscwc": "Spelling words, learn, practise, fold, copy",
            "speed": "Times tables, multiplication, division, timed, quick, facts, test, minute",
            "drawread": "Reading, drawing, sentences, comprehension, picture, understanding",
            "coords": "Coordinates, plot, points, axes, graph, Battleships, ships, game, quadrants",
            "memory": "Pairs, matching, concentration, pelmanism, cards, game, cut out, numbers, dots",
            "bonds": "Part-whole, parts, whole, bar model, adding, number facts, addition, subtraction",
            "phonics": "Phonics, sounds, letters, digraphs, vowels, sorting, cut and stick, columns",
            "wordday": "Vocabulary, new word, meaning, definition, synonyms, opposites, syllables",
            "vocab": "Vocabulary, words, meanings, definitions, matching, draw lines, word bank, sentences, your own words",
            "blanks": "Gaps, cloze, missing words, sentences, word bank, grammar, your own words",
            "gridcopy": "Drawing, copy, grid, squares, enlarge, picture, art",
            "frames": "Comic, cartoon, panels, speech bubbles, story, plan, story map, writing frame, beginning, middle, end",
            "glass": "Window, church, mosaic, pieces, colouring, lead, rose window, colour by number",
            "calcudoku": "Cages, sums, logic, grid, adding, times, number puzzle, maths puzzle",
            "column": "Column, written method, carrying, borrowing, exchanging, long multiplication, bus stop, division",
            "charts": "Data, statistics, tally, pictogram, bar chart, graph, counting, survey, table",
            "loopcards": "I have who has, loop, chain, game, class, cut out, times tables, quick fire",
            "futoshiki": "Inequality, greater than, less than, signs, logic, grid, number puzzle",
            "skyscrapers": "Buildings, towers, heights, seen, logic, grid, number puzzle",
            "killer": "Sudoku, cages, sums, adding, totals, logic, grid, number puzzle",
            "numberpath": "Path, chain, counting, order, touching, neighbours, logic, grid, number puzzle"}


def _plain(text):
    """Lower case without accents, to search "maze" in "Laberinto" or "Mosaïque" alike."""
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn")


def matches(gen, query, names, descriptions, group=""):
    """Whether a pattern answers a search: its name, its description or its kind, in this language or in English."""
    q = _plain(query.strip())
    if not q:
        return True
    texts = [names.get(gen, gen), descriptions.get(gen, ""), gen, group, KEYWORDS.get(gen, "")]
    if any(q in _plain(t) or q in _plain(tr(t)) for t in texts if t):
        return True
    # a curriculum search ("year 2 fractions", "3.oa"): every word in the pattern's words and one of its learning
    # goals together (curriculum.search_texts), a number only as a whole number (so "year 2" isn't "12 × 12")
    from inkengine.curriculum import search_texts
    base = " ".join(_plain(t) + " " + _plain(tr(t)) for t in texts if t)
    return any(_every_word(q, base + " " + _plain(g)) for g in search_texts(gen))


def _every_word(query, text):
    """Whether every word of query is in text: "year 2" or "grade 3" as those words together, any other number only
    as a number on its own (not in 12, 2-D or 3/4), anything else anywhere."""
    import re
    query = re.sub(r"\b(year|grade) (\d+)\b", r"\1_\2", query)   # one word: "year_2"
    for w in query.split():
        if "_" in w:
            stage, n = w.split("_", 1)
            ok = re.search(rf"\b{stage} {n}(?!\d)", text)
        elif w.isdigit():
            ok = re.search(rf"(?<![\d./-]){w}(?![\d/-])", text)
        else:
            ok = w in text
        if not ok:
            return False
    return True


class AllPatterns(QWidget):
    """Every pattern as a picture, by kind, with a search box: picked(gen) when one is clicked. Pictures are drawn
    off the UI thread (thumbs.Thumbnails) and come in as they're ready."""
    picked = Signal(str)

    def __init__(self, names, descriptions, current=None):
        from PySide6.QtWidgets import QLabel, QLineEdit, QScrollArea
        from inkengine.page import Settings
        from . import thumbs
        super().__init__()
        self.names, self.descriptions = names, descriptions
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(theme.SECTION_GAP)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Search patterns, e.g. maze, maths, colouring"))
        self.search.setAccessibleName(tr("Search patterns"))
        self.search.setClearButtonEnabled(True)
        outer.addWidget(self.search)
        scroll = QScrollArea()
        scroll.setObjectName("sidebarScroll")
        scroll.setWidgetResizable(True)
        body = QWidget()
        lay = QVBoxLayout(body)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(theme.SECTION_GAP)
        self.buttons, self.headings, self._keys = {}, [], {}
        self.thumbs = thumbs.Thumbnails(thumbs.Look(h=80, dpi=16, thicken=1.6, darken=1.6))
        self.thumbs.ready.connect(self._ready)
        base = Settings(seed=20261117)
        specs = []
        for group, gens in GROUPS:
            head = QLabel(tr(GROUP_NAMES[group]).upper())
            head.setProperty("role", "legend")
            lay.addWidget(head)
            grid_w = QWidget()
            grid = QGridLayout(grid_w)
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setSpacing(theme.PAIR_GAP)
            for i, gen in enumerate(g for g in gens if g in names):
                b = Tile(80, 112, 132)
                b.setChecked(gen == current)
                b.set_name(tr(names[gen]))
                b.setToolTip(tr(descriptions.get(gen, names[gen])))
                b.clicked.connect(lambda _c=False, g=gen: self.picked.emit(g))
                grid.addWidget(b, i // 4, i % 4)
                self.buttons[gen] = b
                spec = thumbs.gallery_spec(base, gen)
                self._keys[thumbs.key(base, spec)] = gen
                specs.append(spec)
            lay.addWidget(grid_w)
            self.headings.append((head, grid_w, gens))
        self.empty = QLabel(tr("No pattern matches. Try another word."))
        self.empty.setProperty("role", "hint")
        self.empty.hide()
        lay.addWidget(self.empty)   # above the stretch: at the top, under the search box, where the pictures were
        lay.addStretch(1)
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)
        # the keyboard: Down from the search box into the pictures, arrows between them, Enter to choose; Enter in
        # the search box chooses the first match
        self.keys = ArrowKeys(self, self.buttons.values(), above=self.search, scroll=scroll)
        self.search.returnPressed.connect(lambda: self.keys.first() and self.keys.first().click())
        self.search.textChanged.connect(self.filter)
        self.thumbs.request(base, specs)

    def filter(self, query):
        shown = 0
        for (head, grid_w, gens), (group, _g) in zip(self.headings, GROUPS):
            any_here = False
            for g in gens:
                b = self.buttons.get(g)
                if b is None:
                    continue
                ok = matches(g, query, self.names, self.descriptions, GROUP_NAMES[group])
                b.setVisible(ok)
                any_here = any_here or ok
                shown += ok
            head.setVisible(any_here)
            grid_w.setVisible(any_here)
        self.empty.setVisible(shown == 0)
        return shown

    def _ready(self, k):
        gen = self._keys.get(k)
        img = self.thumbs.get(k)
        if gen in self.buttons and img is not None:
            self.buttons[gen].setIcon(QIcon(QPixmap.fromImage(img)))


def show_all_patterns(parent, names, descriptions, current, chosen):
    """The All patterns window: choosing one calls chosen(gen) and closes it."""
    from PySide6.QtWidgets import QDialog
    from .widgets import button
    d = QDialog(parent)
    d.setWindowTitle(tr("All patterns"))
    d.setObjectName("allPatterns")
    lay = QVBoxLayout(d)
    lay.setContentsMargins(theme.PAD_X, theme.PAD_X, theme.PAD_X, theme.PAD_X)
    grid = AllPatterns(names, descriptions, current)
    grid.picked.connect(lambda g: (chosen(g), d.accept()))
    lay.addWidget(grid, 1)
    close = button("Close")
    close.setAutoDefault(False)
    close.clicked.connect(d.reject)
    lay.addWidget(close, 0, Qt.AlignmentFlag.AlignRight)
    d.resize(560, 640)
    d.finished.connect(lambda _r: grid.thumbs.cancel())
    d.grid = grid
    grid.search.setFocus()
    return d
