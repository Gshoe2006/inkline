"""Print → Copies and names → Names and levels…: the class list as a table, a row for each child with their name and
their own age level, so each child's copy (or booklet) is made at their level. The Names field stays what's printed:
the table reads its text and writes it back ("Ava (4-6), Ben, Cara (10+)"), so typing a level there does the same.
Laid out as Export template is: a hint, the rows, and the buttons at the bottom right."""

import re

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (QDialog, QGridLayout, QHBoxLayout, QScrollArea, QStyle, QStyleOptionComboBox,
                               QVBoxLayout, QWidget)

from inkengine import ages
from inkengine.i18n import tr
from inkengine.listsep import COMMAS, SEMICOLONS

from . import theme
from .classset import LEVELS, MAX_COPIES, class_text, parse_class
from .widgets import Hint, button, combo, label, line_edit

LEVEL_CHOICES = [("", "Page's level")] + [(lv, ages.AGES[lv]) for lv in LEVELS]
MAX_NAME = 40   # one child's name


def fit_longest(c):
    """A Level list at least as wide as its longest entry ("Page's level", "Livello della pagina") in the font it has:
    never shown cut short, in any language (as layout.fit_first_entries does for a popup's lists)."""
    c.ensurePolished()
    opt = QStyleOptionComboBox()
    c.initStyleOption(opt)
    fm = c.fontMetrics()
    widest = max(fm.horizontalAdvance(c.itemText(i)) for i in range(c.count()))
    text = QSize(widest + 4, fm.height())   # Qt elides a pixel or two early
    c.setMinimumWidth(c.style().sizeFromContents(QStyle.ContentsType.CT_ComboBox, opt, text, c).width())


def clean_name(text):
    """A name as the Names field can hold it: no separators (they'd split it in two), spaces as one."""
    return " ".join(re.sub(rf"[{COMMAS}{SEMICOLONS}\n\r\t]", " ", text or "").split())[:MAX_NAME]


class ClassLevelsDialog(QDialog):
    def __init__(self, parent, text=""):
        super().__init__(parent)
        self.setWindowTitle(tr("Names and levels"))
        self.setObjectName("classLevels")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(theme.PAD_X, theme.PAD_X, theme.PAD_X, theme.PAD_X)
        lay.setSpacing(theme.SECTION_GAP)
        lay.addWidget(Hint("Each child's copy is made at their level. “Page's level” uses the page's own Age and "
                           "Complexity."))
        self.scroll = QScrollArea()
        self.scroll.setObjectName("sidebarScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        body = QWidget()
        self.grid = QGridLayout(body)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setHorizontalSpacing(theme.PAIR_GAP)
        self.grid.setVerticalSpacing(theme.ROW_GAP)
        self.grid.addWidget(label("Name"), 0, 0)
        self.grid.addWidget(label("Level"), 0, 1)
        self.grid.setColumnStretch(0, 3)
        self.grid.setColumnStretch(1, 2)
        self.scroll.setWidget(body)
        lay.addWidget(self.scroll, 1)
        self.add_btn = button("Add a name", "mini")
        self.add_btn.setAutoDefault(False)
        self.add_btn.clicked.connect(lambda: self.add_row(focus=True))
        tools = QHBoxLayout()
        tools.addWidget(self.add_btn)
        tools.addStretch(1)
        lay.addLayout(tools)
        row = QHBoxLayout()
        row.setSpacing(theme.PAIR_GAP)
        row.addStretch(1)
        cancel = button("Cancel")
        cancel.setAutoDefault(False)
        cancel.clicked.connect(self.reject)
        self.ok = button("Use these names", "primary")
        self.ok.setDefault(True)
        self.ok.clicked.connect(self.accept)
        row.addWidget(cancel)
        row.addWidget(self.ok)
        lay.addLayout(row)
        self.rows = []   # (name field, level list, Remove button)
        for name, level in parse_class(text, None):
            self.add_row(name, level)
        if not self.rows:
            self.add_row()
        self.setMinimumWidth(460)
        self._fit_width()
        self.resize(max(500, self.minimumWidth()), 520)
        self.rows[0][0].setFocus()

    def add_row(self, name="", level="", focus=False):
        n = len(self.rows) + 1
        field = line_edit(clean_name(name), placeholder="Name", max_length=MAX_NAME)
        field.setAccessibleName(tr("Name {n}").format(n=n))
        field.returnPressed.connect(lambda f=field: self._enter(f))
        level_list = combo(LEVEL_CHOICES, level)
        level_list.setAccessibleName(tr("Level for name {n}").format(n=n))
        fit_longest(level_list)
        remove = button("Remove", "mini", "Take this name off the list")
        remove.setAutoDefault(False)
        remove.clicked.connect(lambda _c=False, f=field: self.remove_row(f))
        self.rows.append((field, level_list, remove))
        self._place()
        if focus:
            field.setFocus()
            self.scroll.ensureWidgetVisible(field)
        return field

    def _enter(self, field):
        """Enter in the last name adds a row for the next child; in another, it goes down to the next name."""
        fields = [r[0] for r in self.rows]
        i = fields.index(field)
        if i + 1 < len(fields):
            fields[i + 1].setFocus()
        elif field.text().strip():
            self.add_row(focus=True)

    def remove_row(self, field):
        for r in self.rows:
            if r[0] is field:
                self.rows.remove(r)
                for w in r:
                    self.grid.removeWidget(w)
                    w.deleteLater()
                break
        if not self.rows:
            self.add_row(focus=True)
        self._place()

    def _place(self):
        self.add_btn.setEnabled(len(self.rows) < MAX_COPIES)   # Print and Save PDF make at most this many
        for i, (field, level_list, remove) in enumerate(self.rows, 1):
            self.grid.addWidget(field, i, 0)
            self.grid.addWidget(level_list, i, 1)
            self.grid.addWidget(remove, i, 2)
            field.setAccessibleName(tr("Name {n}").format(n=i))
            level_list.setAccessibleName(tr("Level for name {n}").format(n=i))
        for r in range(self.grid.rowCount()):
            self.grid.setRowStretch(r, 0)
        self.grid.setRowStretch(len(self.rows) + 1, 1)   # the rows sit at the top

    def _fit_width(self):
        """Wide enough for a row (a name, the Level list's longest entry, Remove) beside the scroll bar: a language
        with a long "Page's level" widens the dialog rather than cutting it short."""
        self.layout().activate()
        body = self.scroll.widget()
        body.layout().activate()
        bar = self.style().pixelMetric(QStyle.PixelMetric.PM_ScrollBarExtent)
        self.scroll.setMinimumWidth(body.minimumSizeHint().width() + bar + 2 * self.scroll.frameWidth())
        self.setMinimumWidth(max(460, self.minimumSizeHint().width()))

    def class_rows(self):
        """[(name, level)] for every row with a name."""
        return [(clean_name(f.text()), c.value() or "") for f, c, _r in self.rows if clean_name(f.text())]

    def text(self):
        """The Names field's text for the table: "Ava (4-6), Ben, Cara (10+)"."""
        return class_text(self.class_rows())


# --- Copies and names → Import names…: a class list from a spreadsheet or text file (roster.py) ------------------
class ImportNamesDialog(QDialog):
    """The names found in a class list file, before they go into the Names field: which column holds the names
    (and the surnames, if any), how each child is written, and the names that gives. Laid out as Export template is:
    a hint, labelled rows, then what they make, and the buttons at the bottom right, as Names and levels has them."""

    def __init__(self, parent, rows, file_name, typed=0):
        from PySide6.QtWidgets import QListWidget
        from . import roster
        from .widgets import OptionRow
        super().__init__(parent)
        self.rows = rows
        self.header, name_col, surname_col, self.fallback = roster.columns(rows)
        self.setWindowTitle(tr("Import names"))
        self.setObjectName("importNames")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(theme.PAD_X, theme.PAD_X, theme.PAD_X, theme.PAD_X)
        lay.setSpacing(theme.SECTION_GAP)
        intro = Hint()
        intro.setText(tr("The names in {file}. If the wrong column was chosen, choose another. Only the names go into "
                         "Names; nothing leaves your computer.").format(file=file_name))
        lay.addWidget(intro)
        if typed:   # what's typed in Names now goes: say so before it does
            replaces = Hint()
            replaces.setText(tr("They replace the 1 name typed in Names now.") if typed == 1 else
                             tr("They replace the {n} names typed in Names now.").format(n=typed))
            lay.addWidget(replaces)
        heads = roster.column_names(rows, self.header)
        self.names_col = combo([])
        self.surnames_col = combo([("", "None")])
        for j, head in enumerate(heads):   # the file's own headers: shown as they are, never translated
            self.names_col.addItem(head, j)
            self.surnames_col.addItem(head, j)
        self.names_col.set_value(name_col)
        self.surnames_col.set_value("" if surname_col is None else surname_col)
        self.style = combo(list(roster.STYLE_NAMES.items()), "first")
        lay.addWidget(OptionRow("Names", self.names_col))
        lay.addWidget(OptionRow("Surnames (optional)", self.surnames_col))
        lay.addWidget(OptionRow("Write each child as", self.style))
        self.found = QListWidget()
        self.found.setObjectName("importNamesFound")
        self.found.setAccessibleName(tr("Names found"))
        self.found.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        lay.addWidget(self.found, 1)
        self.count = Hint()
        lay.addWidget(self.count)
        row = QHBoxLayout()
        row.setSpacing(theme.PAIR_GAP)
        row.addStretch(1)
        cancel = button("Cancel")
        cancel.setAutoDefault(False)
        cancel.clicked.connect(self.reject)
        self.ok = button("Use these names", "primary")
        self.ok.setDefault(True)
        self.ok.clicked.connect(self.accept)
        row.addWidget(cancel)
        row.addWidget(self.ok)
        lay.addLayout(row)
        self.names_col.currentIndexChanged.connect(lambda _i: self._chosen(True))
        self.surnames_col.currentIndexChanged.connect(lambda _i: self._chosen(False))
        self.style.currentIndexChanged.connect(lambda _i: self.refresh())
        self.names = []
        self.refresh()
        self.setMinimumWidth(460)
        self.resize(500, 560)
        self.ok.setFocus()

    def _chosen(self, names_column):
        if names_column:
            self.fallback = None   # a column chosen by hand: its own names only
        self.refresh()

    def refresh(self):
        from . import roster
        sur = self.surnames_col.value()
        kids = roster.children(self.rows, self.header, self.names_col.value(), None if sur == "" else sur,
                               self.fallback)
        every = roster.names(kids, self.style.value())
        self.names = every[:MAX_COPIES]
        self.found.clear()
        self.found.addItems(self.names)
        n = len(every)
        self.count.setText(tr("No names in this column. Choose another.") if not n else
                           tr("{n} names. Only the first {most} are used: a class set makes at most {most} copies.")
                           .format(n=n, most=MAX_COPIES) if n > MAX_COPIES else
                           tr("1 name.") if n == 1 else tr("{n} names.").format(n=n))
        self.ok.setEnabled(bool(self.names))

    def text(self):
        """The Names field's text for the names shown."""
        from . import roster
        return roster.names_text(self.names)
