"""File → Export template… (and Presets → Share…): a name and a short description for the template, and what a
template leaves out, before the file is chosen. File → Share in the gallery…: the same, with what the gallery's form
asks (ages, languages, an author name, two promises), checked before GitHub's form opens (share.py). Laid out as
Edit → Settings is: labelled rows, a hint, and the buttons at the bottom right.

File → Starter templates…: the templates that come with Inkline, as cards with a picture of their first page and a
search box, laid out as All patterns is (a heading over each group); under them, "Gallery (online)": the templates
other teachers have shared (inkapp/gallery.py), shown the same way once the person has said yes to looking."""

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QScrollArea, QSizePolicy,
                               QToolButton, QVBoxLayout, QWidget)

from inkengine.i18n import tr

from . import template, theme
from .widgets import Hint, OptionRow, Pair, button, check, combo, label_as, line_edit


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


# --- File → Share in the gallery…: the gallery's details, checked, before GitHub's form opens (share.py) ---------
# the kinds of personal data share.personal_data finds, as the dialog says them
PERSONAL_WORDS = {"an email address": "an email address", "a web address": "a web address",
                  "a phone number": "a phone number", "an @handle": "an @handle"}


class ShareDialog(QDialog):
    """The template's name and description, its ages and languages, an optional author name, and the two promises
    the gallery's form asks for. The template is checked as each thing changes (share.check, share.check_details):
    what's wrong is said under the fields, and Open the form… waits until nothing is."""

    def __init__(self, parent, s, name="", version="dev"):
        from inkengine import i18n
        from inkengine.ages import AGES
        from . import share
        super().__init__(parent)
        self.s, self.version = s, version
        self.setWindowTitle(tr("Share in the gallery"))
        self.setObjectName("shareTemplate")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(theme.PAD_X, theme.PAD_X, theme.PAD_X, theme.PAD_X)
        lay.setSpacing(theme.SECTION_GAP)
        lay.addWidget(Hint("Inkline checks the template, then opens the gallery's form on GitHub in your browser, "
                           "filled in. You need a GitHub account. Nothing is sent until you press Submit there, and "
                           "the template is checked again before it's added."))
        self.name = line_edit(name, max_length=template.MAX_NAME)
        lay.addWidget(OptionRow("Name", self.name))
        self.description = line_edit(placeholder="e.g. A week of spelling for Year 2", max_length=template.MAX_DESCRIPTION)
        lay.addWidget(OptionRow("Description (optional)", self.description))
        self.age = combo(list(AGES.items()), s.age if s.age in AGES else "any")
        langs = share.suggested_languages(template.settings_of(s), i18n.LANG)
        self.language = combo([("all", "Every language")] + list(i18n.LANGUAGES.items()),
                              "all" if len(langs) > 1 else langs[0])
        lay.addWidget(Pair(OptionRow("Age", self.age), OptionRow("Language", self.language)))
        self.author = line_edit(placeholder="e.g. Ms Jo", max_length=share.MAX_AUTHOR)
        lay.addWidget(OptionRow("Author name (optional)", self.author))
        self.clean = check("It has no names, photos or contact details in it.")
        self.mine = check("I made it, and agree to it being shared under Inkline's licence (GPL-3.0) for anyone to use.")
        lay.addWidget(self.clean)
        lay.addWidget(self.mine)
        self.problem = Hint()
        self.problem.hide()
        lay.addWidget(self.problem)
        row = QHBoxLayout()
        row.setSpacing(theme.PAIR_GAP)
        row.addStretch(1)
        cancel = button("Cancel")
        cancel.setAutoDefault(False)
        cancel.clicked.connect(self.reject)
        self.ok = button("Open the form…", "primary")
        self.ok.setDefault(True)
        self.ok.clicked.connect(self.accept)
        row.addWidget(cancel)
        row.addWidget(self.ok)
        lay.addLayout(row)
        for e in (self.name, self.description, self.author):
            e.textChanged.connect(self.recheck)
        for c in (self.clean, self.mine):
            c.toggled.connect(self.recheck)
        self.age.currentIndexChanged.connect(self.recheck)
        self.language.currentIndexChanged.connect(self.recheck)
        self.setMinimumWidth(460)
        self.recheck()
        self.name.setFocus()
        self.name.selectAll()

    def languages(self):
        from inkengine.i18n import LANGUAGES
        v = self.language.value()
        return list(LANGUAGES) if v == "all" else [v]

    def template_bytes(self):
        from . import share
        name, description = self.name.text().strip(), self.description.text().strip()
        return share.template_bytes(self.s, name, description, self.version)

    def why_not(self):
        """What stops the template being shared, said for the person, or ""."""
        from . import share
        if not self.name.text().strip():
            return ""   # nothing to say yet: Open the form… simply waits for a name
        try:
            share.check(self.template_bytes())
        except share.ShareError as e:
            if e.what:
                return tr("It seems to hold personal data ({what}). Take it out of the title, description and word "
                          "lists first.").format(what=tr(PERSONAL_WORDS.get(e.what, e.what)))
            return tr("The gallery can't take this template: {why}.").format(why=str(e))
        try:
            share.check_details(self.languages(), self.age.value(), self.author.text().strip())
        except share.ShareError as e:
            if e.what:
                return tr("Use a display name, such as Ms Jo: the author name seems to hold {what}.").format(
                    what=tr(PERSONAL_WORDS.get(e.what, e.what)))
            return str(e)
        return ""

    def recheck(self, *_):
        why = self.why_not()
        self.problem.setText(why)
        self.problem.setVisible(bool(why))
        self.ok.setEnabled(bool(self.name.text().strip()) and not why and self.clean.isChecked()
                           and self.mine.isChecked())

    def values(self):
        """(the template's bytes, its languages, its age, the author name)."""
        return self.template_bytes(), self.languages(), self.age.value(), self.author.text().strip()


# --- File → Starter templates…: ready-made templates to start from, as pictures ---------------------------------
STARTER_COLUMNS_FROM = 560   # px: the dialog's width from which the starters sit two to a row (one on a phone)
STARTER_THUMB = 96           # px: a starter's first page, its long side


class StarterCard(QToolButton):
    """A starter template as a card: its first page as a picture, its name and its one-line description. Styled as
    the gallery's pictures are (galleryItem), and as the page list's pictures, on white paper with a line round it
    (pageThumb)."""

    def __init__(self, starter, details=""):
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
        self.details = label_as(details, "hint")   # a shared template's age, languages and author
        self.details.setWordWrap(True)
        self.details.setVisible(bool(details))
        words.addWidget(self.details)
        words.addStretch(1)
        lay.addLayout(words, 1)
        for w in (self.name, self.description, self.details):   # a shared template's words come from the network:
            w.setTextFormat(Qt.TextFormat.PlainText)            # shown as they are, never as rich text
        for w in (self.picture, self.name, self.description, self.details):   # a click anywhere is the card's
            w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.starter = starter

    def set_page_size(self, w, h):
        """The picture's slot: the first page's shape, before it's drawn (a 1 px line round it)."""
        self.picture.setFixedSize(w + 2, h + 2)
        self._fit()

    def set_picture(self, img):
        self.picture.setPixmap(QPixmap.fromImage(img))

    def set_preview(self, img):
        """A downloaded preview, fitted into the picture's slot (sharp on a high-density screen)."""
        dpr = self.devicePixelRatioF()
        w, h = self.picture.width() - 2, self.picture.height() - 2
        pm = QPixmap.fromImage(img.scaled(round(w * dpr), round(h * dpr), Qt.AspectRatioMode.KeepAspectRatio,
                                          Qt.TransformationMode.SmoothTransformation))
        pm.setDevicePixelRatio(dpr)
        self.picture.setPixmap(pm)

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

    def __init__(self, parent, current, chosen, host=None):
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
        self.search.setPlaceholderText(tr("Search templates, e.g. spelling, puzzles, Halloween") if host else
                                       tr("Search starter templates, e.g. spelling, puzzles, calendar"))
        self.search.setAccessibleName(tr("Search templates") if host else tr("Search starter templates"))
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
        self.heading = legend("Starter templates")   # with the gallery under them, each group has a heading
        self.heading.setVisible(host is not None)
        outer.addWidget(self.heading)
        grid_w = QWidget()
        self.grid = QGridLayout(grid_w)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(theme.PAIR_GAP)
        outer.addWidget(grid_w)
        self.empty = Hint("No starter template matches. Try another word.")
        self.empty.hide()
        outer.addWidget(self.empty)   # at the top, under the search box, where the cards were
        self.gallery = GallerySection(self, host) if host is not None else None
        if self.gallery is not None:
            outer.addWidget(self.gallery)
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
        if self.gallery is not None:
            self.finished.connect(lambda _r: self.gallery.client.cancel())
            self.gallery.start()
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
        if self.gallery is not None:
            self.gallery.filter()
        return shown

    def _ready(self, k):
        card, img = self._keys.get(k), self.thumbs.get(k)
        if card is not None and img is not None:
            card.set_picture(img)


def legend(text):
    """A group's heading, as All patterns heads its kinds of pattern (upper case: a stylesheet can't make it so)."""
    head = label_as(tr(text).upper(), "legend")
    head.setAccessibleName(tr(text))
    return head


# --- File → Starter templates… → Gallery (online): templates other teachers have shared ----------------------------
def gallery_details(entry):
    """A shared template's age, languages and author, in one line."""
    from inkengine import i18n
    from inkengine.ages import AGES
    langs = (tr("Every language") if set(entry.languages) == set(i18n.LANGUAGES)
             else ", ".join(i18n.LANGUAGES[c] for c in entry.languages))
    parts = [tr(AGES[entry.age]), langs] + ([tr("By {author}").format(author=entry.author)] if entry.author else [])
    return " · ".join(parts)


class GallerySection(QWidget):
    """The gallery under the starter templates: the one-time question, then the shared templates as cards (filtered
    by the dialog's search box, a language and an age), or why they can't be shown. host is the window: it keeps the
    person's answer (gallery_choice, set_gallery_choice), says whether this copy can go online (gallery_available)
    and puts a template on the work (use_shared(template) → whether it was used)."""

    def __init__(self, dialog, host):
        from inkengine import i18n
        from inkengine.ages import AGES
        from . import gallery
        super().__init__()
        self.dialog, self.host, self.state = dialog, host, ""
        self.client = gallery.GalleryClient(self)
        self.client.listed.connect(self._listed)
        self.client.list_failed.connect(self._failed)
        self.client.preview.connect(self._preview)
        self.client.template.connect(self._downloaded)
        self.client.template_failed.connect(self._download_failed)
        self.entries, self.cards, self._columns, self._busy = [], [], 0, None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, theme.SECTION_GAP, 0, 0)
        lay.setSpacing(theme.SECTION_GAP)
        lay.addWidget(legend("Gallery (online)"))

        # the question, asked once (the answer is kept; Edit → Settings changes it)
        self.ask = QWidget()
        a = QVBoxLayout(self.ask)
        a.setContentsMargins(0, 0, 0, 0)
        a.setSpacing(theme.ROW_GAP)
        a.addWidget(Hint("Look at templates other teachers have shared? Inkline will download the list from GitHub. "
                         "Nothing is sent about you."))
        row = QHBoxLayout()
        row.setSpacing(theme.PAIR_GAP)
        row.addStretch(1)
        self.no = button("Not now")
        self.no.setAutoDefault(False)
        self.yes = button("Show shared templates", "primary")
        self.yes.setAutoDefault(False)
        row.addWidget(self.no)
        row.addWidget(self.yes)
        a.addLayout(row)
        lay.addWidget(self.ask)
        self.no.clicked.connect(lambda: self._answer(False))
        self.yes.clicked.connect(lambda: self._answer(True))

        self.off = QWidget()   # said no: how to say yes after all
        o = QVBoxLayout(self.off)
        o.setContentsMargins(0, 0, 0, 0)
        o.setSpacing(theme.ROW_GAP)
        o.addWidget(Hint("Shared templates are off. Turn them on here or in Edit → Settings. Inkline downloads the "
                         "list from GitHub; nothing is sent about you."))
        self.turn_on = button("Show shared templates")
        self.turn_on.setAutoDefault(False)
        self.turn_on.clicked.connect(lambda: self._answer(True))
        o.addWidget(self.turn_on, 0, Qt.AlignmentFlag.AlignRight)
        lay.addWidget(self.off)

        self.unavailable = Hint("Shared templates need the internet, which this Flatpak version of Inkline can't use. "
                                "You can still use File → Import template… with a template you've downloaded.")
        lay.addWidget(self.unavailable)

        # the list: a language and an age to filter by, then the cards
        self.language = combo([("", "Any language")] + list(i18n.LANGUAGES.items()),
                              i18n.LANG if i18n.LANG in i18n.LANGUAGES else "")
        for n, name in enumerate(i18n.LANGUAGES.values(), 1):   # each in its own language, as Settings lists them
            self.language.setItemText(n, name)
        self.age = combo([("", "Any age")] + [(k, v) for k, v in AGES.items() if k != "any"], "")
        self.filters = Pair(OptionRow("Language", self.language), OptionRow("Age", self.age))
        lay.addWidget(self.filters)
        self.language.currentIndexChanged.connect(lambda _i: self.filter())
        self.age.currentIndexChanged.connect(lambda _i: self.filter())

        self.status = Hint()   # downloading, offline, or what went wrong
        lay.addWidget(self.status)
        self.retry = button("Try again")
        self.retry.setAutoDefault(False)
        self.retry.clicked.connect(self.load)
        lay.addWidget(self.retry, 0, Qt.AlignmentFlag.AlignRight)
        self.grid_w = QWidget()
        self.grid = QGridLayout(self.grid_w)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(theme.PAIR_GAP)
        lay.addWidget(self.grid_w)
        self.empty = Hint("No shared template matches. Try another word, language or age.")
        lay.addWidget(self.empty)
        self._show("")

    def _show(self, state, status=""):
        """Show one state: "ask", "off", "unavailable", "loading", "failed" or "list" ("" hides it all)."""
        self.state = state
        self.ask.setVisible(state == "ask")
        self.off.setVisible(state == "off")
        self.unavailable.setVisible(state == "unavailable")
        self.filters.setVisible(state == "list")
        self.status.setText(status)
        self.status.setVisible(bool(status))
        self.retry.setVisible(state == "failed")
        self.empty.setVisible(False)
        for c in self.cards:
            c.setVisible(False)
        if state == "list":
            self.filter()

    def start(self):
        if not self.host.gallery_available():
            self._show("unavailable")
        elif self.host.gallery_choice() is True:
            self.load()
        else:
            self._show("ask" if self.host.gallery_choice() is None else "off")

    def _answer(self, yes):
        self.host.set_gallery_choice(yes)
        if yes:
            self.load()
        else:
            self._show("off")

    def load(self):
        self._show("loading", tr("Downloading the list of shared templates…"))
        self.client.list()

    def _failed(self, why):
        self._show("failed", why)

    def _listed(self, entries, cached):
        from inkengine.page import Settings
        from . import starters, thumbs
        # the starter templates are in the gallery too (for its web page), but here they're above, in this language
        entries = [e for e in entries if e.id not in starters.ORDER]
        for c in self.cards:
            self.grid.removeWidget(c)
            c.deleteLater()
        self.entries, self.cards = entries, []
        size = thumbs.thumb_size(Settings(paper="letter", orient="portrait"), STARTER_THUMB)   # the previews' paper
        for e in entries:
            card = StarterCard(e, gallery_details(e))
            card.setParent(self.grid_w)   # in place now: a card a filter hides at first still shows when it matches
            card.hide()
            card.entry = e
            card.setAccessibleDescription(f"{e.description} {card.details.text()}".strip())
            card.set_page_size(*size)
            card.clicked.connect(lambda _c=False, e=e: self.choose(e))
            self.cards.append(card)
        self.dialog.keys.add(self.cards)
        self._show("list", tr("You're offline: these are the shared templates from last time.") if cached else "")
        self.client.previews(entries)

    def filter(self):
        """Show the cards that match the dialog's search box, the language and the age chosen; two to a row."""
        from . import gallery
        if self.state != "list":
            return 0
        query = self.dialog.search.text()
        shown = []
        for c in self.cards:
            ok = gallery.matches(c.entry, query, self.language.value() or "", self.age.value() or "")
            c.setVisible(ok)
            self.grid.removeWidget(c)
            if ok:
                shown.append(c)
        n = self.dialog.columns()
        for i, c in enumerate(shown):
            self.grid.addWidget(c, i // n, i % n)
        for col in range(2):
            self.grid.setColumnStretch(col, 1 if col < n else 0)
        self._columns = n
        self.empty.setVisible(not shown)
        return len(shown)

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        if self.state == "list" and self.dialog.columns() != self._columns:
            self.filter()

    def _card(self, entry_id):
        return next((c for c in self.cards if c.entry.id == entry_id), None)

    def _preview(self, entry_id, img):
        card = self._card(entry_id)
        if card is not None:
            card.set_preview(img)

    def choose(self, entry):
        """Download the template chosen (checked against the list's size and SHA-256, then read strictly)."""
        if self._busy:
            return
        self._busy = entry.id
        for c in self.cards:
            c.setEnabled(False)
        self.status.setText(tr("Downloading “{name}”…").format(name=entry.name))
        self.status.show()
        self.client.download(entry)

    def _done(self):
        self._busy = None
        for c in self.cards:
            c.setEnabled(True)

    def _downloaded(self, entry_id, t):
        self._done()
        self.status.hide()
        if self.host.use_shared(t):
            self.dialog.accept()

    def _download_failed(self, entry_id, why):
        self._done()
        self.status.setText(why)
        self.status.show()
