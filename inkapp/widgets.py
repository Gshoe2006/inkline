"""The sidebar's shared pieces, styled only through inkapp/theme (by the "role" property).

Section     an uppercase heading over a column of rows (2.x's fieldset and legend)
OptionRow   a label with a live value on the right, above its control (2.x's .row)
SubOptions  indented options with a line on their left, shown while their parent applies (2.x's .sub)
Pair        two rows side by side (2.x's .pair)
Hint        small muted help text (2.x's .hint)
Pager       ‹ Page 3 of 14 › (2.x's .pager)
MenuPushButton  a button that opens a menu, its text ending in "  ▾" (Add, Start again, Word lists)

own_look() and paint_frame() give a floating card (the tour's, the preview's "rendering…") its own background and
border when Inkline's stylesheet is off (View → Use my desktop's style), where it would otherwise be see-through.
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
                               QPushButton, QSlider, QVBoxLayout, QWidget)

from inkengine.i18n import tr

from . import theme


# (setting, value): the longer wording of an option whose text is kept short to fit its list (half the sidebar, in a
# Pair, or a photo style), shown as its tooltip there
OPTION_TIPS = {("sheet", "halves"): "Two, one above the other", ("sheet", "sides"): "Two, side by side",
               ("sheet", "banner"): "One wide, two below",
               ("sheet", "free"): "Place and size the designs yourself, and add text and lines",
               ("cal_start", "auto"): "As usual for the language",
               ("cal_start", "mon"): "Monday", ("cal_start", "sun"): "Sunday",
               ("cal_art", "mandala"): "A mandala to colour", ("cal_art", "truchet"): "Woven tiles to colour",
               ("cal_art", "flow"): "Flow lines to colour", ("cal_art", "contour"): "Contours to colour",
               ("dpi", 150): "150 dpi (draft)",
               ("style", "cbn"): "Colour by number (with a crayon key)",
               ("style", "dots"): "Dot-to-dot (numbered dots round the outline)",
               ("bonds_to", "auto"): "As Complexity sets it: up to 10, 20 or 100",
               ("bonds_missing", "mixed"): "The whole or a part, mixed",
               ("phonics_stage", "auto"): "As Complexity sets it: stage 1, 2 or 3",
               ("wotd_boxes", "auto"): "As Complexity sets it",
               ("wotd_boxes", "all"): "Every box on the sheet",
               ("phonics_task", "write"): "Write each word in its column",
               ("phonics_task", "cut"): "Cut out the words and stick them in",
               ("wotd_boxes", "young"): "Write, spell, clap, draw and a sentence",
               ("wotd_boxes", "vocab"): "What it means, same and opposite, a sentence",
               ("spell_kind", "test"): "Numbered lines to write the words you read aloud",
               ("spell_kind", "bee"): "Your sheet for a spelling bee: rounds of words, spare words, the spellers",
               ("bee_from", "words"): "Inkline's words for the level, each with what it means for you to read out",
               ("vocab_kind", "auto"): "As Complexity sets it",
               ("vocab_kind", "match"): "Draw a line from each word to its meaning",
               ("vocab_kind", "write"): "Match them, then write the word for each meaning",
               ("vocab_kind", "all"): "Match, write the words and use them in sentences"}


def _role(widget, role):
    widget.setProperty("role", role)
    return widget


def own_look():
    """True when Inkline's stylesheet is off (View → Use my desktop's style): a floating card then draws its own
    background and border in the desktop's colours, or its text would sit straight on what's under it."""
    return not QApplication.instance().styleSheet()


def paint_frame(widget, fill, radius=10, width=None):
    """A rounded border in the palette's highlight colour round the widget, filled with its window colour (fill),
    or an outline only."""
    from PySide6.QtGui import QPainter, QPalette, QPen
    pal = widget.palette()
    p = QPainter(widget)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    width = width or (1.5 if fill else 3.0)
    p.setPen(QPen(pal.color(QPalette.ColorRole.Highlight), width))
    p.setBrush(pal.color(QPalette.ColorRole.Window) if fill else Qt.BrushStyle.NoBrush)
    half = width / 2
    p.drawRoundedRect(widget.rect().toRectF().adjusted(half, half, -half, -half), radius, radius)
    p.end()


def label(text, role="label"):
    return _role(QLabel(tr(text)), role)


def label_as(text, role="label"):
    """A label for text that's already in the person's language (built from translated pieces)."""
    return _role(QLabel(text), role)


def button(text, role=None, tip=None):
    b = QPushButton(tr(text))
    if role:
        _role(b, role)
    if tip:
        b.setToolTip(tr(tip))
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    return b


class MenuPushButton(QPushButton):
    """A button that opens a menu (Add, Start again, Word lists): its text ends in "  ▾", as the toolbar's Presets
    and Menu do, and no style draws an arrow of its own beside it (the desktop's style drew one too: two arrows).
    The accessible name is the text without the arrow."""

    def __init__(self, text, role="mini", tip=None):
        super().__init__(tr(text) + "  ▾")
        self.setAccessibleName(tr(text))
        if role:
            _role(self, role)
        if tip:
            self.setToolTip(tr(tip))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        from PySide6.QtWidgets import QMenu
        self.setMenu(QMenu(self))

    def _option(self):
        from PySide6.QtWidgets import QStyleOptionButton
        opt = QStyleOptionButton()
        self.initStyleOption(opt)
        opt.features &= ~QStyleOptionButton.ButtonFeature.HasMenu
        return opt

    def paintEvent(self, _event):
        from PySide6.QtWidgets import QStyle, QStylePainter
        p = QStylePainter(self)
        paint_with_arrow(self, p, self._option(), lambda opt: p.drawControl(QStyle.ControlElement.CE_PushButton, opt))

    def sizeHint(self):
        """As wide as its text: without the room Qt keeps for the arrow it no longer draws."""
        from PySide6.QtWidgets import QStyle
        size = super().sizeHint()
        size.setWidth(size.width() - self.style().pixelMetric(QStyle.PixelMetric.PM_MenuButtonIndicator,
                                                               self._option(), self))
        return size


ARROW = "▾"
_SLOT = "\u2002"   # (an en space: where the ▾ was, about as wide)


def paint_with_arrow(button, painter, opt, draw):
    """Draws a menu button whose text ends in "  ▾" (MenuPushButton, the toolbar's Popup and Menu) with the ▾ as a
    small triangle of its own: some systems' fonts don't have the character (Android drew a box). draw(opt) draws the
    button; its text keeps the ▾, so its size, accessible name and tests are as before."""
    from PySide6.QtCore import QPointF
    from PySide6.QtGui import QPainter, QPalette, QPolygonF
    text = opt.text
    if not text.endswith(ARROW):
        draw(opt)
        return
    opt.text = text[:-1] + _SLOT
    draw(opt)
    fm = button.fontMetrics()
    shown, slot = fm.horizontalAdvance(opt.text), fm.horizontalAdvance(_SLOT)
    r = button.rect()
    left = r.x() + (r.width() - shown) / 2   # (the style centres the text)
    x = left + slot / 2 if button.isRightToLeft() else left + shown - slot / 2   # (right to left, it ends on the left)
    half = max(3.0, fm.height() * 0.17)
    y = r.center().y() + 1 - half / 2
    group = QPalette.ColorGroup.Active if button.isEnabled() else QPalette.ColorGroup.Disabled
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(opt.palette.color(group, QPalette.ColorRole.ButtonText))
    painter.drawPolygon(QPolygonF([QPointF(x - half, y), QPointF(x + half, y), QPointF(x, y + half)]))
    painter.restore()


def menu_indicator_shown(button):
    """Whether a style would draw its own arrow on a menu button (for the tests: none of Inkline's should)."""
    from PySide6.QtWidgets import QStyleOptionButton, QStyleOptionToolButton, QToolButton
    if isinstance(button, MenuPushButton):
        return bool(button._option().features & QStyleOptionButton.ButtonFeature.HasMenu)
    if isinstance(button, QToolButton):
        opt = QStyleOptionToolButton()
        button.initStyleOption(opt)
        if hasattr(button, "_strip"):
            button._strip(opt)
        return bool(opt.features & (QStyleOptionToolButton.ToolButtonFeature.HasMenu |
                                    QStyleOptionToolButton.ToolButtonFeature.MenuButtonPopup))
    return button.menu() is not None


class Check(QWidget):
    """A checkbox whose label wraps (a plain QCheckBox can't, and long labels would widen the sidebar).
    Clicking the label toggles it, as clicking 2.x's label did."""

    toggled = Signal(bool)

    def __init__(self, text, checked=False):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(theme.PAIR_GAP)
        self.box = QCheckBox()
        self.box.setChecked(checked)
        self.box.setAccessibleName(tr(text))
        self.box.setCursor(Qt.CursorShape.PointingHandCursor)
        self.text = label(text)
        self.text.setWordWrap(True)
        self.text.setCursor(Qt.CursorShape.PointingHandCursor)
        self.text.mousePressEvent = lambda _e: self.box.toggle() if self.box.isEnabled() else None
        lay.addWidget(self.box, 0, Qt.AlignmentFlag.AlignTop)
        lay.addWidget(self.text, 1)
        self.box.toggled.connect(self.toggled)

    def isChecked(self):
        return self.box.isChecked()

    def setChecked(self, on):
        self.box.setChecked(bool(on))


def check(text, checked=False):
    return Check(text, checked)   # Check's label translates it


def combo(options, current=None, key=None):
    """A list of (value, text); .value() gives the chosen value. With key (the setting it chooses), the entries in
    OPTION_TIPS get their longer wording as a tooltip."""
    c = QComboBox()
    c.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    c.setMinimumContentsLength(6)   # don't widen to the longest entry: the sidebar has a fixed width
    for value, text in options:
        c.addItem(tr(text), value)
        tip = OPTION_TIPS.get((key, value))
        if tip:
            c.setItemData(c.count() - 1, tr(tip), Qt.ItemDataRole.ToolTipRole)
    if current is not None:
        c.setCurrentIndex(max(0, c.findData(current)))
    c.value = lambda: c.currentData()
    c.set_value = lambda v: c.setCurrentIndex(max(0, c.findData(v)))
    return c


def line_edit(text="", placeholder="", max_length=None):
    e = QLineEdit(text)
    e.setMinimumWidth(60)
    e.setPlaceholderText(tr(placeholder))
    if max_length:
        e.setMaxLength(max_length)
    return e


class Section(QWidget):
    def __init__(self, title):
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(theme.HEADING_GAP)
        title = tr(title)
        heading = _role(QLabel(title.upper()), "legend")   # stylesheets can't uppercase, so the text is
        heading.setAccessibleName(title)
        outer.addWidget(heading)
        lay = QVBoxLayout()
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(theme.ROW_GAP)
        outer.addLayout(lay)
        self._lay = lay

    def add(self, *widgets):
        for w in widgets:
            self._lay.addWidget(w)
        return widgets[0] if len(widgets) == 1 else widgets


class OptionRow(QWidget):
    """A label (and optionally its live value) above a control."""

    def __init__(self, text, control, value_text=None):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(theme.LABEL_GAP)
        top = QHBoxLayout()
        top.setSpacing(theme.PAIR_GAP)
        self.label = label(text)
        self.label.setWordWrap(True)   # a long label (another language, half a Pair) wraps rather than widen the sidebar
        self.label.setBuddy(control)
        if not control.accessibleName():   # a screen reader names a list by its label, not its current entry
            control.setAccessibleName(self.label.text())
        top.addWidget(self.label, 1)
        self.value = label("", "value")
        top.addWidget(self.value)
        self.value.setVisible(value_text is not None)
        lay.addLayout(top)
        lay.addWidget(control)
        self.control = control
        if value_text is not None:
            self.value_text = value_text
            self.update_value()

    def update_value(self):
        if hasattr(self, "value_text"):
            self.value.setText(self.value_text(self.control))


def slider(lo, hi, value, step=1):
    s = QSlider(Qt.Orientation.Horizontal)
    s.setRange(lo, hi)
    s.setSingleStep(step)
    s.setPageStep(max(step, (hi - lo) // 10))
    s.setValue(value)
    return s


def slider_row(text, lo, hi, value, fmt=str):
    """An OptionRow with a slider whose live value is fmt(value)."""
    s = slider(lo, hi, value)
    row = OptionRow(text, s, lambda c: fmt(c.value()))
    s.valueChanged.connect(lambda _v: row.update_value())
    return row, s


class SubOptions(QFrame):
    def __init__(self):
        super().__init__()
        _role(self, "sub")
        self._lay = QVBoxLayout(self)
        # indented from the border on its leading side (the right, right to left: Qt mirrors a layout's items, not its margins)
        self._lay.setContentsMargins(*((0, 0, theme.SUB_INDENT, 0) if theme.is_rtl() else (theme.SUB_INDENT, 0, 0, 0)))
        self._lay.setSpacing(theme.ROW_GAP)

    def add(self, *widgets):
        for w in widgets:
            self._lay.addWidget(w)
        return widgets[0] if len(widgets) == 1 else widgets


class Pair(QWidget):
    def __init__(self, left, right):
        super().__init__()
        lay = QGridLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setHorizontalSpacing(theme.PAIR_GAP)
        lay.addWidget(left, 0, 0)
        lay.addWidget(right, 0, 1)
        lay.setColumnStretch(0, 1)
        lay.setColumnStretch(1, 1)


class Hint(QLabel):
    def __init__(self, text=""):
        super().__init__(tr(text))
        _role(self, "hint")
        self.setWordWrap(True)
        self.setTextFormat(Qt.TextFormat.PlainText)


def arrows():
    """The back and forward buttons' arrows: ‹ and ›, or › and ‹ right to left (Arabic, Hebrew), where back is on the
    right and points there (Qt mirrors the layout, not a button's text)."""
    return ("›", "‹") if theme.is_rtl() else ("‹", "›")


class Pager(QWidget):
    """‹ Page 3 of 14 ›. With one_line (the copy pager: "Copy 2 of 25 · Ava · Ages 4–6"), its text stays on one line:
    "Copy 2 of 25" becomes 2/25 first, then the parts after a " · " that don't fit are left off from the end (the level
    first, then the name), and what's
    left is cut short with … if even that doesn't fit; the whole text is then its tooltip."""
    prev = Signal()
    next = Signal()
    SEP = " · "

    def __init__(self, one_line=False):
        super().__init__()
        self.one_line, self._full = one_line, ""
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(theme.PAIR_GAP)
        back, forward = arrows()
        self.back = button(back)
        self.back.setAccessibleName(tr("Previous page"))
        self.forward = button(forward)
        self.forward.setAccessibleName(tr("Next page"))
        self.text = label("", "pager")
        self.text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if one_line:   # never wider than the room it's given: the text fits itself to it (_fit)
            from PySide6.QtWidgets import QSizePolicy
            self.text.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        else:
            self.text.setWordWrap(True)   # a long page name (or a longer language) wraps rather than widening the sidebar
        lay.addWidget(self.back)
        lay.addWidget(self.text, 1)
        lay.addWidget(self.forward)
        self.back.clicked.connect(self.prev)
        self.forward.clicked.connect(self.next)

    def set_text(self, text):
        self._full = text
        if self.one_line:
            self._fit()
        else:
            self.text.setText(text)

    def full_text(self):
        return self._full

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.one_line:
            self._fit()

    def _fit(self):
        from PySide6.QtCore import Qt as _Qt
        import re
        fm, room = self.text.fontMetrics(), max(0, self.text.width() - 2)
        parts = self._full.split(self.SEP)
        nums = re.findall(r"\d+", parts[0])
        if len(parts) > 1 and len(nums) == 2 and fm.horizontalAdvance(self.SEP.join(parts)) > room:
            parts[0] = f"{nums[0]}/{nums[1]}"   # "Copy 2 of 25" as 2/25 first: the name and level are what matter
        while len(parts) > 1 and fm.horizontalAdvance(self.SEP.join(parts)) > room:
            parts.pop()
        shown = fm.elidedText(self.SEP.join(parts), _Qt.TextElideMode.ElideRight, room)
        self.text.setText(shown)
        self.text.setToolTip(self._full if shown != self._full else "")
        self.text.setAccessibleName(self._full)
