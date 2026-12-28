"""Booklet → Worksheet pack → Preview…: the sheets Make would put in the booklet, drawn before anything changes, so a
teacher can see the week (or the term, week by week) first. New design draws them again with new seeds; the Make
button makes exactly the sheets shown (window._make_pack with the preview's seeds).

Laid out as File → Starter templates… is: a hint at the top, the pages as pictures drawn off the UI thread
(thumbs.Thumbnails) in a scrolling grid, a heading over each group (each week of a term), and the buttons at the
bottom right as File → Print queue… has them (Close, the other choice, then the main one)."""

from dataclasses import replace

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QDialog, QGridLayout, QHBoxLayout, QLabel, QScrollArea, QSizePolicy, QVBoxLayout,
                               QWidget)

from inkengine import book, pack, term
from inkengine.i18n import tr
from inkengine.page import pattern_name

from . import theme, thumbs
from .state import new_seed
from .widgets import Hint, button, label_as

PACK_THUMB = 140   # px: a sheet's long side in the preview
PACK_LOOK = thumbs.Look(h=PACK_THUMB, dpi=30, thicken=1.4, darken=1.6)


def sheets(s, seeds, weeks):
    """(the settings Make would give, its sheets as PageSpecs in order): the cover and answer pages left out."""
    made = replace(s, **term.plan(s, seeds, weeks))
    return made, [p for p in book.book_pages(made) if p.kind == "design"]


def week_heading(n, page):
    """A term's week heading: "Week 2: Space", or with spelling words, "Week 2: cat, hat, mat"."""
    what = page.opts.get("ws_words", "") if page.opts.get("ws_theme") == "custom" else \
        tr(pack.THEME_NAMES.get(page.opts.get("ws_theme"), ""))
    week = tr("Week {n}").format(n=n)
    text = tr("{name}: {what}").format(name=week, what=what) if what else week
    head = label_as(text.upper(), "legend")
    head.setAccessibleName(text)
    head.setWordWrap(True)
    return head


class SheetCard(QWidget):
    """One sheet: its picture, the day it's for and what it is."""

    def __init__(self, day, name, size):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setAccessibleName(tr("{name}: {what}").format(name=day, what=name))
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(theme.LABEL_GAP)
        self.picture = QLabel()
        self.picture.setObjectName("pageThumb")
        self.picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.picture.setFixedSize(size[0] + 2, size[1] + 2)   # the page and a 1 px line round it, before it's drawn
        lay.addWidget(self.picture)
        self.day = label_as(day)
        self.day.setObjectName("starterName")   # bold, as a starter template's name over its description
        bold = self.day.font()
        bold.setBold(True)   # also with the desktop's style, which has no stylesheet to make it bold
        self.day.setFont(bold)
        self.sheet = label_as(name, "hint")
        for w in (self.day, self.sheet):
            w.setWordWrap(True)
            w.setFixedWidth(size[0] + 2)
            lay.addWidget(w)
        lay.addStretch(1)

    def set_picture(self, img):
        self.picture.setPixmap(QPixmap.fromImage(img))


class PackPreview(QDialog):
    def __init__(self, window, weeks):
        super().__init__(window)
        self.window, self.weeks = window, weeks
        self.setWindowTitle(tr("Worksheet pack"))
        self.setObjectName("packPreview")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(theme.PAD_X, theme.PAD_X, theme.PAD_X, theme.PAD_X)
        what = Hint()
        what.setText(window.sidebar.pack_hint.text())   # what's in it, as the Worksheet pack fold says (translated)
        lay.addWidget(what)
        lay.addWidget(Hint("It replaces the design and the booklet's pages. Your photos, class names and paper stay "
                           "as they are, and Undo takes it back."))
        self.scroll = QScrollArea()
        self.scroll.setObjectName("sidebarScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        lay.addWidget(self.scroll, 1)
        row = QHBoxLayout()
        row.setSpacing(theme.PAIR_GAP)
        row.addStretch(1)
        close = button("Close")
        close.clicked.connect(self.reject)
        self.again_btn = button("New design", tip="Draw every sheet again, with new puzzles and pictures")
        self.again_btn.clicked.connect(self.redraw)
        self.make_btn = button("", "primary")
        self.make_btn.setText(window.sidebar.pack_btn.text())   # "Make 4 weeks of worksheets", already translated
        self.make_btn.setDefault(True)
        self.make_btn.clicked.connect(self.make)
        for b in (close, self.again_btn):
            b.setAutoDefault(False)
        for b in (close, self.again_btn, self.make_btn):
            row.addWidget(b)
        lay.addLayout(row)
        self.thumbs = thumbs.Thumbnails(PACK_LOOK)
        self.thumbs.ready.connect(self._ready)
        self.finished.connect(lambda _r: self.thumbs.cancel())
        self.cards, self.groups, self._keys, self._columns = [], [], {}, 0
        self.resize(780, 400 if weeks == 1 else 640)
        self.redraw()
        self.make_btn.setFocus()

    def redraw(self):
        """New seeds, and the sheets they make, as pictures (each drawn when it's ready)."""
        s = self.window.state.settings
        self.seeds = [new_seed() for _ in range(term.pages_needed(s, self.weeks))]
        self.made, pages = sheets(s, self.seeds, self.weeks)
        from inkengine.pack import day_names
        days = day_names()
        size = thumbs.thumb_size(self.made, PACK_THUMB)
        self.cards, self.groups, self._keys = [], [], {}
        for i, page in enumerate(pages):
            if i % 5 == 0:
                self.groups.append((week_heading(i // 5 + 1, page) if self.weeks > 1 else None, []))
            card = SheetCard(tr(days[i % 5]), tr(pattern_name(page.gen, self.made, page.opts)), size)
            self.groups[-1][1].append(card)
            self.cards.append(card)
            self._keys.setdefault(thumbs.key(self.made, page), []).append(card)
        self._columns = 0
        self._place()
        self.thumbs.request(self.made, pages)

    def columns(self):
        w = self.scroll.viewport().width() or self.width() - 2 * theme.PAD_X
        card = thumbs.thumb_size(self.made, PACK_THUMB)[0] + 2 + theme.PAIR_GAP
        return max(1, min(5, (w + theme.PAIR_GAP) // card))

    def _place(self):
        """Each week's five sheets in order, as many to a row as fit (five on a desktop, two on a phone)."""
        n = self._columns = self.columns()
        body = QWidget()
        outer = QVBoxLayout(body)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(theme.SECTION_GAP)
        for head, cards in self.groups:
            if head is not None:
                outer.addWidget(head)
            grid_w = QWidget()
            grid = QGridLayout(grid_w)
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setSpacing(theme.PAIR_GAP)
            for i, c in enumerate(cards):
                grid.addWidget(c, i // n, i % n, Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
            grid.setColumnStretch(n, 1)
            outer.addWidget(grid_w)
        outer.addStretch(1)
        old = self.scroll.takeWidget()   # the cards move into the new grids first; the old body goes, empty
        self.scroll.setWidget(body)
        if old is not None:
            old.deleteLater()

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        if self.cards and self.columns() != self._columns:
            self._place()

    def _ready(self, k):
        img = self.thumbs.get(k)
        for card in self._keys.get(k, []) if img is not None else []:
            card.set_picture(img)

    def make(self):
        """Make the sheets shown: the same seeds, one undo step, as the Make button would."""
        self.window._make_pack(None, self.weeks, self.seeds)
        self.accept()
