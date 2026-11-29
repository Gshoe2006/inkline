"""File → Export template… (and Presets → Share…): a name and a short description for the template, and what a
template leaves out, before the file is chosen. Laid out as Edit → Settings is: labelled rows, a hint, and the
buttons at the bottom right.

File → Starter templates…: the templates that come with Inkline, as cards with a picture of their first page and a
search box, laid out as All patterns is."""

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QScrollArea, QSizePolicy,
                               QToolButton, QVBoxLayout, QWidget)

from inkengine.i18n import tr

from . import template, theme
from .widgets import Hint, OptionRow, button, label_as, line_edit


class ExportDialog(QDialog):
    def __init__(self, parent, name=""):
        super().__init__(parent)
        self.setWindowTitle(tr("Export template"))
        self.setObjectName("exportTemplate")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(theme.PAD_X, theme.PAD_X, theme.PAD_X, theme.PAD_X)
        lay.setSpacing(theme.SECTION_GAP)
        lay.addWidget(Hint("A template is a starting point to share: the design, and a booklet's pages. It leaves out "
                           "your photos, class names, names typed on name pages and the paper size. A project keeps "
                           "everything, for you."))
        self.name = line_edit(name, max_length=template.MAX_NAME)
        lay.addWidget(OptionRow("Name", self.name))
        self.description = line_edit(placeholder="e.g. A week of spelling for Year 2", max_length=template.MAX_DESCRIPTION)
        lay.addWidget(OptionRow("Description (optional)", self.description))
        row = QHBoxLayout()
        row.setSpacing(theme.PAIR_GAP)
        row.addStretch(1)
        cancel = button("Cancel")
        cancel.setAutoDefault(False)
        cancel.clicked.connect(self.reject)
        self.ok = button("Export…", "primary")
        self.ok.setDefault(True)
        self.ok.clicked.connect(self.accept)
        row.addWidget(cancel)
        row.addWidget(self.ok)
        lay.addLayout(row)
        self.name.textChanged.connect(lambda t: self.ok.setEnabled(bool(t.strip())))
        self.ok.setEnabled(bool(name.strip()))
        self.setMinimumWidth(420)
        self.name.setFocus()
        self.name.selectAll()

    def values(self):
        return self.name.text().strip(), self.description.text().strip()


# --- File → Starter templates…: ready-made templates to start from, as pictures ---------------------------------
STARTER_COLUMNS_FROM = 560   # px: the dialog's width from which the starters sit two to a row (one on a phone)
STARTER_THUMB = 96           # px: a starter's first page, its long side


class StarterCard(QToolButton):
    """A starter template as a card: its first page as a picture, its name and its one-line description. Styled as
    the gallery's pictures are (galleryItem), and as the page list's pictures, on white paper with a line round it
    (pageThumb)."""

    def __init__(self, starter):
        super().__init__()
        self.setObjectName("galleryItem")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(starter.name)
        self.setAccessibleDescription(starter.description)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(theme.PAIR_GAP, theme.PAIR_GAP, theme.PAIR_GAP, theme.PAIR_GAP)
        lay.setSpacing(theme.ROW_GAP)
        self.picture = QLabel()
        self.picture.setObjectName("pageThumb")
        self.picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.picture, 0, Qt.AlignmentFlag.AlignTop)
        words = QVBoxLayout()
        words.setSpacing(theme.LABEL_GAP)
        self.name = label_as(starter.name)
        self.name.setObjectName("starterName")
        bold = self.name.font()
        bold.setBold(True)   # also with the desktop's style, which has no stylesheet to make it bold
        self.name.setFont(bold)
        self.name.setWordWrap(True)
        self.description = label_as(starter.description, "hint")
        self.description.setWordWrap(True)
        words.addWidget(self.name)
        words.addWidget(self.description)
        words.addStretch(1)
        lay.addLayout(words, 1)
        for w in (self.picture, self.name, self.description):   # a click anywhere on the card is the card's
            w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.starter = starter

    def set_page_size(self, w, h):
        """The picture's slot: the first page's shape, before it's drawn (a 1 px line round it)."""
        self.picture.setFixedSize(w + 2, h + 2)
        self._fit()

    def set_picture(self, img):
        self.picture.setPixmap(QPixmap.fromImage(img))

    def _fit(self):
        lay = self.layout()
        lay.activate()
        self.setFixedHeight(max(theme.TOUCH_TARGET, lay.totalHeightForWidth(max(self.width(), 240))
                                if lay.hasHeightForWidth() else lay.sizeHint().height()))

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        self._fit()

    def changeEvent(self, ev):
        super().changeEvent(ev)
        if ev.type() in (QEvent.Type.StyleChange, QEvent.Type.FontChange):
            self._fit()


class StartersDialog(QDialog):
    """Every starter template as a card, with a search box, as All patterns shows the patterns: choosing one calls
    chosen(starter) and closes it. The first pages are drawn off the UI thread (thumbs.Thumbnails), on the paper in
    use now, and come in as they're ready."""

    def __init__(self, parent, current, chosen):
        from inkengine import i18n
        from . import starters, thumbs
        from .layout import ArrowKeys
        super().__init__(parent)
        self.setWindowTitle(tr("Starter templates"))
        self.setObjectName("starterTemplates")
        lay = QVBoxLayout(self)   # spaced like All patterns (the layout's own spacing)
        lay.setContentsMargins(theme.PAD_X, theme.PAD_X, theme.PAD_X, theme.PAD_X)
        lay.addWidget(Hint("It replaces the design and the booklet's pages. Your photos, class names and paper stay "
                           "as they are, and Undo takes it back."))
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Search starter templates, e.g. spelling, puzzles, calendar"))
        self.search.setAccessibleName(tr("Search starter templates"))
        self.search.setClearButtonEnabled(True)
        lay.addWidget(self.search)
        self.scroll = QScrollArea()
        self.scroll.setObjectName("sidebarScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        body = QWidget()
        outer = QVBoxLayout(body)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(theme.SECTION_GAP)
        grid_w = QWidget()
        self.grid = QGridLayout(grid_w)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(theme.PAIR_GAP)
        outer.addWidget(grid_w)
        self.empty = Hint("No starter template matches. Try another word.")
        self.empty.hide()
        outer.addWidget(self.empty)   # at the top, under the search box, where the cards were
        outer.addStretch(1)
        self.scroll.setWidget(body)
        lay.addWidget(self.scroll, 1)
        close = button("Close")
        close.setAutoDefault(False)
        close.clicked.connect(self.reject)
        lay.addWidget(close, 0, Qt.AlignmentFlag.AlignRight)

        self.cards, self._keys, self._columns, self._hidden = [], {}, 0, set()
        self.thumbs = thumbs.Thumbnails(thumbs.Look(h=STARTER_THUMB, dpi=20, thicken=1.6, darken=1.6))
        self.thumbs.ready.connect(self._ready)
        pages = []
        for st in starters.load_all():
            card = StarterCard(st)
            card.clicked.connect(lambda _c=False, st=st: (chosen(st), self.accept()))
            s, page = starters.first_page(template.apply(current, st.template))
            card.set_page_size(*thumbs.thumb_size(s, STARTER_THUMB))
            k = ("starter", st.key, i18n.LANG, s.paper, s.orient, s.margin)
            self._keys[k] = card
            pages.append((k, s, page))
            self.cards.append(card)
        self._place()
        # the keyboard, as in All patterns: Down from the search box into the cards, arrows between them, Enter to
        # choose; Enter in the search box chooses the first match
        self.keys = ArrowKeys(self, self.cards, above=self.search, scroll=self.scroll)
        self.search.returnPressed.connect(lambda: self.keys.first() and self.keys.first().click())
        self.search.textChanged.connect(self.filter)
        self.finished.connect(lambda _r: self.thumbs.cancel())
        self.resize(640, 640)
        self.search.setFocus()
        self.thumbs.request_pages(pages)

    def columns(self):
        return 2 if self.width() >= STARTER_COLUMNS_FROM else 1

    def _place(self):
        """The cards shown, in order, two to a row (one in a narrow window: a phone)."""
        n = self.columns()
        for c in self.cards:
            self.grid.removeWidget(c)
        shown = [c for c in self.cards if c not in self._hidden]
        for i, c in enumerate(shown):
            self.grid.addWidget(c, i // n, i % n)
        for col in range(2):
            self.grid.setColumnStretch(col, 1 if col < n else 0)
        self._columns = n

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        if self.columns() != self._columns:
            self._place()

    def filter(self, query):
        """Show the starters whose name or description (in this language or in English) has the words typed."""
        from . import starters
        from .layout import _plain
        q = _plain(query.strip())
        shown = 0
        for c in self.cards:
            key = c.starter.key
            texts = (starters.STARTER_NAMES[key], starters.STARTER_DESCRIPTIONS[key])
            ok = not q or any(q in _plain(t) or q in _plain(tr(t)) for t in texts)
            c.setHidden(not ok)
            (self._hidden.discard if ok else self._hidden.add)(c)
            shown += ok
        self._place()
        self.empty.setVisible(shown == 0)
        return shown

    def _ready(self, k):
        card, img = self._keys.get(k), self.thumbs.get(k)
        if card is not None and img is not None:
            card.set_picture(img)
