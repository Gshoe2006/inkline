"""Help → User guide (F1): Inkline's guide, short pages in Markdown under inkapp/help/<language>/, read offline.

The pages are in inkapp/help/en/, and translated under inkapp/help/<code>/ with the same file names; a page not
translated yet is shown in English. A page's title is its first "# " heading. Links between pages are relative
("printing.md"); a link to a web page opens in the browser.

The guide is a window beside Inkline's (as Edit → History is), so a page can be followed while working: the
contents on the left (above the page in one column, on a phone), the page on the right, a search box that keeps
the pages with the words typed, and Back and Forward. F1 opens the page about the rail's page shown (CONTEXT).
"""

import os
import re

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QKeySequence, QShortcut, QTextDocument
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QListWidget, QListWidgetItem, QSplitter, QTextBrowser, QVBoxLayout,
                               QWidget)

from inkengine import i18n
from inkengine.i18n import tr

from . import theme
from .widgets import Hint, button, line_edit

HELP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "help")
# the contents, in order (each is <name>.md)
PAGES = ["index", "getting-started", "patterns", "photos", "booklets-and-worksheet-packs", "class-sets-and-copies",
         "posters", "printing", "projects-and-presets", "touch-screens-and-tablets", "keyboard-and-accessibility",
         "languages-and-translations", "troubleshooting"]
# F1 on each of the rail's pages opens the guide here
CONTEXT = {"make": "patterns", "photo": "photos", "booklet": "booklets-and-worksheet-packs", "poster": "posters",
           "print": "printing"}
CONTENTS_WIDTH = 220   # px: the contents list beside the page
ONE_COLUMN_CONTENTS = 0.3   # in one column (a phone), the share of the height the contents get, above the page


def page_path(page, lang=None):
    """The page's file in the language (Inkline's, unless given), or the English one; None if there's neither."""
    for code in dict.fromkeys((lang or i18n.LANG, "en")):
        path = os.path.join(HELP, code, f"{page}.md")
        if os.path.isfile(path):
            return path
    return None


def page_text(page, lang=None):
    path = page_path(page, lang)
    if path is None:
        return ""
    with open(path, encoding="utf-8") as f:
        return f.read()


def title(text, page=""):
    """A page's title: its first "# " heading (or its file name, if it has none)."""
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return page


def links(text):
    """Every link target in a page's Markdown, as written."""
    return re.findall(r"\]\(([^)\s]+)\)", text)


def resolve(href):
    """(page, anchor) for a link to another page of the guide, or None for a web link (or a page that isn't one)."""
    url = QUrl(href)
    if url.scheme() in ("http", "https", "mailto"):
        return None
    name = os.path.basename(url.path())
    page = name[:-3] if name.endswith(".md") else name
    if not page and url.fragment():
        return "", url.fragment()   # an anchor on the page shown
    return (page, url.fragment()) if page in PAGES else None


def _plain(text):
    from .layout import _plain as plain   # lower case without accents, as All patterns searches
    return plain(text)


def search(query, lang=None):
    """The pages whose text has every word of the query (in the language shown, or in English), in contents order."""
    words = _plain(query).split()
    if not words:
        return list(PAGES)
    found = []
    for page in PAGES:
        texts = {page_text(page, lang), page_text(page, "en")}
        hay = " ".join(_plain(t) for t in texts)
        if all(w in hay for w in words):
            found.append(page)
    return found


PARA_GAP = 8          # px: under each paragraph, list item and heading (Markdown alone leaves none)
HEADING_GAP = 10      # px: more above a heading, so a page reads in parts
LINE_HEIGHT = 125     # %: lines a little apart, for reading more than a few lines


def spaced(doc):
    """Room between a page's paragraphs and lines, which setMarkdown leaves tight."""
    from PySide6.QtGui import QTextBlockFormat, QTextCursor
    block = doc.begin()
    while block.isValid():
        fmt = QTextBlockFormat(block.blockFormat())
        heading = fmt.headingLevel() > 0
        fmt.setBottomMargin(PARA_GAP // 2 if block.textList() is not None else PARA_GAP)
        if heading and block != doc.begin():
            fmt.setTopMargin(HEADING_GAP)
        fmt.setLineHeight(LINE_HEIGHT, QTextBlockFormat.LineHeightTypes.ProportionalHeight.value)
        cursor = QTextCursor(block)
        cursor.setBlockFormat(fmt)
        block = block.next()


def key_tip(with_key, name, standard):
    """A button's tooltip with its shortcut as this computer writes it ("Back (Alt+←)"; on a Mac, "Back (⌘[)"):
    Back and Forward are the system's own keys, not the same everywhere."""
    keys = QKeySequence.keyBindings(standard)
    if not keys:
        return name
    key = keys[0].toString(QKeySequence.SequenceFormat.NativeText)
    # arrows as the guide pages and Keyboard shortcuts write them, not the key's English name
    key = key.replace("Left", "←").replace("Right", "→")
    return with_key.format(key=key)


class GuideDialog(QDialog):
    """The guide's window: open_page(page) opens a page; Back and Forward go through the pages opened."""

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.setWindowTitle(tr("Inkline user guide"))
        self.setObjectName("guide")
        self._back, self._forward, self.page = [], [], None
        outer = QVBoxLayout(self)
        outer.setContentsMargins(theme.PAD_X, theme.PAD_X, theme.PAD_X, theme.PAD_X)
        outer.setSpacing(theme.SECTION_GAP)

        top = QHBoxLayout()
        top.setSpacing(theme.PAIR_GAP)
        # ‹ and ›, as the pager's buttons, named for a screen reader
        self.back_btn = button("‹", tip=key_tip(tr("Back ({key})"), tr("Back"), QKeySequence.StandardKey.Back))
        self.back_btn.setAccessibleName(tr("Back"))
        self.forward_btn = button("›", tip=key_tip(tr("Forward ({key})"), tr("Forward"), QKeySequence.StandardKey.Forward))
        self.forward_btn.setAccessibleName(tr("Forward"))
        for b in (self.back_btn, self.forward_btn):
            b.setAutoDefault(False)
        self.back_btn.clicked.connect(self.go_back)
        self.forward_btn.clicked.connect(self.go_forward)
        self.search = line_edit(placeholder="Search the guide, e.g. margins, names, booklet")
        self.search.setAccessibleName(tr("Search the guide"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter)
        self.search.returnPressed.connect(self._open_first)
        top.addWidget(self.back_btn)
        top.addWidget(self.forward_btn)
        top.addWidget(self.search, 1)
        outer.addLayout(top)

        self.split = QSplitter(Qt.Orientation.Horizontal)
        self.split.setChildrenCollapsible(False)
        left = QWidget()
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 0, 0)
        lv.setSpacing(theme.PAIR_GAP)
        self.contents = QListWidget()
        self.contents.setObjectName("helpContents")
        self.contents.setAccessibleName(tr("Contents"))
        self.contents.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.contents.setWordWrap(True)
        for page in PAGES:
            item = QListWidgetItem(title(page_text(page), page))
            item.setData(Qt.ItemDataRole.UserRole, page)
            self.contents.addItem(item)
        self.contents.currentItemChanged.connect(self._picked)
        lv.addWidget(self.contents, 1)
        # nothing found: the list goes and this says so in its place, at the top under the search box (as All patterns)
        self.empty = Hint("No page matches. Try another word.")
        self.empty.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.empty.hide()
        lv.addWidget(self.empty, 1)
        self.view = QTextBrowser()
        self.view.setObjectName("helpPage")
        self.view.setAccessibleName(tr("Guide page"))
        self.view.setOpenLinks(False)   # links are followed here: another page, or the browser for a web page
        self.view.anchorClicked.connect(self._link)
        self.split.addWidget(left)
        self.split.addWidget(self.view)
        self.split.setStretchFactor(1, 1)
        outer.addWidget(self.split, 1)

        row = QHBoxLayout()
        row.addStretch(1)
        close = button("Close", "primary")
        close.setAutoDefault(False)   # Enter in the search box opens a page; it doesn't close the guide
        close.clicked.connect(self.close)
        row.addWidget(close)
        outer.addLayout(row)

        for keys, fn in ((QKeySequence.StandardKey.Back, self.go_back), (QKeySequence.StandardKey.Forward, self.go_forward),
                         (QKeySequence.StandardKey.Find, self.search.setFocus)):
            QShortcut(keys, self).activated.connect(fn)
        self.one_column = None
        self.set_one_column(False)

    # --- what's shown ---------------------------------------------------------------------------------
    def open_page(self, page="index", anchor="", record=True):
        """Show a page of the guide (and the window, raised)."""
        page = page if page in PAGES else "index"
        if record and self.page is not None and page != self.page:
            self._back.append(self.page)
            self._forward.clear()
        if page != self.page:
            self.page = page
            self.view.setMarkdown(page_text(page))
            spaced(self.view.document())
            self.view.verticalScrollBar().setValue(0)
            self._mark(page)
            self._find_words()
        if anchor:
            self.view.scrollToAnchor(anchor)
        self._buttons()
        super().show()
        self.raise_()
        self.activateWindow()

    def set_one_column(self, on):
        """On a phone: the contents above the page, filling the window (the window's own size); else beside it, at
        the guide's own size. The window calls it as touch or its width changes, with the guide open or not."""
        on = bool(on)
        if on:
            self.split.setOrientation(Qt.Orientation.Vertical)
            self.split.widget(0).setMaximumWidth(16777215)
            self.setGeometry(self.window.geometry())
            h = self.window.height()
            self.split.setSizes([int(h * ONE_COLUMN_CONTENTS), int(h * (1 - ONE_COLUMN_CONTENTS))])
        elif self.one_column is not False:   # built, or back from one column: beside the page, at its own size
            self.split.setOrientation(Qt.Orientation.Horizontal)
            self.split.widget(0).setMaximumWidth(CONTENTS_WIDTH * 2)
            self.resize(820, 620)
            self.split.setSizes([CONTENTS_WIDTH, 600])
        self.one_column = on

    def _mark(self, page):
        for i in range(self.contents.count()):
            item = self.contents.item(i)
            if item.data(Qt.ItemDataRole.UserRole) == page:
                self.contents.blockSignals(True)
                self.contents.setCurrentItem(item)
                self.contents.blockSignals(False)

    def _buttons(self):
        self.back_btn.setEnabled(bool(self._back))
        self.forward_btn.setEnabled(bool(self._forward))

    # --- moving round ---------------------------------------------------------------------------------
    def go_back(self):
        if self._back:
            self._forward.append(self.page)
            self.open_page(self._back.pop(), record=False)

    def go_forward(self):
        if self._forward:
            self._back.append(self.page)
            self.open_page(self._forward.pop(), record=False)

    def _picked(self, item, _old=None):
        if item is not None:
            self.open_page(item.data(Qt.ItemDataRole.UserRole))

    def _link(self, url):
        target = resolve(url.toString())
        if target is None:
            if url.scheme() in ("http", "https", "mailto"):
                QDesktopServices.openUrl(url)
            return
        page, anchor = target
        self.open_page(page or self.page, anchor)

    # --- searching ------------------------------------------------------------------------------------
    def filter(self, query):
        """Keep the pages that have the words typed; the page shown marks the first of them."""
        found = set(search(query))
        for i in range(self.contents.count()):
            item = self.contents.item(i)
            item.setHidden(item.data(Qt.ItemDataRole.UserRole) not in found)
        self.contents.setVisible(bool(found))
        self.empty.setVisible(not found)
        self._find_words()
        return [p for p in PAGES if p in found]

    def _open_first(self):
        shown = [self.contents.item(i) for i in range(self.contents.count()) if not self.contents.item(i).isHidden()]
        if shown:
            self.open_page(shown[0].data(Qt.ItemDataRole.UserRole))
            self.view.setFocus()

    def _find_words(self):
        """Select the first place the search's first word is on the page shown, and scroll to it."""
        words = self.search.text().split()
        cursor = self.view.textCursor()
        cursor.clearSelection()
        cursor.movePosition(cursor.MoveOperation.Start)
        self.view.setTextCursor(cursor)
        if words:
            self.view.find(words[0], QTextDocument.FindFlag(0))
