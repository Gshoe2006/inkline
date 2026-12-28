"""The left rail (2.x's aside): brand row, a scrolling column of sections, and the footer.

Every control writes straight into the window's State and says so through changed(); sync() shows
and hides the sub-options and fills in the live values, as 2.x's syncOutputs did. Labels, ranges and
defaults are 2.x's. The sections, in 2.x's order: Presets, then Design and Booklet ("Make one up") or
Photo ("Convert a photo"), then Page text, Poster and Paper.
"""

import re

from PySide6.QtCore import QEvent, QPoint, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QIntValidator, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (QStackedWidget, QAbstractItemView, QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
                               QProgressBar, QScrollArea, QVBoxLayout, QWidget)

from inkengine import ages, arrange, book, cbn, curriculum, i18n, pack, photo, pictures, term
from inkengine.i18n import tr
from inkengine.listsep import COMMAS, SEMICOLONS, partition_colon
from inkengine.page import DIGITS, PAGE_KEYS, PANELS, SHEETS, Settings, has_answer, pattern_name, sheet_gens, single_page
from inkengine.patterns import (NAMES, WRITES_NAME, blanks, bonds, bingo, clock, coords, drawread, early, crossword, cryptogram, fractions, ladder, lscwc, memory, phonics, planner,
                                reward, ruled, maths, maze, money, name, scramble, speed, spelltest, spot, trace, vocab, wordday, words,
                                frames, glass, charts, column)

from . import jobs, theme, thumbs
from .jobs import MAX_COPIES
from .state import BUILTIN_PRESETS
from .layout import RAIL, Fold, Gallery, HelpButton, Popup, Rail, one_open, recent_patterns
from .widgets import (Hint, MenuPushButton, OptionRow, Pager, Pair, Section, SubOptions, button, check, combo, label,
                      line_edit, slider_row)

GEN_OPTIONS = [("mandala", "Mandala (colouring page)"), ("maze", "Maze"), ("truchet", "Woven tiles"),
               ("contour", "Topographic contours"), ("flow", "Flow lines"), ("dots", "Dot-to-dot"), ("sudoku", "Sudoku"),
               ("name", "Name or word (bubble letters)"), ("words", "Word search"), ("nonogram", "Nonogram (picture logic)"),
               ("spot", "Spot the difference"), ("kakuro", "Kakuro (cross sums)"), ("maths", "Maths drill"),
               ("trace", "Handwriting (letters and words to trace)"), ("crossword", "Crossword"),
               ("clock", "Telling the time (clock faces)"),
               ("scramble", "Unscramble (mixed-up words)"),
               ("spelltest", "Spelling test (lines to write words read aloud, or a spelling bee)"),
               ("fractions", "Fractions, number lines and times grids"),
               ("symmetry", "Symmetry (shade the mirror half)"),
               ("ruled", "Graph and lined paper"), ("reward", "Reward charts and certificates"),
               ("reading", "Reading comprehension (a passage and questions)"),
               ("bingo", "Bingo cards (a different card for each child)"),
               ("early", "Early maths with pictures (ten frames, number bonds, tens and ones, counting)"),
               ("logic", "Logic puzzle (clues and a grid: who has what)"),
               ("cryptogram", "Cryptogram (a saying in secret code to crack)"),
               ("ladder", "Word ladder (change one letter at a time)"),
               ("calendar", "Calendar or weekly planner"),
               ("lscwc", "Look, say, cover, write, check (learning spelling words)"),
               ("speed", "Times-table speed test (against the clock)"),
               ("drawread", "Draw what you read (a sentence and a box to draw in)"),
               ("coords", "Coordinate grid (plot the points, or Battleships)"),
               ("memory", "Memory cards to cut out (find the pairs)"),
               ("bonds", "Number bonds (a whole and its two parts, as circles or bar models)"),
               ("phonics", "Sound sort (sort words into columns by their sounds)"),
               ("wordday", "Word of the day (write it, draw it, say what it means)"),
               ("blanks", "Fill in the blanks (sentences with a word missing, and a word bank)"),
               ("vocab", "Vocabulary (match words to their meanings, write them and use them)"),
               ("gridcopy", "Copy the grid (copy a picture square by square)"),
               ("frames", "Comic strips and story frames (panels, story maps, writing frames)"),
               ("glass", "Stained glass (a window of pieces to colour)"),
               ("calcudoku", "Calcudoku (cages of numbers that make a sum, every number once a row and column)"),
               ("column", "Written methods (column adding and taking away, multiplication, short division)"),
               ("charts", "Charts and data (tally charts, pictograms, bar charts)"),
               ("loopcards", "Loop cards (I have… who has…? Cut out and play round the class)"),
               ("futoshiki", "Futoshiki (every number once a row and column, and signs saying which is bigger)"),
               ("skyscrapers", "Skyscrapers (buildings of every height once a row and column; clues say how many can be seen)"),
               ("killer", "Killer sudoku (a sudoku of cages whose numbers add up to their totals)"),
               ("numberpath", "Number path (fill the grid so each number touches the next)")]
GRID_OPTIONS = [("2x2", "2 × 2"), ("3x3", "3 × 3"), ("4x4", "4 × 4"), ("2x1", "2 across × 1"), ("3x2", "3 across × 2"),
                ("1x2", "1 across × 2"), ("2x3", "2 across × 3")]
CBN_PATTERN_NOTE = "Repeated spaces share a number, and spaces side by side get different colours."
# what Complexity does, under its slider, for each pattern (and for some, each kind: "gen/kind"); none for the
# patterns where it plainly sets how detailed the drawing is
COMPLEXITY_HINTS = {
    "maze": "Complexity sets how many paths the maze has, and how narrow they get.",
    "sudoku": "Complexity sets how many numbers are given: 48 at 1, down to 25 at 10.",
    "words": "Complexity sets the grid (8 to 16 letters across), how many words, and which ways they run.",
    "crossword": "Complexity sets how many words: 5 at 1, up to 14 at 10.",
    "reading": "Complexity sets the passage: short and simple, then longer, then harder.",
    "trace": "Complexity sets how many rows to write: 4 at 1, up to 11 at 10.",
    "maths": "Complexity sets how big the numbers get and how many sums there are.",
    "ruled": "Complexity sets the spacing: an inch apart at 1, down to 5 mm at 10.",
    "early": "Complexity sets the numbers: up to 10, then up to 20 (place value up to 50, then 99).",
    "bingo": "Complexity sets the card: 3 × 3, 4 × 4 or 5 × 5.",
    "logic": "Complexity sets the grid: 3, 4 or 5 of each thing, and how many clues there are.",
    "cryptogram": "Complexity sets how long the saying is and how few letters the key gives away.",
    "cryptogram/custom": "Complexity sets how few letters the key gives away.",
    "ladder": "Complexity sets the words (3, 4 or 5 letters) and how many steps each ladder takes.",
    "calendar": "Complexity sets how detailed the picture is.",
    "lscwc": "Complexity sets how many words from a theme; your own list is used, up to 20 words.",
    "speed": "With no tables typed, Complexity chooses them: the 2, 5 and 10 times tables at 1, up to the 12 at 9.",
    "drawread": "Complexity sets the sentences: a few words, then a sentence, then two.",
    "coords": "Complexity sets the picture: fewer points, then more, then four quadrants with negative numbers.",
    "coords/battle": "Complexity sets the grids: 6 × 6, 8 × 8 or 10 × 10, and the ships. Print one for each player.",
    "memory": "Complexity sets how many cards: 8 at 1, up to 24 at 10.",
    "memory/custom": "Your pairs set how many cards: up to 12 pairs on a page, the cards as big as they fit.",
    "bonds": "With Numbers on Automatic: up to 10 at 1, 20 at 4 and 100 at 7 (in tens below 8).",
    "phonics": "Complexity sets how many sounds (2 to 4) and words; with Sounds on Automatic, the stage too.",
    "wordday": "Complexity sets Inkline's word for the age and, with Boxes on Automatic, the boxes.",
    "vocab": "Complexity sets how many words (4 to 8) and, with Sections on Automatic, the sections.",
    "vocab/words": "Complexity sets how hard the words are, how many (4 to 8) and, with Sections on Automatic, the sections.",
    "spelltest/bee": "Complexity sets the rounds (2 to 4) and how hard the words are to spell: easiest first.",
    "vocab/custom": "Your words are all used, up to 10; with Sections on Automatic, Complexity sets the sections.",
    "blanks": "Complexity sets the sentences: shorter ones up to 3; from 7 the word bank has two words too many.",
    "clock": "Complexity goes from o'clock and half past to quarters, five minutes and any minute.",
    "gridcopy": "Complexity sets the picture: simpler ones up to 3, numbered squares from 4, and from 7 a bigger copy.",
    "frames": "Complexity sets how many panels or boxes there are, and how many lines to write on.",
    "glass": "Complexity sets how many pieces of glass: about 10 at 1, up to about 150 at 10.",
    "calcudoku": "Complexity sets the grid and the signs: 3 × 3 adding at 1, up to 6 × 6 with all four signs at 8.",
    "futoshiki": "Complexity sets the grid and the help: 4 × 4 with numbers given at 1, up to 6 × 6 with few signs at 10.",
    "skyscrapers": "Complexity sets the grid and the help: 4 × 4 with heights given at 1, up to 6 × 6 with few clues at 10.",
    "killer": "Complexity sets the grid and the help: 6 × 6 at 1-5 and 9 × 9 at 6-10, with fewer numbers given as it goes up.",
    "numberpath": "Complexity sets the grid and how many numbers are given: 4 × 4 at 1, up to 7 × 7 at 8.",
    "column": "Complexity sets how many digits, and from when there is carrying, long multiplication or a remainder.",
    "charts": "Complexity sets how many things, how big the numbers are and what one picture or step stands for.",
    "loopcards": "Complexity sets how many cards (8 to 20) and the facts: adding, then times tables, then sharing.",
}
# hints that say how to do something with a mouse, and how on a touch screen (Sidebar.set_touch)
TOUCH_HINTS = {
    "Drag the preview to move the photo; scroll over it to zoom.":
        "Drag the preview with a finger to move the photo; Zoom makes it bigger.",
    "Double-click a page (or Change this page) to change it here; drag it to move it. Line weight, border, title and "
    "paper apply to every page.":
        "Double-tap a page (or Change this page) to change it here; drag it to move it. Line weight, border, title "
        "and paper apply to every page.",
    "For this design. Edit → Settings sets the paper new projects start with.":
        "For this design. Menu → Edit → Settings sets the paper new projects start with.",
    "Click a photo to crop it; each photo keeps its own crop. PDF and Print use every page, or only those chosen under "
    "Print → Paper.":
        "Tap a photo to crop it; each photo keeps its own crop. PDF and Print use every page, or only those chosen under "
        "Print → Paper.",
    "Change the selected page's pattern and options here (or double-click a page)":
        "Change the selected page's pattern and options here (or double-tap a page)",
    "Click a box on the preview to choose it, then drag it, or drag its handles to resize it; it lines up with the "
    "grid and the other boxes (hold Shift to place it freely). Arrow keys nudge it, Delete removes it, Ctrl+D "
    "duplicates it; right-click for its menu.":
        "Tap a box on the preview to choose it, then drag it, or drag its handles to resize it; it lines up with the "
        "grid and the other boxes. Hold a box for its menu.",
}


TEXT_SIZES = (10, 12, 14, 16, 18, 24, 32, 48, 72)   # Arrange: a text box's sizes, in points


def complexity_hint(s):
    """What Complexity does for the pattern chosen, in English (for tr), or "" when there's nothing to say."""
    kind = {"cryptogram": s.crypto_source == "custom" and "custom", "drawread": s.draw_source == "custom" and "custom",
            "coords": s.coord_kind == "battle" and "battle", "memory": s.memory_kind == "custom" and "custom",
            "vocab": s.vocab_theme in ("custom", "words") and s.vocab_theme,
            "spelltest": s.spell_kind == "bee" and "bee"}.get(s.gen)
    if kind:
        return COMPLEXITY_HINTS.get(f"{s.gen}/{kind}", "")
    return COMPLEXITY_HINTS.get(s.gen, "")


def pattern_options():
    """The Pattern lists' entries: each pattern by its short name (as the gallery and the booklet's pages name it)."""
    return [(g, NAMES[g]) for g, _d in GEN_OPTIONS]


def describe_patterns(c):
    """Each entry of a Pattern list gets its pattern's description as its tooltip (as All patterns shows it)."""
    for i, (_g, d) in enumerate(GEN_OPTIONS):
        c.setItemData(i, tr(d), Qt.ItemDataRole.ToolTipRole)
MAX_PHOTOS = 60
THUMB_MARGIN = 3      # page pictures drawn beyond the rows that can be seen, so a short scroll finds them ready
MAX_BOOK_PAGES = 40   # design pages in a booklet built page by page, as the quick booklet's slider
MARGINS = [(0.25, "¼ in"), (0.5, "½ in"), (0.75, "¾ in"), (1.0, "1 in")]   # Paper → Margin


class Sidebar(QFrame):
    changed = Signal(str)         # a setting changed (its name): draw again and remember
    reroll = Signal()             # New design
    more_designs = Signal()       # More designs…: several to choose from
    page_step = Signal(int)       # the pager: -1 or +1
    swap_page = Signal(bool)      # New design for this page (True) / Back to original (False)
    notice = Signal(str)          # something the status line should say (the window shows it)
    open_images = Signal(bool)    # Open image… (False) / Add photos… (True)
    sample = Signal()
    preset_chosen = Signal(str, str)   # ("b" built-in or "s" saved, name)
    preset_save = Signal(str)
    preset_delete = Signal(str)
    preset_share = Signal(str)          # a saved preset, to export as a template
    class_list_save = Signal(str)     # Paper → Names: save the names as a list (the one chosen, to update it)
    class_list_delete = Signal(str)
    class_list_import = Signal()      # Paper → Names: Import names… from a class list file (roster.py)
    class_set_changed = Signal()      # Copies, Names or their switches changed (a project keeps them)
    class_levels_wanted = Signal()    # Paper → Names → Names and levels…: the table of names and their levels
    copy_step = Signal(int)           # the class set's copy pager: -1 / +1
    word_list_insert = Signal(str, str)   # a words field's Word lists menu: (the setting, the saved list to put in)
    word_list_save = Signal(str)          # ... Save these words as a list… (the setting)
    word_lists_manage = Signal()          # ... My word lists…
    guide_wanted = Signal(str, str)   # a section's "?": the user guide at (page, heading)
    photo_selected = Signal(int)
    photo_moved = Signal(int, int)
    photo_removed = Signal(int)
    pack_make = Signal()          # Booklet → Make a week of worksheets
    pack_preview = Signal()       # Booklet → Worksheet pack → Preview…: the sheets, before they're made
    pages_edit = Signal(bool)     # Edit pages one by one (True) / Back to quick booklet (False)
    book_page_selected = Signal(int)
    book_page_added = Signal()
    book_page_moved = Signal(int, int)
    book_page_copied = Signal(int)
    book_page_removed = Signal(int)
    page_answer = Signal(bool)    # the page being edited: its answer on the answer pages, or not
    pages_copy = Signal()         # Ctrl+C in the page list: the selected page onto the clipboard
    crop = Signal(str)            # rotl | rotr | reset | zoom | pan
    print_ = Signal()
    save = Signal(str)            # png | pdf | svg
    mode_changed = Signal(str)
    page_shown = Signal(str)      # a page of options was shown (the window's bottom bar marks it, in one column)
    synced = Signal()             # sync() ran: the window matches its menu actions to the footer buttons
    panel_built = Signal(str)     # a pattern's own options were built (build_panel)
    arrange_start = Signal(str)   # Arrange the page (""), or Start again from one of arrange.STARTS
    arrange_stop = Signal()       # Back to a fixed layout
    arrange_add = Signal(str)     # Add: design, text, line, title, name, picture (Inkline's) or image (your own)
    arrange_text = Signal(str, object)   # the selected box's own setting changed: a text box's text, size, align or
                                         # bold, a picture's picture, an image's style, brightness or contrast
    arrange_image = Signal()      # the selected image: Choose another picture…

    def __init__(self, state, version):
        super().__init__()
        self.state = state
        self.word_lists = {}          # My word lists, by name (the window keeps them): for the Word lists menus
        self.word_list_buttons = {}   # the setting a words field writes -> its Word lists button
        self.setObjectName("sidebar")
        self.setFixedWidth(theme.SIDEBAR_WIDTH)
        self.least = theme.SIDEBAR_WIDTH   # the narrowest it gets (wider on a tablet: the window's _fit_tablet)
        self._loading = False
        self.thumbs = thumbs.Thumbnails()   # the booklet page list's pictures
        self.thumbs.ready.connect(self._thumb_ready)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        # 6.0: the rail chooses a page of options; the window puts the rail, the toolbar and the status line round it
        self.rail = Rail()
        self.rail.chosen.connect(self._rail_chosen)
        self.pages = QStackedWidget()
        self._page_cols, self._scrolls, self._columns = {}, {}, {}
        for key, _text in RAIL:
            scroll = QScrollArea()
            scroll.setObjectName("sidebarScroll")
            scroll.setWidgetResizable(True)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            column = QWidget()
            column.setMinimumWidth(0)
            column.setObjectName("sidebarColumn")
            col = QVBoxLayout(column)
            col.setContentsMargins(theme.PAD_X, 14, theme.PAD_X, theme.PAD_X)
            col.setSpacing(theme.SECTION_GAP)
            scroll.setWidget(column)
            self.pages.addWidget(scroll)
            self._page_cols[key], self._scrolls[key], self._columns[key] = col, scroll, column
        outer.addWidget(self.pages, 1)
        self.brand = self._brand(version)
        self.col = self._page_cols["make"]
        self._build()
        # every section's "?" (and Presets'): the user guide at the page and heading about it
        self.help_buttons = [f.help for f in self.findChildren(Fold) if f.help is not None] + [self.presets_help]
        for b in self.help_buttons:
            b.wanted.connect(self.guide_wanted)
        for col in self._page_cols.values():
            col.addStretch(1)
        self._scroll, self._column = self._scrolls["make"], self._columns["make"]
        self.toolbar = self._toolbar()
        self._foot = self.statusbar = self._footer()
        # the desktop's style (Breeze...) can make the controls wider than Inkline's own: the sidebar widens to fit
        # them rather than cut them off on the right (fit_width)
        self._fit_pending = False
        for column in self._columns.values():
            column.installEventFilter(self)
        self.load()
        self._fit_later()   # once shown: the widgets' sizes are only right after the stylesheet has polished them

    def set_full_width(self, on):
        """In a phone-width window the options page takes the whole width (it takes turns with the preview)."""
        self._full_width = bool(on)
        if on:
            self.setMinimumWidth(0)
            self.setMaximumWidth(16777215)
        else:
            self.fit_width()

    def fit_width(self):
        """As wide as Inkline's sidebar, or wider when the controls shown need more (up to MAX_SIDEBAR_WIDTH)."""
        self._fit_pending = False
        if getattr(self, "_full_width", False):
            return
        sc = self._scroll
        bar = sc.verticalScrollBar().sizeHint().width()
        # the widest page decides, so the sidebar (and the preview) keep their width from page to page
        need = max(c.minimumSizeHint().width() for c in self._columns.values()) + bar + 2 * sc.frameWidth()
        w = max(self.least, min(theme.MAX_SIDEBAR_WIDTH, need))
        if w != self.width() or self.minimumWidth() != w:
            self.setFixedWidth(w)

    def _fit_later(self):
        if not self._fit_pending:
            self._fit_pending = True
            QTimer.singleShot(0, self, self.fit_width)   # not after the sidebar is gone (a closed window)

    def eventFilter(self, obj, ev):
        if obj in self._columns.values() and ev.type() == QEvent.Type.LayoutRequest:   # a part shown or hidden, a restyle
            self._fit_later()
        return super().eventFilter(obj, ev)

    def changeEvent(self, ev):
        if ev.type() in (QEvent.Type.StyleChange, QEvent.Type.FontChange):
            self._fit_later()
        super().changeEvent(ev)

    # --- holders ------------------------------------------------------------------------------------
    def _brand(self, version):
        f = QFrame()
        f.setObjectName("brand")
        lay = QHBoxLayout(f)
        lay.setContentsMargins(theme.PAD_X, 18, theme.PAD_X, 14)
        lay.setSpacing(10)
        n = QLabel("Inkline")
        n.setObjectName("brandName")
        t = QLabel(tr("black & white for print"))
        t.setObjectName("brandTag")
        v = QLabel(tr("dev build") if version == "dev" else f"v{version}")
        v.setObjectName("brandVersion")
        v.setToolTip(f"Inkline {version}")
        lay.addWidget(n, 0, Qt.AlignmentFlag.AlignBaseline)
        lay.addWidget(t, 0, Qt.AlignmentFlag.AlignBaseline)
        lay.addStretch(1)
        lay.addWidget(v, 0, Qt.AlignmentFlag.AlignBaseline)
        return f

    def _toolbar(self):
        """Over the preview: Presets, New design and More designs, then Save as PNG, PDF or SVG and Print."""
        f = QFrame()
        f.setObjectName("toolbar")
        lay = QHBoxLayout(f)
        lay.setContentsMargins(14, 8, 14, 8)
        lay.setSpacing(theme.PAIR_GAP)
        self.brand.findChild(QLabel, "brandTag").hide()   # the toolbar has room for the name and version
        self.brand.layout().setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.brand)
        lay.addSpacing(theme.PAD_X)
        self.presets_btn = Popup("Presets", self.presets_panel)
        self.presets_btn.setToolTip(tr("Apply, save, share or delete a preset"))
        lay.addWidget(self.presets_btn)
        lay.addWidget(self.new_design)
        lay.addWidget(self.more_btn)
        lay.addStretch(1)
        self.png_btn = button("PNG", tip="Save PNG (Ctrl+Shift+E)")
        self.pdf_btn = button("PDF", tip="Save PDF (Ctrl+E)")
        self.svg_btn = button("SVG", tip="Vector lines for Inkscape, Cricut, Silhouette or laser cutters")
        for b, kind in ((self.pdf_btn, "pdf"), (self.png_btn, "png"), (self.svg_btn, "svg")):
            b.clicked.connect(lambda _c=False, k=kind: self.save.emit(k))
            lay.addWidget(b)
        self.print_btn = button("Print…", "primary", "Print (Ctrl+P)")
        self.print_btn.clicked.connect(self.print_)
        lay.addWidget(self.print_btn)
        return f

    def _footer(self):
        """Under the preview: what just happened (or the progress of a print or save), and the shortcuts."""
        f = QFrame()
        f.setObjectName("footer")
        lay = QHBoxLayout(f)
        lay.setContentsMargins(14, 6, 14, 6)
        lay.setSpacing(theme.PAD_X)
        self.status = label("", "status")
        self.status.setWordWrap(True)
        self.status.setMinimumHeight(18)
        lay.addWidget(self.status, 1)
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setAccessibleName(tr("Saving progress"))
        self.progress.setMinimumWidth(160)
        # stops a long print or save after the page being drawn (the window wires it up: cancel_job)
        self.cancel_btn = button("Cancel", "mini", "Stop printing or saving (Esc)")
        self.progress_row = QWidget()
        prow = QHBoxLayout(self.progress_row)
        prow.setContentsMargins(0, 0, 0, 0)
        prow.setSpacing(theme.PAIR_GAP)
        prow.addWidget(self.progress, 1)
        prow.addWidget(self.cancel_btn)
        self.progress_row.hide()
        lay.addWidget(self.progress_row)
        self.save_format = "pdf"   # what Ctrl+E saves (Edit → Settings; the window keeps it up to date)
        # three shortcuts, so it fits on one line; Help → Keyboard shortcuts lists them all
        self.keys = keys = label("Ctrl+P print · Ctrl+N new design · ← → pages", "keys")
        keys.setToolTip(tr("Every shortcut is under Help → Keyboard shortcuts."))
        lay.addWidget(keys)   # on one line: the status message beside it wraps instead
        return f

    # --- the rail's pages -------------------------------------------------------------------------------
    def page_key(self):
        return RAIL[self.pages.currentIndex()][0]

    def show_page(self, key):
        """Show a page of options (make, photo, booklet, poster or print), and mark it on the rail."""
        i = [k for k, _t in RAIL].index(key)
        if self.pages.currentIndex() != i:
            self.pages.setCurrentIndex(i)
            self._scroll, self._column = self._scrolls[key], self._columns[key]
            self._fit_later()
        self.rail.show_key(key)
        self.page_shown.emit(key)

    def _rail_chosen(self, key):
        if key == "make" and not self.page_editor.isHidden():
            self.back_to_pages()   # Create's controls go home (they still change the selected page)
        if key in ("make", "photo"):
            want = "make" if key == "make" else "convert"
            if self.state.settings.mode != want:
                self.mode_changed.emit(want)
        self.show_page(key)

    def edit_page(self):
        """A booklet built page by page: the selected page's design (Create's controls) here on the Booklet page."""
        s = self.state.settings
        if not (s.booklet and s.page_list) or self.state.book_sel is None:
            return
        if self.make_panel.parentWidget() is not self.page_editor:
            self._editor_lay.addWidget(self.make_panel)
        self.book_list_view.hide()
        self.page_editor.show()
        self.folds["design"].set_open(True)   # closed on Create while Page text was open: open here
        self._editing_title()
        self.show_page("booklet")

    def _editing_title(self):
        s = self.state.settings
        i = self.state.book_sel or 0
        gen = (s.page_list[i] if i < len(s.page_list) else {}).get("gen", s.gen)
        self.page_editing.setText(tr("Page {n}: {name}").format(n=i + 1, name=tr(NAMES.get(gen, gen))).upper())

    def back_to_pages(self):
        """Create's controls back on Create, and the Booklet page's list again."""
        if self.make_panel.parentWidget() is self.page_editor:
            self._page_cols["make"].insertWidget(0, self.make_panel)
        self.page_editor.hide()
        self.book_list_view.show()

    def reveal(self, widget):
        """Show the page a control is on, with its fold open (for the window, and tests)."""
        for key, scroll in self._scrolls.items():
            if scroll.isAncestorOf(widget):
                self.show_page(key)
                break
        p = widget
        while p is not None and p is not self:
            if isinstance(p, Fold) and not p.is_open():
                p.set_open(True)
            p = p.parentWidget()

    def shown(self, widget):
        """Whether a control is shown once its page is chosen and its fold open: what sync() decided (the rail
        and the folds only choose what's in view)."""
        stops = {self, self.toolbar, self.statusbar, self.rail}
        skip = set(self._scrolls.values()) | {f.body for f in self.findChildren(Fold)} | {self.pages}
        p = widget
        while p is not None and p not in stops:
            if p.isHidden() and p not in skip:
                return False
            p = p.parentWidget()
        return True

    def _match_page(self, s):
        """The page and the rail follow the mode: Make's page for Make one up, Photo's for a photo."""
        make = s.mode == "make"
        self.rail.buttons["booklet"].setEnabled(make)   # a photo book is on the Photo page
        key = self.page_key()
        if key in ("make", "photo") or (key == "booklet" and not make):
            self.show_page("make" if make else "photo")
        else:
            self.rail.show_key(key)

    # --- the gallery ---------------------------------------------------------------------------------
    def note_pattern(self, gen):
        """A pattern was used: first in the gallery from now on."""
        self.recent_gens = [gen] + [g for g in self.recent_gens if g != gen]

    def _fill_gallery(self, s):
        from inkengine.page import Settings
        from inkengine.patterns import GENERATORS
        gens = recent_patterns(self.recent_gens, GENERATORS)
        if s.gen in self.gallery.gens and set(self.gallery.gens) == set(gens):
            gens = self.gallery.gens   # one of these picked: they keep their places, so nothing moves under the cursor
        if gens == self.gallery.gens and all(not b.icon().isNull() for b in self.gallery.buttons[:len(gens)]):
            self.gallery.show_gens(gens, s.gen)   # only which one is chosen changes
            return
        self.gallery.show_gens(gens, s.gen)
        base = Settings(seed=20261117)
        specs = []
        for g in gens:
            spec = thumbs.gallery_spec(base, g)
            k = thumbs.key(base, spec)
            self._gallery_keys[k] = g
            img = self.gallery_thumbs.get(k)
            if img is not None:
                self.gallery.set_picture(g, img)
            elif k not in self._gallery_asked:   # once: it's being drawn
                self._gallery_asked.add(k)
                specs.append(spec)
        if specs:
            self.gallery_thumbs.request(base, specs)

    def open_all_patterns(self):
        """Every pattern as a picture: choosing one uses it, as the Pattern list does."""
        from .layout import show_all_patterns
        d = show_all_patterns(self, NAMES, dict(GEN_OPTIONS), self.state.settings.gen, self.gen.set_value)
        self._all_patterns = d
        d.exec()

    def _pack_spelling(self, s):
        return s.pack_theme == "spelling" or s.pack_theme in pack.SIGHT

    def _show_pack_days(self, s):
        spelling = self._pack_spelling(s)
        days = pack.days_for(s, spelling)
        at = pack.DAY_CHOICES.index("scramble")
        for c, g in zip(self.pack_day_combos, days):
            c.blockSignals(True)
            c.setItemText(at, tr(pack.day_name("scramble", spelling)))   # a spelling week's: missing letters
            c.set_value(g)
            c.blockSignals(False)
        self.pack_days_reset.setEnabled(pack.chosen_days(s.pack_days) is not None)

    def _pack_day_chosen(self):
        if self._loading:
            return
        s = self.state.settings
        days = [c.value() for c in self.pack_day_combos]
        usual = SPELLING_USUAL if self._pack_spelling(s) else pack.DAYS
        self.state.update(pack_days="" if tuple(days) == tuple(usual) else ",".join(days))
        self.pack_days_reset.setEnabled(bool(self.state.settings.pack_days))
        self.changed.emit("pack_days")

    def _pack_days_usual(self):
        self.state.update(pack_days="")
        self._show_pack_days(self.state.settings)
        self.changed.emit("pack_days")

    def _gallery_ready(self, k):
        if k in self._gallery_keys:
            self.gallery.set_picture(self._gallery_keys[k], self.gallery_thumbs.get(k))

    # --- sections -----------------------------------------------------------------------------------
    def _build(self):
        s = self.state.settings

        # Presets
        sec = Section("Presets")
        self.preset = combo([("", "Choose a preset…")])
        self.preset.setAccessibleName(tr("Apply a preset"))
        self.preset_del = button("Delete")
        self.preset_del.setEnabled(False)
        # a saved preset as a template file, to give to someone else (File → Export template… for what's open)
        self.preset_share_btn = button("Share…", tip="Export this saved preset as a template file to give to others")
        self.preset_share_btn.setEnabled(False)
        # the list the panel's width, its buttons under it: beside them, "Choose a preset…" was cut short in every
        # language once touch made the buttons larger (as the Worksheet pack's days: a list the whole width)
        # the panel has no heading (its button says Presets): its "?" at the list's right, as Delete sits beside the
        # saved class lists
        self.presets_help = HelpButton(tr("Presets"), "projects-and-presets", "presets")
        sec.add(_row(self.preset, self.presets_help))
        sec.add(_tools(self.preset_share_btn, self.preset_del))
        self.preset_name = line_edit(placeholder="Name for current settings", max_length=40)
        self.preset_name.setAccessibleName(tr("Preset name"))
        save = button("Save")
        sec.add(_row(self.preset_name, save))
        self.preset.activated.connect(self._preset_picked)
        self.preset_del.clicked.connect(lambda: self.preset_delete.emit(self.preset.value()[2:]))
        self.preset_share_btn.clicked.connect(lambda: self.preset_share.emit(self.preset.value()[2:]))
        save.clicked.connect(lambda: self.preset_save.emit(self.preset_name.text().strip()))
        self.preset_name.returnPressed.connect(save.click)
        self.presets_panel = sec   # in the toolbar's Presets panel, whose button says Presets: no heading of its own
        sec.findChild(QLabel).hide()

        # Make one up: Design
        self.make_panel = QWidget()
        mk = QVBoxLayout(self.make_panel)
        mk.setContentsMargins(0, 0, 0, 0)
        mk.setSpacing(theme.SECTION_GAP)
        self.gallery = Gallery(NAMES, dict(GEN_OPTIONS))
        self.gallery.picked.connect(lambda gen: self.gen.set_value(gen))
        self.gallery_thumbs = thumbs.Thumbnails(thumbs.Look(h=64, dpi=14, thicken=1.6, darken=1.6))
        self.gallery_thumbs.ready.connect(self._gallery_ready)
        self.recent_gens = []      # the patterns used last, newest first (the window keeps them)
        self._gallery_keys = {}
        self._gallery_asked = set()
        mk.addWidget(self.gallery)
        self.all_patterns_btn = button("All patterns…", "mini", "Every pattern as a picture, by kind, with a search box")
        self.all_patterns_btn.clicked.connect(self.open_all_patterns)
        # every page holds its options in folds that take turns (one open at a time), so each page fits on the screen
        design_fold = sec = Fold("Design", open_=True, guide=("patterns", ""))
        self.design_note = sec.add(Hint())   # which booklet page the section edits, when it's built page by page
        self.gen = self._combo("gen", pattern_options())
        describe_patterns(self.gen)
        pattern_row = sec.add(OptionRow("Pattern", self.gen))
        # All patterns… on the Pattern row's top line, at its right (as Back to page list sits beside the page's name):
        # no row of its own, so Create fits without scrolling
        pattern_row.layout().itemAt(0).layout().addWidget(self.all_patterns_btn, 0, Qt.AlignmentFlag.AlignBottom)
        # several designs on one sheet (single pages): the layout, then the patterns after this one
        # ... or the page arranged by hand (Free layout), starting from the sheet chosen before
        self.sheet = self._combo("sheet", list(SHEETS.items()) + [("free", "Free layout")])
        self.sheet_row = OptionRow("On the sheet", self.sheet)
        # Age and On the sheet side by side, as Size and Orientation are, so Create fits without scrolling (Age on the
        # left: On the sheet is hidden for a booklet or poster)
        self.age = self._combo("age", list(ages.AGES.items()))
        sec.add(Pair(OptionRow("Age", self.age), self.sheet_row))
        self.sheet_opts = SubOptions()
        self.panel_combos = []
        for which in ("2nd design", "3rd design", "4th design"):
            c = combo(pattern_options())
            describe_patterns(c)
            c.setAccessibleName(tr("{which} on the sheet").format(which=tr(which)))
            c.currentIndexChanged.connect(self._panels_picked)
            self.panel_combos.append((self.sheet_opts.add(OptionRow(which, c)), c))
        self.sheet_hint = self.sheet_opts.add(Hint("They share Complexity and the options above. Answer pages, under "
                                                   "Print → Copies and names, show each puzzle's answer."))
        self.age_hint = sec.add(Hint("Sets complexity, line weight and options to suit. Change any of them after."))
        sec.add(self.sheet_opts)
        # a page arranged by hand (inkengine.arrange): On the sheet → Free layout on a single page; a booklet page
        # (changed on the Booklet page) has no On the sheet, so Arrange the page starts it, as Edit pages one by one
        # starts a booklet built page by page, and Back to a fixed layout goes back, as Back to quick booklet does
        self.arrange_btn = button("Arrange the page", "mini", "Place and size the design yourself, and add text and "
                                  "lines")
        self.arrange_btn.clicked.connect(lambda: self.arrange_start.emit(""))
        self.arrange_row = sec.add(_tools(self.arrange_btn))
        self.arrange_opts = SubOptions()
        self.arrange_add_btn = MenuPushButton("Add", "mini", "Add a design, text, a line or a picture to the page")
        add_menu = self.arrange_add_btn.menu()
        add_menu.setToolTipsVisible(True)   # a greyed-out entry says why (your own pictures: at most MAX_IMAGES)
        self.arrange_add_actions = {}
        for kind, text in (("design", tr("Design…")), ("text", tr("Text box")), ("line", tr("Line")),
                           ("title", tr("Title")), ("name", tr('The "Name ______" line')), ("picture", tr("Picture")),
                           ("image", tr("Your own picture…"))):
            a = add_menu.addAction(text)
            a.triggered.connect(lambda _c=False, k=kind: self.arrange_add.emit(k))
            self.arrange_add_actions[kind] = a
        self.arrange_again_btn = MenuPushButton("Start again", "mini", "Lay the page out again from a starting layout "
                                                "(Undo brings your boxes back)")
        again = self.arrange_again_btn.menu()
        for key, text in arrange.STARTS.items():
            a = again.addAction(tr(text))
            a.triggered.connect(lambda _c=False, k=key: self.arrange_start.emit(k))
        self.arrange_opts.add(_tools(self.arrange_add_btn, self.arrange_again_btn))
        # the selected text box: what it says and how
        self.text_box_opts = QWidget()
        tl = QVBoxLayout(self.text_box_opts)
        tl.setContentsMargins(0, 0, 0, 0)
        tl.setSpacing(theme.ROW_GAP)
        self.text_box_text = line_edit(placeholder="e.g. Colour the shapes", max_length=arrange.MAX_TEXT)
        self.text_box_text.textEdited.connect(lambda v: self.arrange_text.emit("text", v))
        self.text_box_row = OptionRow("Text", self.text_box_text)
        tl.addWidget(self.text_box_row)
        self._reading_hint("text_box_text", self.text_box_row, None, "sentences")
        tl.addWidget(self._reading_hints["text_box_text"][0])
        self.text_box_text.textEdited.connect(lambda _v: self.update_reading())
        self.text_box_size = combo([])
        for n in TEXT_SIZES:   # points: the same in every language (nothing to translate)
            self.text_box_size.addItem(f"{n} pt", n)
        self.text_box_size.currentIndexChanged.connect(
            lambda _i: None if self._loading else self.arrange_text.emit("size", self.text_box_size.value()))
        self.text_box_align = combo([("start", "Left"), ("center", "Centre"), ("end", "Right")])
        self.text_box_align.currentIndexChanged.connect(
            lambda _i: None if self._loading else self.arrange_text.emit("align", self.text_box_align.value()))
        # one under the other: a Pair would narrow the Age | On the sheet lists while Arrange's options make the page scroll
        tl.addWidget(OptionRow("Text size", self.text_box_size))
        tl.addWidget(OptionRow("Alignment", self.text_box_align))
        self.text_box_bold = check("Bold")
        self.text_box_bold.toggled.connect(lambda on: None if self._loading else self.arrange_text.emit("bold", on))
        tl.addWidget(self.text_box_bold)
        self.arrange_opts.add(self.text_box_opts)
        # the selected picture: which of Inkline's (named in the language shown: _sync_arrange)
        self.picture_box_opts = QWidget()
        pl = QVBoxLayout(self.picture_box_opts)
        pl.setContentsMargins(0, 0, 0, 0)
        pl.setSpacing(theme.ROW_GAP)
        self.picture_box_picture = combo([])
        for name in pictures.PICTURES:
            self.picture_box_picture.addItem(name, name)   # (its word: _sync_arrange)
        self.picture_box_picture.currentIndexChanged.connect(
            lambda _i: None if self._loading else self.arrange_text.emit("picture", self.picture_box_picture.value()))
        pl.addWidget(OptionRow("Picture", self.picture_box_picture))
        self.arrange_opts.add(self.picture_box_opts)
        # the selected image (the teacher's own picture): how it's drawn, or another picture in its place
        self.image_box_opts = QWidget()
        il = QVBoxLayout(self.image_box_opts)
        il.setContentsMargins(0, 0, 0, 0)
        il.setSpacing(theme.ROW_GAP)
        self.image_box_style = combo([(k, photo.STYLE_NAMES[k]) for k in arrange.IMAGE_STYLES], key="style")
        self.image_box_style.currentIndexChanged.connect(
            lambda _i: None if self._loading else self.arrange_text.emit("style", self.image_box_style.value()))
        il.addWidget(OptionRow("Style", self.image_box_style))
        # its own tone: as the Photo page's Brightness and Contrast, but the box's (set in _sync_arrange, as Zoom is
        # set for each photo in load_crop)
        self.image_box_brightness_row, self.image_box_brightness = slider_row(
            "Brightness", *arrange.BRIGHTNESS, Settings.brightness, lambda v: f"+{v}" if v > 0 else str(v))
        self.image_box_contrast_row, self.image_box_contrast = slider_row(
            "Contrast", *arrange.CONTRAST, Settings.contrast, lambda v: f"{v}%")
        for key, sl in (("brightness", self.image_box_brightness), ("contrast", self.image_box_contrast)):
            sl.valueChanged.connect(lambda v, key=key: None if self._loading else self.arrange_text.emit(key, v))
        il.addWidget(self.image_box_brightness_row)
        il.addWidget(self.image_box_contrast_row)
        self.image_box_again = button("Choose another picture…", "mini", "Put another picture in this box, at its size "
                                      "and place")
        self.image_box_again.clicked.connect(self.arrange_image)
        il.addWidget(_tools(self.image_box_again))
        self.arrange_opts.add(self.image_box_opts)
        self.arrange_hint = self.arrange_opts.add(Hint(
            "Click a box on the preview to choose it, then drag it, or drag its handles to resize it; it lines up with "
            "the grid and the other boxes (hold Shift to place it freely). Arrow keys nudge it, Delete removes it, "
            "Ctrl+D duplicates it; right-click for its menu."))
        self.arrange_stop_btn = button("Back to a fixed layout", "mini", "The page as one design again (Undo brings "
                                       "your boxes back)")
        self.arrange_stop_btn.clicked.connect(self.arrange_stop)
        self.arrange_stop_row = self.arrange_opts.add(_tools(self.arrange_stop_btn))
        sec.add(self.arrange_opts)
        # each pattern's own options are built the first time they're wanted (build_panel), here: before Complexity
        self._panel_lay, self._built, self._render_note = sec._lay, {}, ""
        # Complexity and Line weight side by side, as Move ↔ and Move ↕ are; Complexity's hint straight under them
        self.complexity_row = self._slider("complexity", "Complexity", 1, 10, lambda v: f"{v}/10")   # narrow: half a Pair
        self._panel_anchor = sec.add(Pair(self.complexity_row, self._slider("weight", "Line weight", 1, 10,
                                                                            lambda v: f"{v / 150 * 25.4:.2f} mm")))
        self.complexity_hint = sec.add(Hint())   # what it does for this pattern: complexity_hint()
        sec.add(self._check("frame", "Draw a border around the design"))
        # only for the patterns it works on (cbn.CBN_GENS), or a booklet that mixes every pattern
        self.cbn_check = sec.add(self._check("cbn", "Colour by number (a number in each space, with a crayon key)"))
        self.cbn_opts = SubOptions()
        self.cbn_opts.add(self._slider("cbn_colours", "Colours", 3, 12))
        self.cbn_opts.add(self._check("cbn_maths", "Colour by maths (a sum in each space: its answer is the colour)"))
        self.cbn_note = self.cbn_opts.add(Hint(CBN_PATTERN_NOTE))
        sec.add(self.cbn_opts)
        # a booklet built page by page: this page's solution on the answer pages (shown for puzzles and colour by number)
        self.page_answer_check = check("Include this page in the answer pages")
        self.page_answer_check.toggled.connect(lambda on: None if self._loading else self.page_answer.emit(on))
        sec.add(self.page_answer_check)
        # New design is a plain button: Print… is the toolbar's one primary button. The design's number (its seed)
        # is in its tooltip, and its right-click menu copies it (Copy design number)
        self.design_number = s.seed
        new = button("New design", tip="New design (Ctrl+N)")
        new.setObjectName("newDesign")
        new.clicked.connect(self.reroll)
        new.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)
        self.copy_number = QAction(tr("Copy design number"), new)
        self.copy_number.triggered.connect(self._copy_design_number)
        new.addAction(self.copy_number)
        self.new_design = new
        more = button("More designs…", tip="Choose from six designs (Ctrl+Shift+M)")
        more.clicked.connect(self.more_designs)
        self.more_btn = more   # these two in the toolbar
        mk.addWidget(sec)

        # Make one up: Booklet
        pack_fold = sec = Fold("Worksheet pack", guide=("booklets-and-worksheet-packs", "a-week-of-worksheets"))
        # a week of worksheets in one go: the theme (or this week's spelling words), then Make
        self.pack_theme = self._combo("pack_theme", list(pack.THEME_NAMES.items()))
        sec.add(OptionRow("Theme", self.pack_theme))
        # 1 for this week's pack; 2..8 for a term (inkengine/term.py), a week's sheets each, getting harder
        sec.add(self._slider("pack_weeks", "Weeks", 1, term.MAX_WEEKS))
        self.pack_words = self._text("pack_words", "e.g. because, friend, said, which", 1200)
        self.pack_words_row = sec.add(OptionRow("Spelling words", self.pack_words))
        self._word_lists_button(self.pack_words_row, "pack_words")
        self._reading_hint("pack_words", self.pack_words_row, sec, "words")
        # the week's five sheets: the usual ones for the theme, or the teacher's choice (pack_days)
        self.pack_day_combos = []
        for d in range(5):
            c = combo([(g, NAMES[g]) for g in pack.DAY_CHOICES])
            c.setAccessibleName(tr(DAY_NAMES[d]))
            c.currentIndexChanged.connect(lambda _i: self._pack_day_chosen())
            self.pack_day_combos.append(c)
        # one under another, the whole width: a worksheet's name ("Fractions and number lines") doesn't fit in half
        rows = [OptionRow(DAY_NAMES[d], self.pack_day_combos[d]) for d in range(5)]
        self.pack_days_reset = button("Usual days", "mini", "The theme's usual sheets for each day")
        self.pack_days_reset.clicked.connect(self._pack_days_usual)
        sec.add(*rows, _tools(self.pack_days_reset))
        self.pack_btn = button("Make a week of worksheets", "mini",
                               "Five worksheets with answers, set for the age under Age (Undo brings back what you had)")
        self.pack_btn.clicked.connect(self.pack_make)
        self.pack_preview_btn = button("Preview…", "mini", "See the sheets before they're made")
        self.pack_preview_btn.clicked.connect(self.pack_preview)
        sec.add(_tools(self.pack_btn, self.pack_preview_btn))
        self.pack_hint = sec.add(Hint())
        book_fold = sec = Fold("Booklet", open_=True, guide=("booklets-and-worksheet-packs", ""))
        sec.add(self._check("booklet", "Make a multi-page booklet"))
        self.book_opts = SubOptions()
        self.pages_row = self.book_opts.add(self._slider("pages", "Design pages", 2, 40))
        self.ramp_check = self.book_opts.add(self._check("ramp", "Get harder page by page"))
        self.mix_check = self.book_opts.add(self._check("mix", "Mix every pattern (except name pages)"))
        self.pages_edit_btn = button("Edit pages one by one", "mini",
                                     "Choose each page's pattern and complexity, and reorder, copy or remove pages")
        self.pages_edit_btn.clicked.connect(lambda: self.pages_edit.emit(True))
        self.pages_quick_btn = button("Back to quick booklet", "mini", "Make the pages from Design pages, "
                                      "Get harder page by page and Mix every pattern (Undo brings your pages back)")
        self.pages_quick_btn.clicked.connect(lambda: self.pages_edit.emit(False))
        self.page_change_btn = button("Change this page", "mini", "Change the selected page's pattern and options here "
                                      "(or double-click a page)")
        self.page_change_btn.clicked.connect(self.edit_page)
        self.book_opts.add(_tools(self.pages_edit_btn, self.pages_quick_btn))
        self.page_count = label("")
        self.page_add = button("Add page", "mini", "Add a page like the last one, with a new design")
        self.page_add.clicked.connect(self.book_page_added)
        self.page_count_row = self.book_opts.add(_row(self.page_count, self.page_add))
        self.page_list = _PageList()
        self.page_list.moved.connect(lambda i, j: self.book_page_moved.emit(i, j - i))
        self.page_list.verticalScrollBar().valueChanged.connect(self._request_visible_thumbs)
        # with the page list focused, the selected page: copy, remove, duplicate, move (as its row's buttons do)
        keys = ((QKeySequence.StandardKey.Copy, self.pages_copy),
                (QKeySequence(Qt.Key.Key_Delete), lambda: self._page_key("remove")),
                (QKeySequence("Ctrl+D"), lambda: self._page_key("copy")),
                (QKeySequence("Alt+Up"), lambda: self._page_key("up")),
                (QKeySequence("Alt+Down"), lambda: self._page_key("down")))
        for key, fn in keys:
            QShortcut(key, self.page_list, context=Qt.ShortcutContext.WidgetShortcut).activated.connect(fn)
        self.page_list.setObjectName("pageList")
        self.page_list.setAccessibleName(tr("Booklet pages"))
        self.page_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.page_list.currentRowChanged.connect(lambda i: None if self._loading or i < 0 else self.book_page_selected.emit(i))
        self.page_list.itemDoubleClicked.connect(lambda _item: self.edit_page())
        QShortcut(QKeySequence(Qt.Key.Key_Return), self.page_list,
                  context=Qt.ShortcutContext.WidgetShortcut).activated.connect(self.edit_page)
        self.book_opts.add(self.page_list)
        self.page_change_row = self.book_opts.add(_tools(self.page_change_btn))
        self.page_list_hint = self.book_opts.add(Hint("Double-click a page (or Change this page) to change it here; drag it to move it. "
                                                      "Line weight, border, title and paper apply to every page."))
        self.book_opts.add(self._check("cover", "Cover page"))
        self.book_opts.add(self._check("page_nums", "Page numbers"))
        self.book_opts.add(self._check("key", "Answer pages (puzzles, worksheets and colour by number)"))
        self.pager = Pager()
        self.pager.prev.connect(lambda: self.page_step.emit(-1))
        self.pager.next.connect(lambda: self.page_step.emit(1))
        self.book_opts.add(self.pager)
        self.page_new = button("New design for this page", "mini")
        self.page_orig = button("Back to original", "mini")
        self.page_new.clicked.connect(lambda: self.swap_page.emit(True))
        self.page_orig.clicked.connect(lambda: self.swap_page.emit(False))
        self.page_orig.hide()   # shown once the page shown has been swapped
        self.book_opts.add(_tools(self.page_new, self.page_orig))
        self.book_opts.add(Hint("PDF and Print use every page, or only those chosen under Print → Paper. PNG and SVG save "
                                "the page shown."))
        sec.add(self.book_opts)
        # the Booklet page shows its options, or (built page by page) one page's design: Change this page
        self.book_list_view = QWidget()
        lv = QVBoxLayout(self.book_list_view)
        lv.setContentsMargins(0, 0, 0, 0)
        lv.setSpacing(theme.SECTION_GAP)
        lv.addWidget(book_fold)
        lv.addWidget(pack_fold)
        self._page_cols["booklet"].addWidget(self.book_list_view)
        self.page_editor = QWidget()   # the Create page's controls come here while a page is being changed
        ev = QVBoxLayout(self.page_editor)
        ev.setContentsMargins(0, 0, 0, 0)
        ev.setSpacing(theme.SECTION_GAP)
        self.page_back = button("‹ Back to page list", "mini", "Back to the booklet's page list")
        self.page_back.clicked.connect(self.back_to_pages)
        self.page_editing = label("", "legend")
        ev.addWidget(_row(self.page_editing, self.page_back))
        self._editor_lay = ev
        self.page_editor.hide()
        self._page_cols["booklet"].addWidget(self.page_editor)
        one_open([book_fold, pack_fold])
        self.book_folds = {"booklet": book_fold, "pack": pack_fold}
        self.col.addWidget(self.make_panel)

        # Convert a photo
        self.photo_panel = Fold("Photo", open_=True, guide=("photos", ""))
        drop = QFrame()
        drop.setObjectName("drop")
        dl = QVBoxLayout(drop)
        dl.setContentsMargins(14, 14, 14, 14)
        dl.setSpacing(theme.PAIR_GAP)
        self.src = QLabel(tr("Drop an image anywhere, paste one, or"))
        self.src.setObjectName("dropText")
        self.src.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.src.setWordWrap(True)
        dl.addWidget(self.src)
        op = button("Open image…")
        op.clicked.connect(lambda: self.open_images.emit(self.state.settings.photobook))   # adds to a photo book, as 2.x
        smp = button("Use sample")
        smp.clicked.connect(self.sample)
        dl.addWidget(Pair(op, smp))
        self.photo_panel.add(drop)
        self.photo_panel.add(self._check("photobook", "Make a photo book from several photos"))
        self.pbook_opts = SubOptions()
        self.photo_count = label("")
        add = button("Add photos…", "mini")
        add.clicked.connect(lambda: self.open_images.emit(True))
        self.pbook_opts.add(_row(self.photo_count, add))
        self.photo_list = QListWidget()
        self.photo_list.setObjectName("photoList")
        self.photo_list.setAccessibleName(tr("Photo book"))
        self.photo_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # with the photo list focused, the selected photo: remove, move (as its row's buttons do; the page list's keys)
        for key, d in ((QKeySequence(Qt.Key.Key_Delete), 0), (QKeySequence("Alt+Up"), -1), (QKeySequence("Alt+Down"), 1)):
            QShortcut(key, self.photo_list, context=Qt.ShortcutContext.WidgetShortcut).activated.connect(
                lambda d=d: self._photo_key(d))
        self.photo_list.currentRowChanged.connect(lambda i: None if self._loading or i < 0 else self.photo_selected.emit(i))
        self.pbook_opts.add(self.photo_list)
        self.pbook_opts.add(self._check("pcover", "Cover page"))
        self.pbook_opts.add(self._check("ppage_nums", "Page numbers"))
        self.ppager = Pager()
        self.ppager.prev.connect(lambda: self.page_step.emit(-1))
        self.ppager.next.connect(lambda: self.page_step.emit(1))
        self.pbook_opts.add(self.ppager)
        self.pbook_hint = self.pbook_opts.add(Hint("Click a photo to crop it; each photo keeps its own crop. PDF and "
                                                   "Print use every page, or only those chosen under Print → Paper."))
        self.photo_panel.add(self.pbook_opts)
        rotl, rotr, reset = button("↺", tip="Rotate left 90°"), button("↻", tip="Rotate right 90°"), button("Reset")
        rotl.setAccessibleName(tr("Rotate left"))
        rotr.setAccessibleName(tr("Rotate right"))
        for b, kind in ((rotl, "rotl"), (rotr, "rotr"), (reset, "reset")):
            b.clicked.connect(lambda _c=False, k=kind: self.crop.emit(k))
        crop = QWidget()
        cl = QHBoxLayout(crop)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(theme.PAIR_GAP)
        cl.addWidget(rotl, 1)
        cl.addWidget(rotr, 1)
        cl.addWidget(reset, 2)
        self.photo_panel.add(OptionRow("Crop", crop))
        self.zoom_row, self.zoom = slider_row("Zoom", 100, 400, 100, lambda v: f"{v}%")
        self.panx_row, self.panx = slider_row("Move ↔", -100, 100, 0)
        self.pany_row, self.pany = slider_row("Move ↕", -100, 100, 0)
        self.panx_row.value.hide()
        self.pany_row.value.hide()
        for sl in (self.zoom, self.panx, self.pany):
            sl.valueChanged.connect(lambda _v: None if self._loading else self.crop.emit("sliders"))
        self.photo_panel.add(self.zoom_row, Pair(self.panx_row, self.pany_row))
        self.drag_hint = self.photo_panel.add(Hint("Drag the preview to move the photo; scroll over it to zoom."))
        self.style = self._combo("style", [(k, photo.STYLE_NAMES[k]) for k in photo.STYLES])
        self.photo_panel.add(OptionRow("Style", self.style))
        self.pcbn_opts = SubOptions()
        self.pcbn_opts.add(self._slider("pcbn_colours", "Colours", 4, 16))
        self.pcbn_opts.add(Hint("Threshold / detail sets how small the regions get. The key names the crayon for each number."))
        self.pnono_opts = SubOptions()
        self.pnono_opts.add(self._slider("pnono_size", "Squares across", 10, 30))
        self.pnono_opts.add(self._check("pnono_answer", "Show the answer on the puzzle"))
        self.pnono_opts.add(Hint("Threshold sets which squares are shaded. Where logic alone can't finish the picture, "
                                 "a few squares are changed, or shaded to start you off."))
        self.pdots_opts = SubOptions()
        self.pdots_opts.add(self._slider("pdots_n", "Dots", 20, 150))
        self.pdots_opts.add(self._check("pdots_answer", "Show the answer on the puzzle"))
        self.pdots_opts.add(Hint("Threshold picks the outline: the biggest dark shape in the photo (or light, with "
                                 "Invert). Each number sits outside the line."))
        self.photo_panel.add(self.pcbn_opts, self.pnono_opts, self.pdots_opts)
        # each style shows the sliders it uses (PHOTO_SLIDERS), as Create shows only the options that apply
        self.photo_sliders = {
            "brightness": self.photo_panel.add(self._slider("brightness", "Brightness", -100, 100,
                                                            lambda v: f"+{v}" if v > 0 else str(v))),
            "contrast": self.photo_panel.add(self._slider("contrast", "Contrast", 20, 300, lambda v: f"{v}%")),
            "threshold": self.photo_panel.add(self._slider("threshold", "Threshold / detail", 1, 254)),
            "dot": self.photo_panel.add(self._slider("dot", "Dot size", 1, 8, lambda v: f"{v} px"))}
        fit = self._combo("fit", [("contain", "Fit inside"), ("cover", "Fill page")])
        self.photo_panel.add(OptionRow("Placement", fit))
        self.invert_check = self.photo_panel.add(self._check("invert", "Invert"))
        self._page_cols["photo"].addWidget(self.photo_panel)

        # Page text: what's written on the page, so on Create (or Photo, with a photo: sync() moves it there); it takes
        # turns with Design, or with Photo
        self.text_section = sec = Fold("Page text", guide=("getting-started", "your-first-page"))
        sec.add(OptionRow("Title", self._text("title", "e.g. Rainy Day Mazes", 60)))
        self.name_line_check = sec.add(self._check("name_line", 'Add a "Name ______" line'))
        sec.add(self._check("easy_read", "Easier to read: a clearer font, with letters and words spaced wider"))
        sec.add(self._check("large_print", "Large print: bigger text and bolder lines, with fewer things on a page "
                                           "where they'd be small"))
        sec.add(self._check("show_level", "Say how hard each number puzzle is: Easy, Medium, Hard or Expert"))
        # the curriculum goal the page practises, printed small under it (curriculum.py); the hint shows which
        self.goal_row = sec.add(OptionRow("Learning goal", self._combo("curriculum", list(curriculum.FRAMEWORKS.items()))))
        self.goal_hint = sec.add(Hint())
        # Arabic only: the digits numbers are printed in (Western 123, or the Eastern Arabic ١٢٣ many schools teach)
        self.digits_row = sec.add(OptionRow("Digits", self._combo("digits", list(DIGITS.items()))))
        self.digits_row.setVisible(i18n.LANG == "ar")
        self.col.addWidget(sec)

        # Poster
        poster_fold = sec = Fold("Poster", open_=True, guide=("posters", ""))
        sec.add(self._check("poster", "Print it big, across several sheets"))
        self.poster_opts = SubOptions()
        self.poster_opts.add(Pair(OptionRow("Sheets", self._combo("grid", GRID_OPTIONS)),
                                  OptionRow("Overlap", self._combo("overlap", [(0.25, "¼ in"), (0.5, "½ in"), (0.0, "None")]))))
        self.poster_size = self.poster_opts.add(Hint())
        self.poster_opts.add(Hint("Each sheet is labelled (A1, A2…) with trim marks. Cut along the marks, then line up "
                                  "neighbouring sheets using the shared overlap strip."))
        sec.add(self.poster_opts)
        self._page_cols["poster"].addWidget(sec)

        # Paper
        # the paper for the design open now (Edit → Settings has what new projects start with); the printer test page
        # is under View → Printer test page, with its hint here while it's shown
        paper = sec = Fold("Paper", open_=True, guide=("printing", "paper"))
        self.fold_check = self._check("fold", "Fold-and-staple book (2 pages per sheet)")
        self.fold_hint = Hint()
        sec.add(self.fold_check, self.fold_hint)
        # Print and Save PDF of a booklet or photo book: every page, or only some (not a setting: never remembered,
        # so a range typed for one reprint can't shorten a later print unnoticed)
        self.only_pages = line_edit(placeholder="All pages, or e.g. 3-5, 8, cover", max_length=80)
        self.only_pages.setAccessibleName(tr("Print or save only these pages"))
        self.only_pages.textChanged.connect(lambda _t: self.sync())
        self.only_row = sec.add(OptionRow("Print or save only", self.only_pages))
        self.only_hint = sec.add(Hint())
        # Print and Save PDF of a single page: how many (a class set), each with a new design or alike; not a
        # setting either, so it's never remembered
        copies_fold = sec = Fold("Copies and names", guide=("class-sets-and-copies", ""))
        self.copies = line_edit(placeholder="1", max_length=3)
        self.copies.setValidator(_CopiesValidator(self.copies))
        self.copies.setAccessibleName(tr("Copies to print or save"))
        self.copies.textChanged.connect(lambda _t: (self.sync(), self.class_set_changed.emit()))
        self.copies_row = sec.add(OptionRow("Copies", self.copies))
        # a class set: one copy per name, each name written on its copy's "Name" line (never remembered either)
        self.copies_names = line_edit(placeholder="Optional: Ana, Ben, Cara…", max_length=4000)
        self.copies_names.setAccessibleName(tr("Names: one copy for each, written on its Name line"))
        # the first names typed turn the Name line on, once for each project (set_class_set starts again)
        self._had_names, self._auto_name_line, self._name_line_done = False, True, False
        self._names_were_own = False   # names typed on a sticker chart (its own line): another pattern turns the line on
        self.copies_names.textChanged.connect(lambda _t: (self._names_typed(), self.sync(), self.class_set_changed.emit()))
        self.copies_names_row = sec.add(OptionRow("Names", self.copies_names))
        # each child's name and age level in a table (class_dialog), on the Names row's top line at its right, as All
        # patterns… sits on the Pattern row's
        self.class_levels_btn = button("Names and levels…", "mini", "Give each child their own age level")
        self.class_levels_btn.clicked.connect(lambda: self.class_levels_wanted.emit())
        self.copies_names_row.layout().itemAt(0).layout().addWidget(self.class_levels_btn, 0, Qt.AlignmentFlag.AlignBottom)
        # class lists kept in the settings folder (class-lists.json), to use again
        self.class_lists = {}
        self.class_list = combo([("", "Saved lists…")])
        self.class_list.setAccessibleName(tr("Use a saved class list"))
        self.class_list.activated.connect(self._class_list_picked)
        self.class_list_del = button("Delete", tip="Delete the chosen list")
        self.class_list_del.setEnabled(False)
        self.class_list_del.clicked.connect(lambda: self.class_list_delete.emit(self.class_list.value() or ""))
        # as Presets pairs its drop-down with Delete; Save… on its own line, so no row is wider than Presets'
        self.class_list_row = sec.add(_row(self.class_list, self.class_list_del))
        self.class_list_save_btn = button("Save names as a list…", tip="Save these names as a list, to use again")
        self.class_list_save_btn.clicked.connect(lambda: self.class_list_save.emit(self.class_list.value() or ""))
        self.class_list_save_row = QWidget()
        srow = QHBoxLayout(self.class_list_save_row)
        srow.setContentsMargins(0, 0, 0, 0)
        srow.addStretch(1)
        srow.addWidget(self.class_list_save_btn)
        sec.add(self.class_list_save_row)
        # names from the school's system (roster.py): on a line of its own under Save…, as wide as its words need
        self.class_list_import_btn = button("Import names…", tip="Names from a class list your school's system "
                                            "exports: a spreadsheet (Excel, CSV) or a text file")
        self.class_list_import_btn.clicked.connect(lambda: self.class_list_import.emit())
        self.class_list_import_row = QWidget()
        irow = QHBoxLayout(self.class_list_import_row)
        irow.setContentsMargins(0, 0, 0, 0)
        irow.addStretch(1)
        irow.addWidget(self.class_list_import_btn)
        sec.add(self.class_list_import_row)
        self.copies_vary = check("A new design on each copy")
        self.copies_vary.setChecked(True)
        self.copies_vary.toggled.connect(lambda _on: (self.sync(), self.class_set_changed.emit()))
        sec.add(self.copies_vary)
        self.copies_answers = check("Answer pages at the end")
        self.copies_answers.setChecked(True)
        self.copies_answers.toggled.connect(lambda _on: (self.sync(), self.class_set_changed.emit()))
        sec.add(self.copies_answers)
        # a class set of booklets: their answers in one book for the teacher, not in each child's booklet
        self.copies_answer_book = check("Answer pages in a separate teacher's book")
        self.copies_answer_book.toggled.connect(lambda _on: (self.sync(), self.class_set_changed.emit()))
        sec.add(self.copies_answer_book)
        self.copies_hint = sec.add(Hint())
        # look through the class set's copies in the preview: each one's designs, and its name
        self.copy_pager = Pager(one_line=True)   # "Copy 2 of 25 · Ava · Ages 4–6": the level left off when there's no room
        self.copy_pager.back.setAccessibleName(tr("Previous copy"))
        self.copy_pager.forward.setAccessibleName(tr("Next copy"))
        self.copy_pager.back.setToolTip(tr("Previous copy"))
        self.copy_pager.forward.setToolTip(tr("Next copy"))
        self.copy_pager.prev.connect(lambda: self.copy_step.emit(-1))
        self.copy_pager.next.connect(lambda: self.copy_step.emit(1))
        sec.add(self.copy_pager)
        sec = paper
        self.testpage_hint = sec.add(Hint("Print it at 100% (“Actual size”), then check the squares with a ruler. Always portrait."))
        sec.add(Pair(OptionRow("Size", self._combo("paper", [("letter", "Letter"), ("a4", "A4")])),
                     OptionRow("Orientation", self._combo("orient", [("portrait", "Portrait"), ("landscape", "Landscape")]))))
        sec.add(Pair(OptionRow("Margin", self._combo("margin", MARGINS)),
                     OptionRow("Resolution", self._combo("dpi", [(150, "150 dpi"), (300, "300 dpi")]))))
        sec.add(self._check("cream", "Cream paper on screen and in PDFs (Print still uses white paper)"))
        self.margin_hint = sec.add(Hint())   # the printer can't reach that far in: set_margin_warning()
        self.margin_hint.setVisible(False)
        self.paper_hint = sec.add(Hint("For this design. Edit → Settings sets the paper new projects start with."))
        self.folds = {"design": design_fold, "photo": self.photo_panel, "text": self.text_section, "poster": poster_fold,
                      "paper": paper, "copies": copies_fold}
        for f in (paper, copies_fold):
            self._page_cols["print"].addWidget(f)
        one_open([paper, copies_fold])
        one_open([design_fold, self.text_section])
        one_open([self.photo_panel, self.text_section])

    def _panel_words(self):
        self.words_opts = SubOptions()
        self.ws_theme = self._combo("ws_theme", list(words.THEME_NAMES.items()))
        self.ws_theme_row = self.words_opts.add(OptionRow("Words from", self.ws_theme))
        self.ws_words = self._text("ws_words", "e.g. mum, dad, grandma, pizza", 300)
        self.ws_words_row = self.words_opts.add(OptionRow("Your words", self.ws_words))
        self._word_lists_button(self.ws_words_row, "ws_words")
        self._reading_hint("ws_words", self.ws_words_row, self.words_opts, "words")
        self.ws_note = self.words_opts.add(Hint())

    def _panel_spell(self):
        self.spell_opts = SubOptions()
        self.spell_kind = self._combo("spell_kind", list(spelltest.MODES.items()))
        self.spell_opts.add(OptionRow("Mode", self.spell_kind))
        self.bee_from = self._combo("bee_from", list(spelltest.BEE_FROM.items()))
        self.bee_from_row = self.spell_opts.add(OptionRow("Bee words", self.bee_from))
        self.spell_note = self.spell_opts.add(Hint("The caller's sheet: the words in rounds, spare words and a table of spellers."))

    def _sync_spell(self, s):
        self.spell_note.setVisible(s.spell_kind == "bee")
        self.bee_from_row.setVisible(s.spell_kind == "bee")

    def _panel_maze(self):
        self.maze_opts = SubOptions()
        self.maze_shape = self._combo("maze_shape", list(maze.SHAPE_NAMES.items()))
        self.maze_opts.add(OptionRow("Maze shape", self.maze_shape))
        self.maze_word = self._text("maze_word", "e.g. Maya", 12)
        self.maze_word_row = self.maze_opts.add(OptionRow("Word or name", self.maze_word))

    def _panel_name(self):
        self.name_opts = SubOptions()
        self.name_text = self._text("name_text", "e.g. Maya, Happy Birthday", 40)
        self.name_opts.add(OptionRow("Name or word", self.name_text))
        self.name_bg = self._combo("name_bg", list(name.BACKGROUNDS.items()))
        self.name_opts.add(OptionRow("Around the letters", self.name_bg))

    def _panel_spot(self):
        self.spot_opts = SubOptions()
        self.spot_base = self._combo("spot_base", list(spot.BASES.items()))
        self.spot_opts.add(OptionRow("Picture", self.spot_base))

    def _panel_maths(self):
        self.maths_opts = SubOptions()
        self.maths_kind = self._combo("maths_kind", list(maths.KINDS.items()))
        self.maths_opts.add(OptionRow("Sums", self.maths_kind))
        self.money = self._combo("money", list(money.CURRENCIES.items()))
        self.money_row = self.maths_opts.add(OptionRow("Money", self.money))

    def _panel_frac(self):
        self.frac_opts = SubOptions()
        self.frac_kind = self._combo("frac_kind", list(fractions.KINDS.items()))
        self.frac_opts.add(OptionRow("Worksheet", self.frac_kind))

    def _panel_ruled(self):
        self.ruled_opts = SubOptions()
        self.ruled_kind = self._combo("ruled_kind", list(ruled.KINDS.items()))
        self.ruled_opts.add(OptionRow("Paper", self.ruled_kind))

    def _panel_frames(self):
        self.frames_opts = SubOptions()
        self.frame_kind = self._combo("frame_kind", list(frames.KINDS.items()))
        self.frames_opts.add(OptionRow("Frames", self.frame_kind))

    def _panel_column(self):
        self.column_opts = SubOptions()
        self.column_kind = self._combo("column_kind", list(column.KINDS.items()))
        self.column_opts.add(OptionRow("Method", self.column_kind))

    def _panel_charts(self):
        self.charts_opts = SubOptions()
        self.chart_kind = self._combo("chart_kind", list(charts.KINDS.items()))
        self.charts_opts.add(OptionRow("Chart", self.chart_kind))

    def _panel_glass(self):
        self.glass_opts = SubOptions()
        self.glass_shape = self._combo("glass_shape", list(glass.SHAPES.items()))
        self.glass_opts.add(OptionRow("Window", self.glass_shape))

    def _panel_reward(self):
        self.reward_opts = SubOptions()
        self.reward_kind = self._combo("reward_kind", list(reward.KINDS.items()))
        self.reward_opts.add(OptionRow("Kind", self.reward_kind))
        self.reward_text = self._text("reward_text", "e.g. reading every day", 60)
        self.reward_opts.add(OptionRow("For", self.reward_text))
        self.reward_opts.add(Hint("With names under Print → Copies and names, each child gets one with their name on it."))

    def _panel_early(self):
        self.early_opts = SubOptions()
        self.early_kind = self._combo("early_kind", list(early.KINDS.items()))
        self.early_opts.add(OptionRow("Pictures", self.early_kind))

    def _panel_bingo(self):
        self.bingo_opts = SubOptions()
        self.bingo_kind = self._combo("bingo_kind", list(bingo.KINDS.items()))
        self.bingo_opts.add(OptionRow("Call out", self.bingo_kind))
        self.bingo_theme = self._combo("bingo_theme", list(words.THEME_NAMES.items()))
        self.bingo_theme_row = self.bingo_opts.add(OptionRow("Words from", self.bingo_theme))
        self.bingo_words = self._text("bingo_words", "e.g. cat, dog, sun, hat, pen", 600)
        self.bingo_words_row = self.bingo_opts.add(OptionRow("Your words", self.bingo_words))
        self._word_lists_button(self.bingo_words_row, "bingo_words")
        self._reading_hint("bingo_words", self.bingo_words_row, self.bingo_opts, "words")
        self.bingo_note = self.bingo_opts.add(Hint())
        self.bingo_opts.add(Hint("With copies or names under Print → Copies and names, every card is different; "
                                 "Answer pages adds the caller's sheet."))

    def _panel_crypto(self):
        self.crypto_opts = SubOptions()
        self.crypto_code = self._combo("crypto_code", list(cryptogram.KINDS.items()))
        self.crypto_opts.add(OptionRow("Code", self.crypto_code))
        self.crypto_source = self._combo("crypto_source", list(cryptogram.SOURCES.items()))
        self.crypto_opts.add(OptionRow("Put in code", self.crypto_source))
        self.crypto_text = self._text("crypto_text", "e.g. Happy birthday, Grandma!", cryptogram.MAX_TEXT)
        self.crypto_text_row = self.crypto_opts.add(OptionRow("Your text", self.crypto_text))
        self._reading_hint("crypto_text", self.crypto_text_row, self.crypto_opts, "sentences")
        self.crypto_note = self.crypto_opts.add(Hint())

    def _panel_ladder(self):
        self.ladder_opts = SubOptions()
        self.ladder_kind = self._combo("ladder_kind", list(ladder.KINDS.items()))
        self.ladder_opts.add(OptionRow("Clue", self.ladder_kind))
        self.ladder_note = self.ladder_opts.add(Hint())

    def _panel_cal(self):
        self.cal_opts = SubOptions()
        self.cal_kind = self._combo("cal_kind", list(planner.KINDS.items()))
        self.cal_opts.add(OptionRow("Kind", self.cal_kind))
        self.cal_month = self._combo("cal_month", planner.MONTH_CHOICES)
        self.cal_year = self._combo("cal_year", planner.year_choices())
        self.cal_date_row = self.cal_opts.add(Pair(OptionRow("Month", self.cal_month), OptionRow("Year", self.cal_year)))
        self.cal_start = self._combo("cal_start", list(planner.WEEK_STARTS.items()))
        self.cal_art = self._combo("cal_art", list(planner.BACKGROUNDS.items()))
        self.cal_opts.add(Pair(OptionRow("Week starts on", self.cal_start), OptionRow("Picture", self.cal_art)))

    def _panel_scramble(self):
        self.scramble_opts = SubOptions()
        self.scramble_kind = self._combo("scramble_kind", list(scramble.KINDS.items()))
        self.scramble_opts.add(OptionRow("Sheet", self.scramble_kind))

    def _panel_lscwc(self):
        self.lscwc_opts = SubOptions()
        self.lscwc_note = self.lscwc_opts.add(Hint())
        self.lscwc_opts.add(Hint("Fold the sheet along the dashed line to cover the words."))

    def _panel_speed(self):
        self.speed_opts = SubOptions()
        self.speed_count = self._combo("speed_count", speed.COUNTS)
        self.speed_op = self._combo("speed_op", list(speed.OPS.items()))
        self.speed_opts.add(Pair(OptionRow("How many facts", self.speed_count), OptionRow("Times or sharing", self.speed_op)))
        self.speed_tables = self._text("speed_tables", "e.g. 3, 4, 8", speed.MAX_TABLES)
        self.speed_order = self._combo("speed_order", list(speed.ORDERS.items()))
        self.speed_opts.add(Pair(OptionRow("Tables", self.speed_tables), OptionRow("Order", self.speed_order)))
        self.speed_opts.add(self._check("speed_chart", "A progress chart to fill in after each try"))
        self.speed_note = self.speed_opts.add(Hint())

    def _panel_draw(self):
        self.draw_opts = SubOptions()
        self.draw_source = self._combo("draw_source", list(drawread.SOURCES.items()))
        self.draw_opts.add(OptionRow("Sentences", self.draw_source))
        self.draw_text = self._text("draw_text", "e.g. A red car; A dog in the rain", drawread.MAX_TEXT)
        self.draw_text_row = self.draw_opts.add(OptionRow("Your sentences", self.draw_text))
        self._reading_hint("draw_text", self.draw_text_row, self.draw_opts, "sentences")
        self.draw_note = self.draw_opts.add(Hint())

    def _panel_coord(self):
        self.coord_opts = SubOptions()
        self.coord_kind = self._combo("coord_kind", list(coords.KINDS.items()))
        self.coord_opts.add(OptionRow("Kind", self.coord_kind))
        self.coord_answer_check = self.coord_opts.add(self._check("coord_answer", "Draw the picture joined up (to show "
                                                                                  "what the points make)"))

    def _panel_memory(self):
        self.memory_opts = SubOptions()
        self.memory_kind = self._combo("memory_kind", list(memory.KINDS.items()))
        self.memory_opts.add(OptionRow("Cards", self.memory_kind))
        self.memory_words = self._text("memory_words", "e.g. cat: chat; dog: chien", memory.MAX_TEXT)
        self.memory_words_row = self.memory_opts.add(OptionRow("Your pairs", self.memory_words))
        self._word_lists_button(self.memory_words_row, "memory_words")
        self.memory_note = self.memory_opts.add(Hint())
        self.memory_backs_check = self.memory_opts.add(self._check("memory_backs", "Card backs (a second page, to "
                                                                                    "print on the back)"))
        self.memory_backs_hint = self.memory_opts.add(Hint("Print double-sided, flipping on the long edge, so each "
                                                           "back lands behind its card."))
        self.memory_no_backs_hint = self.memory_opts.add(Hint(MEMORY_NO_BACKS))

    def _panel_bonds(self):
        self.bonds_opts = SubOptions()
        self.bonds_to = self._combo("bonds_to", list(bonds.RANGES.items()))
        self.bonds_missing = self._combo("bonds_missing", list(bonds.MISSING.items()))
        self.bonds_opts.add(Pair(OptionRow("Numbers", self.bonds_to), OptionRow("Missing number", self.bonds_missing)))
        self.bonds_style = self._combo("bonds_style", list(bonds.DRAWN.items()))
        self.bonds_count = self._combo("bonds_count", bonds.COUNTS)
        self.bonds_opts.add(Pair(OptionRow("Drawn as", self.bonds_style), OptionRow("How many", self.bonds_count)))

    def _panel_phonics(self):
        self.phonics_opts = SubOptions()
        self.phonics_stage = self._combo("phonics_stage", list(phonics.STAGES_NAMES.items()))
        for k in range(3):   # each stage's sounds, in the language: its tooltip
            self.phonics_stage.setItemData(k + 1, " · ".join(phonics.stage_sounds(k)), Qt.ItemDataRole.ToolTipRole)
        self.phonics_task = self._combo("phonics_task", list(phonics.TASKS.items()))
        self.phonics_opts.add(Pair(OptionRow("Sounds", self.phonics_stage), OptionRow("Task", self.phonics_task)))
        self.phonics_note = self.phonics_opts.add(Hint())

    def _panel_wordday(self):
        self.wordday_opts = SubOptions()
        self.wotd_word = self._text("wotd_word", "e.g. enormous", wordday.MAX_WORD)
        self.wotd_boxes = self._combo("wotd_boxes", list(wordday.BOXES.items()))
        self.wordday_opts.add(Pair(OptionRow("Word", self.wotd_word), OptionRow("Boxes", self.wotd_boxes)))
        self.wotd_note = self.wordday_opts.add(Hint("With no word typed, Inkline picks one for the age."))

    def _panel_blanks(self):
        self.blanks_opts = SubOptions()
        self.blanks_source = self._combo("blanks_source", list(blanks.SOURCES.items()))
        self.blanks_count = self._combo("blanks_count", blanks.COUNTS)
        self.blanks_opts.add(OptionRow("Sentences", self.blanks_source))
        self.blanks_text = self._text("blanks_text", "e.g. jump, happy; The [dog] barked.", blanks.MAX_TEXT)
        self.blanks_text_row = self.blanks_opts.add(OptionRow("Your words", self.blanks_text))
        self._word_lists_button(self.blanks_text_row, "blanks_text")
        self._reading_hint("blanks_text", self.blanks_text_row, self.blanks_opts, "blanks")
        self.blanks_count_row = self.blanks_opts.add(OptionRow("How many", self.blanks_count))
        self.blanks_bank_check = self.blanks_opts.add(self._check("blanks_bank", "A word bank to choose from"))
        self.blanks_note = self.blanks_opts.add(Hint())

    def _panel_vocab(self):
        self.vocab_opts = SubOptions()
        self.vocab_theme = self._combo("vocab_theme", list(vocab.SOURCES.items()))
        self.vocab_kind = self._combo("vocab_kind", list(vocab.KINDS.items()))
        self.vocab_opts.add(OptionRow("Words from", self.vocab_theme))
        self.vocab_opts.add(OptionRow("Sections", self.vocab_kind))
        self.vocab_words = self._text("vocab_words", "e.g. enormous: very big; fragile: easily broken", vocab.MAX_TEXT)
        self.vocab_words_row = self.vocab_opts.add(OptionRow("Your words and meanings", self.vocab_words))
        self._word_lists_button(self.vocab_words_row, "vocab_words")
        self._reading_hint("vocab_words", self.vocab_words_row, self.vocab_opts, "clues")
        self.vocab_words_hint = self.vocab_opts.add(Hint("Each as word: meaning, separated by ;"))
        self.vocab_note = self.vocab_opts.add(Hint())

    def _panel_clock(self):
        self.clock_opts = SubOptions()
        self.clock_task = self._combo("clock_task", list(clock.TASKS.items()))
        self.clock_opts.add(OptionRow("Clocks", self.clock_task))

    def _panel_read(self):
        """Reading in Japanese or Chinese: written across, or down in columns (縦書き)."""
        from inkengine import vertical
        self.read_opts = SubOptions()
        self.read_dir = self._combo("read_dir", list(vertical.DIRECTIONS.items()))
        self.read_opts.add(OptionRow("Writing direction", self.read_dir))

    def _panel_trace(self):
        from inkengine import vertical
        self.trace_opts = SubOptions()
        sources = [(k, v) for k, v in trace.SOURCES.items() if k != "strokes" or i18n.LANG in trace.STROKE_LANGS]
        self.trace_source = self._combo("trace_source", sources)
        self.trace_opts.add(OptionRow("Trace", self.trace_source))
        self.trace_dir = self._combo("trace_dir", list(vertical.DIRECTIONS.items()))
        self.trace_dir_row = self.trace_opts.add(OptionRow("Writing direction", self.trace_dir))
        self.trace_style = self._combo("trace_style", list(trace.LETTERS.items()))
        self.trace_opts.add(OptionRow("Letters", self.trace_style))
        self.trace_hand = self._combo("trace_hand", list(trace.HANDS.items()))
        self.trace_hand_row = self.trace_opts.add(OptionRow("Style", self.trace_hand))
        self.trace_text = self._text("trace_text", "e.g. cat, dog, sun, my name", 300)
        self.trace_text_row = self.trace_opts.add(OptionRow("Your words", self.trace_text))
        self._word_lists_button(self.trace_text_row, "trace_text")
        self._reading_hint("trace_text", self.trace_text_row, self.trace_opts, "words")
        self.trace_hint = self.trace_opts.add(Hint())

    def _panel_cross(self):
        self.cross_opts = SubOptions()
        self.cross_theme = self._combo("cross_theme", list(crossword.THEME_NAMES.items()))
        self.cross_opts.add(OptionRow("Words from", self.cross_theme))
        self.cross_words = self._text("cross_words", "e.g. cat: Says miaow; sun: Our nearest star", 2000)
        self.cross_words_row = self.cross_opts.add(OptionRow("Your words and clues", self.cross_words))
        self._word_lists_button(self.cross_words_row, "cross_words")
        self._reading_hint("cross_words", self.cross_words_row, self.cross_opts, "clues")
        self.cross_words_hint = self.cross_opts.add(Hint("Each as word: clue, separated by ; (a word without a clue gets ?)."))
        self.cross_note = self.cross_opts.add(Hint())

    # --- each pattern's own options: built when first wanted ------------------------------------------------------
    def __getattr__(self, name):
        """A pattern's control, label or hint read before its options were built: built now (sync(), presets, undo,
        projects and tests all read them by name)."""
        key = _PANEL_OF.get(name)
        if key is None or "_built" not in self.__dict__:
            raise AttributeError(name)
        self.build_panel(key)
        return self.__dict__[name]

    def build_panel(self, key):
        """A pattern's own options (PATTERN_PANELS), built the first time they're wanted, in their place in Design and
        showing the settings as they are; hidden until sync() shows them."""
        box = self._built.get(key)
        if box is not None:
            return box
        before = set(self._binds)
        getattr(self, f"_panel_{key}")()
        box = self.__dict__[f"{key}_opts"]
        order = list(PATTERN_PANELS)
        after = next((self._built[k] for k in order[order.index(key) + 1:] if k in self._built), self._panel_anchor)
        box.hide()
        self._panel_lay.insertWidget(self._panel_lay.indexOf(after), box)
        self._built[key] = box
        values = self.state.settings.to_dict()
        was, self._loading = self._loading, True
        try:
            for k in self._binds.keys() - before:
                self._binds[k][1](values[k])
        finally:
            self._loading = was
        if key in ("words", "cross"):   # the preview's note about the words (set_render_note)
            self.__dict__[f"{'ws' if key == 'words' else 'cross'}_note"].setText(self._render_note)
        self.panel_built.emit(key)
        return box

    def build_all(self):
        """Every pattern's options built, as they all were before 6.3 (for tests and walks over every control)."""
        for key in PATTERN_PANELS:
            self.build_panel(key)
        self.sync()

    def set_render_note(self, note):
        """What the preview found about the words (too long, left out...), for the word search's and crossword's."""
        self._render_note = note
        for key, name in (("words", "ws_note"), ("cross", "cross_note")):
            if key in self._built:
                self.__dict__[name].setText(note)

    def _sync_panels(self, s, mix_book):
        """The chosen pattern's options shown (built first, the first time), the others hidden."""
        for key, (gens, _names) in PATTERN_PANELS.items():
            want = s.gen in gens or (key == "maze" and mix_book)
            if key == "read":   # Writing direction: only where vertical writing is offered
                from inkengine import vertical
                want = want and i18n.LANG in vertical.LANGS
            box = self.build_panel(key) if want else self._built.get(key)
            if box is not None:
                box.setVisible(want)
                if want and hasattr(type(self), f"_sync_{key}"):
                    getattr(self, f"_sync_{key}")(s)

    def _sync_words(self, s):
        inklines = s.gen == "spelltest" and s.spell_kind == "bee" and s.bee_from == "words"   # a bee of Inkline's words
        self.ws_theme_row.setVisible(not inklines)
        self.ws_words_row.setVisible(s.ws_theme == "custom" and not inklines)
        self.ws_note.setVisible(bool(self.ws_note.text()) and s.gen == "words")

    def _sync_maze(self, s):
        self.maze_word_row.setVisible(s.maze_shape == "word")

    def _sync_maths(self, s):
        self.money_row.setVisible(s.maths_kind == "money")

    def _sync_bingo(self, s):
        self.bingo_theme_row.setVisible(s.bingo_kind == "words")
        self.bingo_words_row.setVisible(s.bingo_kind == "words" and s.bingo_theme == "custom")
        self.bingo_note.setText(bingo.note(s))
        self.bingo_note.setVisible(bool(self.bingo_note.text()))

    def _sync_crypto(self, s):
        self.crypto_text_row.setVisible(s.crypto_source == "custom")
        self.crypto_note.setText(cryptogram.note(s))
        self.crypto_note.setVisible(bool(self.crypto_note.text()))

    def _sync_ladder(self, s):
        self.ladder_note.setText(ladder.note(s))
        self.ladder_note.setVisible(bool(self.ladder_note.text()))

    def _sync_cal(self, s):
        self.cal_date_row.setVisible(s.cal_kind == "month")
        if self.cal_year.findData(s.cal_year) < 0 and planner.FIRST_YEAR <= s.cal_year <= planner.LAST_YEAR:
            was, self._loading = self._loading, True   # a year saved earlier, before this year's list: listed too
            self.cal_year.clear()
            for value, text in planner.year_choices(keep=s.cal_year):
                self.cal_year.addItem(tr(text), value)
            self.cal_year.set_value(s.cal_year)
            self._loading = was

    def _sync_lscwc(self, s):
        self.lscwc_note.setText(lscwc.note(s))
        self.lscwc_note.setVisible(bool(self.lscwc_note.text()))

    def _sync_speed(self, s):
        self.speed_note.setText(speed.note(s))
        self.speed_note.setVisible(bool(self.speed_note.text()))

    def _sync_draw(self, s):
        self.draw_text_row.setVisible(s.draw_source == "custom")
        self.draw_note.setText(drawread.note(s))
        self.draw_note.setVisible(bool(self.draw_note.text()))

    def _sync_coord(self, s):
        self.coord_answer_check.setVisible(s.coord_kind != "battle")

    def _sync_memory(self, s):
        self.memory_words_row.setVisible(s.memory_kind == "custom")
        backs_ok = not s.booklet and not s.poster and PANELS.get(s.sheet, 1) == 1   # as jobs.card_backs
        self.memory_backs_check.setEnabled(backs_ok)   # backs print with a single page or copies only
        self.memory_backs_check.setToolTip("" if backs_ok else tr(MEMORY_NO_BACKS))
        self.memory_backs_hint.setVisible(s.memory_backs and backs_ok)
        self.memory_no_backs_hint.setVisible(not backs_ok)
        self.memory_note.setText(memory.note(s))
        self.memory_note.setVisible(bool(self.memory_note.text()))

    def _sync_phonics(self, s):
        sounds = phonics.stage_sounds(phonics.stage_for(s.complexity, s))
        self.phonics_note.setText(tr("Sounds: {list}").format(list=i18n.join_list(sounds)))

    def _sync_blanks(self, s):
        self.blanks_text_row.setVisible(s.blanks_source == "custom")
        self.blanks_note.setText(blanks.note(s))
        self.blanks_note.setVisible(bool(self.blanks_note.text()))

    def _sync_vocab(self, s):
        self.vocab_words_row.setVisible(s.vocab_theme == "custom")
        self.vocab_words_hint.setVisible(s.vocab_theme == "custom")
        self.vocab_note.setText(vocab.note(s))
        self.vocab_note.setVisible(bool(self.vocab_note.text()))

    def _sync_cross(self, s):
        self.cross_words_row.setVisible(s.cross_theme == "custom")
        self.cross_words_hint.setVisible(s.cross_theme == "custom")
        self.cross_note.setVisible(bool(self.cross_note.text()))

    def _sync_trace(self, s):
        from inkengine import vertical
        squares = i18n.LANG in vertical.LANGS and s.trace_source != "strokes" and \
            not (i18n.LANG == "zh" and s.trace_source == "lower")
        self.trace_dir_row.setVisible(squares)   # (in Japanese and Chinese, where it's written in squares)
        self.trace_text_row.setVisible(s.trace_source == "words")
        self.trace_hand_row.setVisible(s.trace_style == "joined")
        hints = ([tr("Traces each child's name from Print → Copies and names, or else the name page's text.")]
                 if s.trace_source == "name" else []) + ([trace.note(s)] if trace.note(s) else [])
        self.trace_hint.setVisible(bool(hints))
        self.trace_hint.setText(" ".join(hints))

    def copies_typed(self):
        """The number in the Copies field, or None when it's empty."""
        try:
            return int(self.copies.text())
        except ValueError:
            return None

    # --- My word lists: a Word lists menu on each words field ---------------------------------------------------
    def _word_lists_button(self, row, key):
        """A Word lists menu on a words field's row, on its top line at the right (as All patterns… sits on the
        Pattern row's): a saved list to put in, Save these words as a list…, and My word lists…."""
        b = MenuPushButton("Word lists", "mini", "Put in one of your saved word lists, or save these words as one")
        menu = b.menu()
        menu.aboutToShow.connect(lambda m=menu, k=key: self._fill_word_lists_menu(m, k))
        row.layout().itemAt(0).layout().addWidget(b, 0, Qt.AlignmentFlag.AlignBottom)
        self.word_list_buttons[key] = b
        return b

    def _fill_word_lists_menu(self, menu, key):
        menu.clear()
        if not self.word_lists:
            none = menu.addAction(tr("No saved word lists yet"))
            none.setEnabled(False)
        for name in sorted(self.word_lists, key=str.lower):
            a = menu.addAction(name.replace("&", "&&"))
            a.triggered.connect(lambda _c=False, n=name: self.word_list_insert.emit(key, n))
        menu.addSeparator()
        menu.addAction(tr("Save these words as a list…"), lambda: self.word_list_save.emit(key))
        menu.addAction(tr("My word lists…"), self.word_lists_manage.emit)

    def word_field(self, key):
        """The text field a words setting is typed in (building its pattern's options if need be)."""
        return getattr(self, key)   # each is called after its setting

    def fill_class_lists(self, lists, selected=""):
        """The saved class lists in the drop-down, by name; selected: the one to show chosen."""
        self.class_lists = dict(lists)
        c = self.class_list
        c.blockSignals(True)
        c.clear()
        c.addItem(tr("Saved lists…") if lists else tr("No saved lists yet"), "")
        for n in sorted(lists, key=str.lower):
            c.addItem(n, n)
        c.setCurrentIndex(max(0, c.findData(selected)))
        c.setEnabled(bool(lists))
        c.blockSignals(False)
        self.class_list_del.setEnabled(bool(selected) and selected in lists)

    def _class_list_picked(self, _i):
        name = self.class_list.value() or ""
        self.class_list_del.setEnabled(bool(name))
        if name in self.class_lists:
            self.copies_names.setText(self.class_lists[name])

    def class_set(self):
        """Copies, Names and their switches, as a project keeps them."""
        text = self.copies_names.text().strip()   # spaces round the names, or only separators, don't count
        return {"copies": self.copies_count(), "names": text if jobs.parse_names(text, None) else "",
                "vary": self.copies_vary.isChecked(), "answers": self.copies_answers.isChecked(),
                "answer_book": self.copies_answer_book.isChecked()}

    def set_class_set(self, cs=None):
        """Put Copies, Names and their switches back (None: as on a fresh start)."""
        cs = cs or {}
        n = cs.get("copies", 1)
        self.copies.setText(str(n) if n > 1 else "")
        self._auto_name_line, self._name_line_done = False, False   # a project's names come with its own Name line
        try:
            self.copies_names.setText(cs.get("names", ""))
        finally:
            self._auto_name_line = True
        self.copies_vary.setChecked(cs.get("vary", True))
        self.copies_answers.setChecked(cs.get("answers", True))
        self.copies_answer_book.setChecked(cs.get("answer_book", False))
        self.class_list.setCurrentIndex(0)
        self.class_list_del.setEnabled(False)
        self.sync()

    def class_set_view(self):
        """The class set Print and Save PDF would make (for the preview's copy pager), or None without one."""
        from .classset import ClassSet
        if not self.shown(self.copies_row):
            return None
        names = self.copies_names_list()
        cs = ClassSet(count=len(names) if names else self.copies_count(), vary=self.copies_vary.isChecked(),
                      answers=self.copies_answers.isChecked(), names=names,
                      answer_book=self.copies_answer_book.isChecked(), levels=self.copies_levels_list())
        return cs if cs.active else None   # one name is a class set too: it goes on the page

    def copies_names_list(self):
        """The names typed for a class set: they replace Copies, but only with somewhere to write them (the Name
        line, or a sticker chart's own)."""
        return jobs.parse_names(self.copies_names.text()) if jobs.takes_names(self.state.settings) else []

    def copies_levels_list(self):
        """Each name's own age level ("" for the page's), as copies_names_list() gives the names."""
        return [lv for _n, lv in jobs.parse_class(self.copies_names.text())] if jobs.takes_names(self.state.settings) else []

    def copies_count(self):
        """The copies asked for: 1 when the field is empty or not a number, at most MAX_COPIES."""
        try:
            return max(1, min(MAX_COPIES, int(self.copies.text())))
        except ValueError:
            return 1

    def _only_note(self, s, photo_book):
        """What Print and Save PDF will do with the pages typed, or what's wrong with them."""
        from . import jobs
        pages = book.photo_book_pages(s, self.state.photos) if photo_book else book.book_pages(s)
        try:
            picked = jobs.parse_pages(self.only_pages.text(), pages)
        except ValueError as why:
            return str(why)
        what = jobs.describe_pages(picked, len(pages))
        if s.fold:
            sheets = jobs.fold_sheets(picked, len(book.fold_pages(pages)))
            names = jobs.describe_pages(sheets, 0, sheets=True)
            return (tr("Prints {sheets}, both sides: they hold {what}.") if len(sheets) > 1 else
                    tr("Prints {sheets}, both sides: it holds {what}.")).format(sheets=names, what=what)
        return tr("Prints and saves {what} of {n}.").format(what=what, n=len(pages))

    def set_margin_warning(self, text):
        self.margin_hint.setText(text)
        self.margin_hint.setVisible(bool(text))

    # --- controls bound to a setting ----------------------------------------------------------------
    def _panels_picked(self, _i=None):
        if self._loading:
            return
        self.state.update(panel_gens=",".join(c.value() for _row, c in self.panel_combos))
        self.changed.emit("panel_gens")

    # --- Reading level: under each field where a page's own words or sentences are typed (readability.py) ----------
    def _reading_hint(self, key, row, panel, kind):
        """A note under a field, saying how hard its text is to read for the age chosen (update_reading). kind:
        "sentences", "blanks" (words and sentences with [the word] in brackets), "clues" (word: clue) or "words"."""
        self._reading_hints = getattr(self, "_reading_hints", {})
        hint = Hint()
        hint.hide()
        if panel is not None:
            panel.add(hint)
        self._reading_hints[key] = (hint, row, kind)
        return hint

    def update_reading(self):
        for key, (hint, row, kind) in getattr(self, "_reading_hints", {}).items():
            control = self.text_box_text if key == "text_box_text" else self._binds[key][0]
            note = reading_note(control.text(), kind, self.state.settings.age) if not row.isHidden() else ""
            hint.setText(note)
            hint.setVisible(bool(note))

    def _bind(self, key, control, read, write, signal):
        self._binds = getattr(self, "_binds", {})
        self._binds[key] = (control, write)

        def on_change(*_a):
            if self._loading:
                return
            self.state.update(**{key: read()})
            self.changed.emit(key)
        signal.connect(on_change)

    def _combo(self, key, options):
        c = combo(options, key=key)
        self._bind(key, c, c.value, c.set_value, c.currentIndexChanged)
        return c

    def _text(self, key, placeholder, max_length):
        e = line_edit(placeholder=placeholder, max_length=max_length)
        self._bind(key, e, e.text, e.setText, e.textChanged)
        return e

    def _check(self, key, text):
        c = check(text)
        self._bind(key, c, c.isChecked, c.setChecked, c.toggled)
        return c

    def _slider(self, key, text, lo, hi, fmt=str):
        row, s = slider_row(text, lo, hi, lo, fmt)
        self._bind(key, s, s.value, lambda v, s=s, row=row: (s.setValue(int(v)), row.update_value()), s.valueChanged)
        return row

    # --- from the state ------------------------------------------------------------------------------
    def load(self):
        """Put every control to the state's settings (start, presets, remembered settings)."""
        self._loading = True
        try:
            s = self.state.settings.to_dict()
            for key, (_control, write) in self._binds.items():
                write(s[key])
            self.load_crop()
        finally:
            self._loading = False
        self.sync()

    def load_crop(self):
        ph = self.state.photo
        was, self._loading = self._loading, True
        self.zoom.setValue(int(ph.zoom) if ph else 100)
        self.panx.setValue(int(ph.panx) if ph else 0)
        self.pany.setValue(int(ph.pany) if ph else 0)
        self._loading = was

    def fill_presets(self, saved, selected=""):
        self._loading = True
        c = self.preset
        c.clear()
        c.addItem(tr("Choose a preset…"), "")
        c.addItem(tr("— Built-in —"), None)
        c.model().item(c.count() - 1).setEnabled(False)
        for n in BUILTIN_PRESETS:
            c.addItem(tr(n), f"b:{n}")
        if saved:
            c.addItem(tr("— Saved —"), None)
            c.model().item(c.count() - 1).setEnabled(False)
            for n in sorted(saved, key=str.lower):
                c.addItem(n, f"s:{n}")
        c.setCurrentIndex(max(0, c.findData(selected)))
        self.preset_del.setEnabled(selected.startswith("s:"))
        self.preset_share_btn.setEnabled(selected.startswith("s:"))
        self._loading = False

    def _preset_picked(self, _i):
        v = self.preset.value() or ""
        self.preset_del.setEnabled(v.startswith("s:"))
        self.preset_share_btn.setEnabled(v.startswith("s:"))
        if v:
            self.preset_chosen.emit(v[0], v[2:])

    def fill_photos(self):
        self._loading = True
        lst, st = self.photo_list, self.state
        lst.clear()
        row_h = 46
        for i, ph in enumerate(st.photos):
            item = QListWidgetItem()
            item.setToolTip(ph.name)
            item.setData(Qt.ItemDataRole.AccessibleTextRole, tr("Photo {n}: {name}").format(n=i + 1, name=ph.name))
            item.setSizeHint(QSize(0, row_h))
            lst.addItem(item)
            row = QWidget()
            rl = QHBoxLayout(row)
            rl.setContentsMargins(4, 4, 4, 4)
            rl.setSpacing(6)
            thumb = QLabel()
            thumb.setPixmap(QPixmap.fromImage(ph.image.scaled(36, 36, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                                              Qt.TransformationMode.SmoothTransformation).copy(0, 0, 36, 36)))
            thumb.setFixedSize(36, 36)
            rl.addWidget(thumb)
            nm = _Elided(f"{i + 1}. {ph.name}")
            nm.setObjectName("photoName")
            rl.addWidget(nm, 1)
            for txt, tip, key, fn, off in (
                    ("↑", "Move up", "Alt+↑", lambda _c=False, i=i: self.photo_moved.emit(i, -1), i == 0),
                    ("↓", "Move down", "Alt+↓", lambda _c=False, i=i: self.photo_moved.emit(i, 1), i == len(st.photos) - 1),
                    ("✕", "Remove", "Delete", lambda _c=False, i=i: self.photo_removed.emit(i), len(st.photos) < 2)):
                b = button(txt, "mini")
                b.setToolTip(f"{tr(tip)} ({key})")   # as the page list's
                b.setAccessibleName(tr(tip))
                b.setEnabled(not off)
                b.clicked.connect(fn)
                b.clicked.connect(lambda _c=False: self.photo_list.setFocus())   # the keys work straight after
                rl.addWidget(b)
            lst.setItemWidget(item, row)
        _fit_rows(lst, row_h, 260)   # as tall as its photos, up to 260 px (2.x's list), then it scrolls
        lst.setCurrentRow(st.sel)
        n = len(st.photos)
        self.photo_count.setText(tr("1 photo") if n == 1 else tr("{n} photos").format(n=n))
        if n:
            nm = st.photo.name if st.photo else ""
            self.src.setText(tr("{n} photos · editing {name}").format(n=n, name=nm) if n > 1 else nm)
        else:
            self.src.setText(tr("Drop images anywhere, paste one, or"))
        self.src.setProperty("named", "true" if n else "false")   # the name in bold ink, as 2.x's <strong>
        self.src.style().unpolish(self.src)
        self.src.style().polish(self.src)
        self._loading = False

    def fill_pages(self):
        """The booklet's pages, when it's built page by page: a row each, as the photo book's photo list."""
        self._loading = True
        lst, st = self.page_list, self.state
        pl = st.settings.page_list or []
        cx = st.settings.complexity
        lst.clear()
        self._thumb_rows = []
        row_h = 60   # two lines: the name doesn't fit beside four buttons in the sidebar's width
        for i, p in enumerate(pl):
            gen = p.get("gen") if p.get("gen") in NAMES else st.settings.gen
            detail = _page_detail(gen, p)
            name = pattern_name(gen, st.settings, p)
            text = f"{i + 1}. {tr(name)}{f' · {detail}' if detail else ''} · {p.get('complexity', cx)}/10"
            if p.get("answer", True) is False and st.settings.key and has_answer(gen, _own_settings(st.settings, p)):
                text += " · " + tr("no answer")
            item = QListWidgetItem()
            item.setToolTip(text + ("\n" + tr("Words: {words}").format(words=p["ws_words"])
                                    if gen in WORD_GENS and p.get("ws_theme") == "custom" and p.get("ws_words") else ""))
            item.setData(Qt.ItemDataRole.AccessibleTextRole, tr("Page {text}").format(text=text))
            item.setSizeHint(QSize(0, row_h))
            lst.addItem(item)
            row = QWidget()
            rl = QHBoxLayout(row)
            rl.setContentsMargins(4, 4, 4, 4)
            rl.setSpacing(6)
            slot = QWidget()   # a 36 px slot, as the photo list's, with the page centred in it
            slot.setFixedSize(36, 36)
            sl = QHBoxLayout(slot)
            sl.setContentsMargins(0, 0, 0, 0)
            thumb = QLabel()
            thumb.setObjectName("pageThumb")
            sl.addWidget(thumb, 0, Qt.AlignmentFlag.AlignCenter)
            self._thumb_rows.append(thumb)
            rl.addWidget(slot)
            right = QVBoxLayout()
            right.setContentsMargins(0, 0, 0, 0)
            right.setSpacing(theme.LABEL_GAP)
            nm = _Elided(text)
            nm.setObjectName("pageName")
            right.addWidget(nm)
            btns = QHBoxLayout()
            btns.setContentsMargins(0, 0, 0, 0)
            btns.setSpacing(6)
            right.addLayout(btns)
            rl.addLayout(right, 1)
            full = len(pl) >= MAX_BOOK_PAGES
            for txt, tip, key, fn, off in (
                    ("↑", "Move up", "Alt+↑", lambda _c=False, i=i: self.book_page_moved.emit(i, -1), i == 0),
                    ("↓", "Move down", "Alt+↓", lambda _c=False, i=i: self.book_page_moved.emit(i, 1), i == len(pl) - 1),
                    ("❐", "Duplicate with a new design", "Ctrl+D", lambda _c=False, i=i: self.book_page_copied.emit(i), full),
                    ("✕", "Remove", "Delete", lambda _c=False, i=i: self.book_page_removed.emit(i), len(pl) < 2)):
                b = button(txt, "mini")
                b.setToolTip(f"{tr(tip)} ({key})")
                b.setAccessibleName(tr(tip))
                b.setEnabled(not off)
                b.clicked.connect(fn)
                # the list is filled again (this button goes): the focus goes back to the list, so the keys named
                # in the tooltip work straight after a click
                b.clicked.connect(lambda _c=False: self.page_list.setFocus())
                btns.addWidget(b)
            btns.addStretch(1)
            lst.setItemWidget(item, row)
        _fit_rows(lst, row_h, 220)   # room under it for Change this page
        lst.setCurrentRow(st.book_sel if pl else -1)
        self.refresh_thumbs()
        n = len(pl)
        self.page_count.setText(tr("1 design page") if n == 1 else tr("{n} design pages").format(n=n))
        self.page_add.setEnabled(0 < n < MAX_BOOK_PAGES)
        self.page_add.setToolTip(tr("A booklet has at most {n} design pages").format(n=MAX_BOOK_PAGES) if n >= MAX_BOOK_PAGES
                                 else tr("Add a page like the last one, with a new design"))
        self._loading = False

    def _page_key(self, what):
        """A page-list shortcut on the selected page: whatever its row's button would do (and nothing where that
        button is off: the first page can't move up, the last page can't be removed)."""
        pl, i = self.state.settings.page_list or [], self.page_list.currentRow()
        if not self.state.listing or not 0 <= i < len(pl):
            return
        if what == "up" and i > 0:
            self.book_page_moved.emit(i, -1)
        elif what == "down" and i < len(pl) - 1:
            self.book_page_moved.emit(i, 1)
        elif what == "copy" and len(pl) < MAX_BOOK_PAGES:
            self.book_page_copied.emit(i)
        elif what == "remove" and len(pl) > 1:
            self.book_page_removed.emit(i)
        self.page_list.setFocus()   # the list is filled again: keep the keys working on the page that moved

    def _photo_key(self, d):
        """A photo-list shortcut on the selected photo: remove it (d = 0) or move it up or down (where its row's
        button would)."""
        n, i = len(self.state.photos), self.photo_list.currentRow()
        if not 0 <= i < n:
            return
        if d == 0 and n > 1:
            self.photo_removed.emit(i)
        elif d and 0 <= i + d < n:
            self.photo_moved.emit(i, d)
        self.photo_list.setFocus()

    def show_selected_page(self):
        """Highlight the page being edited, without filling the list again (a drag may be starting on it)."""
        if self.page_list.currentRow() != self.state.book_sel:
            was, self._loading = self._loading, True
            self.page_list.setCurrentRow(self.state.book_sel)
            self._loading = was

    def refresh_thumbs(self):
        """Each row's picture of its page: from the cache, or a blank page until it's drawn in the background."""
        st = self.state
        rows = getattr(self, "_thumb_rows", [])
        self._thumb_keys = {}
        if not st.listing or not rows:
            return
        s = st.settings
        designs = [p for p in book.book_pages(s) if p.kind == "design"]
        w, h = thumbs.thumb_size(s)
        for i, (label, spec) in enumerate(zip(rows, designs)):
            k = thumbs.key(s, spec)
            self._thumb_keys.setdefault(k, []).append(i)
            label.setFixedSize(w + 2, h + 2)   # the page and its 1 px edge: at most the 36 px slot
            img = self.thumbs.get(k)
            label.setPixmap(QPixmap.fromImage(img) if img is not None else QPixmap())
        self._designs = designs[:len(rows)]
        self._request_visible_thumbs()

    def _request_visible_thumbs(self, *_args):
        """Draw the pictures of the rows that can be seen (and a few either side), nearest the selected page first:
        a long booklet doesn't draw forty pictures at once when it opens; scrolling draws the rest."""
        designs = getattr(self, "_designs", [])
        if not designs or not self.state.listing:
            return
        lst, n = self.page_list, len(designs)
        top = lst.indexAt(QPoint(4, 2)).row()
        bottom = lst.indexAt(QPoint(4, lst.viewport().height() - 2)).row()
        sel = max(0, min(n - 1, self.state.book_sel))
        if top < 0:   # not laid out yet: around the selected page
            top, bottom = sel - 3, sel + 3
        elif bottom < 0:
            bottom = n - 1
        lo, hi = max(0, top - THUMB_MARGIN), min(n - 1, bottom + THUMB_MARGIN)
        order = sorted(range(lo, hi + 1), key=lambda i: (not top <= i <= bottom, abs(i - sel)))
        self.thumbs.request(self.state.settings, [designs[i] for i in order])

    def _thumb_ready(self, k):
        rows = getattr(self, "_thumb_rows", [])
        img = self.thumbs.get(k)
        for i in getattr(self, "_thumb_keys", {}).get(k, []):
            if img is not None and i < len(rows):
                rows[i].setPixmap(QPixmap.fromImage(img))

    def sync(self, view=None):
        """Show what applies and fill in the live values (2.x's syncOutputs)."""
        s = self.state.settings
        make = s.mode == "make"
        self.make_panel.setVisible(make)
        self.photo_panel.setVisible(not make)
        for b in (self.new_design, self.more_btn):   # in the toolbar: designs are made up, not a photo's
            b.setEnabled(make)
        self._match_page(s)
        if make:
            self._fill_gallery(s)
        listing = s.booklet and bool(s.page_list)   # built page by page: Design edits the selected page
        if not self.page_editor.isHidden():
            if listing and make:
                self._editing_title()
            else:   # no page to change any more (back to a quick booklet, a photo): Create's controls go home
                self.back_to_pages()
        mix_book = s.booklet and s.mix and not listing
        hint = "" if mix_book else complexity_hint(s)
        self.complexity_hint.setText(tr(hint) if hint else "")
        self.complexity_hint.setVisible(bool(hint))
        self.age_hint.setVisible(s.age != "any")
        # a sticker chart or certificate has its own Name line (class names go there): the page's would do nothing
        own_line = make and not s.booklet and s.gen in WRITES_NAME
        self.name_line_check.setVisible(not own_line)
        if not own_line and self._names_were_own and not s.name_line and self._auto_name_line and not self._name_line_done:
            QTimer.singleShot(0, self, self._names_typed)   # names typed on a sticker chart: now they need the line
        sheet_ok = make and not s.booklet and not s.poster and not s.testpage   # single designs only
        arranging = make and self.state.arranging and not s.testpage   # a page arranged by hand: its boxes instead
        self.sheet_row.setVisible(sheet_ok)
        n_panels = PANELS.get(s.sheet, 1) if sheet_ok and not arranging else 1
        self.sheet_opts.setVisible(n_panels > 1)
        gens = sheet_gens(s) + ["words", "maze", "dots"]
        was, self._loading = self._loading, True
        for k, (row, c) in enumerate(self.panel_combos):
            row.setVisible(k + 1 < n_panels)
            c.set_value(gens[k + 1])
        self._loading = was
        self._sync_panels(s, mix_book)
        self.pack_words_row.setVisible(s.pack_theme == "spelling")
        spelling = s.pack_theme == "spelling"
        what = (tr("Look, say, cover, write, check, a word search, missing letters and a crossword of your words, then "
                   "a spelling test, for {age}.")
                if spelling else
                tr("Twelve of these sight words to look, say, cover, write and check, in a word search, with missing "
                   "letters and in a crossword, then a spelling test, for {age}.") if s.pack_theme in pack.SIGHT else
                tr("Maths, handwriting, a crossword, a word search and a maze, for {age}."))
        ready = not spelling or bool(pack.spelling_list(s.pack_words))
        self._show_pack_days(s)
        if pack.chosen_days(s.pack_days):   # the teacher's own week: say which sheets, in order
            what = tr("This week: {days}, for {age}.").replace("{days}", ", ".join(
                tr(pack.day_name(g, self._pack_spelling(s))) for g in pack.chosen_days(s.pack_days)))   # as written (German nouns keep capitals)
        age = tr(ages.AGES_IN_TEXT[s.age if s.age in ages.EXTRAS else pack.DEFAULT_AGE])
        hint = what.format(age=age) if ready else tr("Type this week's spelling words to make the pack.")
        weeks = term.weeks_for(s) if s.pack_weeks > 1 else 1
        if s.pack_weeks > 1:   # a term: the weeks, each a little harder, then what's in a week
            self.pack_words.setPlaceholderText(tr("e.g. cat, hat, mat; sun, fun, run (a ; between weeks)"))
            if ready:
                hint = (tr("{n} weeks, each a little harder than the last, with new words every week.").format(n=weeks)
                        + " " + hint)
                if spelling and weeks < s.pack_weeks:
                    hint += " " + tr("Put a ; between the weeks' words for more weeks.")
            else:
                hint = tr("Type each week's spelling words, with a ; between the weeks.")
        else:
            self.pack_words.setPlaceholderText(tr("e.g. because, friend, said, which"))
        self.pack_hint.setText(hint)
        self.pack_btn.setText(tr("Make a week of worksheets") if weeks == 1 else
                              tr("Make {n} weeks of worksheets").format(n=weeks))
        self.pack_btn.setToolTip(tr("Five worksheets with answers, set for the age under Age (Undo brings back what you had)")
                                 if weeks == 1 else
                                 tr("Five worksheets a week with answers, getting harder week by week, in one booklet "
                                    "(Undo brings back what you had)"))
        self.pack_btn.setEnabled(ready)
        self.pack_preview_btn.setEnabled(ready)
        cbn_ok = s.gen in cbn.CBN_GENS or mix_book   # the patterns colour by number works on
        self.cbn_check.setVisible(cbn_ok)
        self.cbn_opts.setVisible(s.cbn and cbn_ok)
        if s.gen == "name" and s.name_bg in ("none", "flow"):
            note = "Flow lines and plain pages enclose few spaces: choose Woven tiles or Contours around the letters for more to colour."
        else:
            note = CBN_PATTERN_NOTE
        self.cbn_note.setText(tr(note))
        page = self.state.book_page if listing else None
        self.design_number = page.get("seed", s.seed) if page else s.seed
        self.new_design.setToolTip(tr("New design (Ctrl+N)") + "\n" + tr("Design number {n}. Right-click to copy it.")
                                   .format(n=self.design_number))
        self.design_note.setVisible(page is not None or arranging)
        # Arrange the page: the booklet page being changed (on the Booklet page, Change this page); a single page has
        # On the sheet → Free layout
        self.arrange_row.setVisible(make and not arranging and not s.testpage and page is not None and not s.poster
                                    and not self.page_editor.isHidden())
        self.arrange_opts.setVisible(arranging)
        self.arrange_stop_row.setVisible(arranging and listing)
        if arranging:
            self._sync_arrange(s)
        answers = page is not None and s.key and has_answer(s.gen, s)
        self.page_answer_check.setVisible(answers)
        if answers:
            was, self._loading = self._loading, True
            self.page_answer_check.setChecked(page.get("answer", True) is not False)
            self._loading = was
        if page is not None:
            self.design_note.setText(tr("Editing page {i} of {n} of the booklet. Line weight and border apply to every "
                                        "page.").format(i=self.state.book_sel + 1, n=len(s.page_list)))
        if arranging:
            items = self.state.layout
            designs = [k for k, it in enumerate(items) if it.get("kind") == "design"]
            if designs and self.state.design_item is not None:
                self.design_note.setText(tr("These options change design {i} of {n} on the page. Choose another on the "
                                            "preview to change it.").format(i=designs.index(self.state.design_sel) + 1,
                                                                            n=len(designs)))
            else:
                self.design_note.setText(tr("No designs on the page: Add puts one there, with these options."))
        self.book_opts.setVisible(s.booklet)
        for w in (self.pages_row, self.ramp_check, self.mix_check, self.pages_edit_btn):
            w.setVisible(not listing)
        for w in (self.pages_quick_btn, self.page_count_row, self.page_list, self.page_list_hint, self.page_change_row):
            w.setVisible(listing)
        self.pbook_opts.setVisible(s.photobook)
        self.pcbn_opts.setVisible(s.style == "cbn")
        self.pnono_opts.setVisible(s.style == "nono")
        self.pdots_opts.setVisible(s.style == "dots")
        for key, row in self.photo_sliders.items():
            row.setVisible(s.style in PHOTO_SLIDERS[key])
        self.invert_check.setVisible(s.style != "cbn")   # colour by number reads the photo's colours, not its tones
        self._place_text_section(make)
        self.goal_row.setVisible(make)   # a photo has no learning goal
        self.goal_hint.setVisible(make and bool(s.curriculum))
        if make and s.curriculum:
            self.goal_hint.setText(curriculum.goal_hint(single_page(s), s))
        self.poster_opts.setVisible(s.poster)
        if s.poster:
            from inkengine.poster import size_note
            self.poster_size.setText(size_note(s))
        is_book = make and s.booklet and not s.poster
        is_pbook = not make and s.photobook and bool(self.state.photos) and not s.poster
        self.fold_check.setVisible(is_book or is_pbook)
        fold = s.fold and (is_book or is_pbook)
        self.fold_hint.setVisible(fold)
        if fold:
            pages = book.photo_book_pages(s, self.state.photos) if is_pbook else book.book_pages(s)
            n = len(pages)
            padded = -(-n // 4) * 4
            half = book.half_geometry(s)
            blanks = padded - n
            extra = (" " + (tr("({n} blank pages added at the end)") if blanks > 1 else
                            tr("(1 blank page added at the end)")).format(n=blanks)) if blanks else ""
            sheets = (tr("{n} sheets") if padded > 4 else tr("1 sheet")).format(n=padded // 4)
            self.fold_hint.setText(tr("{n} pages of {w} × {h} in → {sheets}").format(n=n, w=f"{half.w:g}", h=f"{half.h:g}",
                                                                                   sheets=sheets) + extra + ". " +
                                   tr("Print double-sided, flipping on the short edge. Stack the sheets in order, fold "
                                      "in half, staple along the fold."))
        self.testpage_hint.setVisible(s.testpage)
        multi = (is_book or is_pbook) and not s.testpage
        single = not multi and not s.poster and not s.testpage and (make or bool(self.state.photos))
        books = is_book and not s.testpage   # a class set of booklets: each child their own
        shown = single or books
        names = self.copies_names_list() if shown else []
        typed_names = jobs.parse_names(self.copies_names.text()) if shown else []
        n = len(names) if names else self.copies_count() if shown else 1
        for row in (self.copies_row, self.copies_names_row, self.class_list_row, self.class_list_save_row,
                    self.class_list_import_row):
            row.setVisible(shown)
        levels = self.copies_levels_list() if names else []
        levelled = any(levels)
        self.copies.setEnabled(not names)   # the names say how many
        self.copies.setPlaceholderText(str(min(len(names), MAX_COPIES)) if names else "1")
        # a booklet's pages each vary in their own way (and it has its own answer pages)
        can_vary, vary_note = (True, "") if books else jobs.copies_vary(s)
        typed = self.copies_typed()
        off = not names and typed is not None and typed != n   # 0 or over the most: say what will print instead
        unnamed = bool(typed_names) and not names   # names typed, but no Name line to write them on
        always = jobs.always_vary(s)   # bingo: alike cards would all win at once, so there's nothing to choose
        self.copies_vary.setVisible(shown and can_vary and n > 1 and not always)
        keyed = single and n > 1 and jobs.copies_have_answers(s)
        self.copies_answers.setVisible(keyed)
        book_keys = books and n > 1 and s.key
        self.copies_answer_book.setVisible(book_keys)
        self.copies_hint.setVisible(shown and (n > 1 or off or unnamed or bool(names)))
        if shown and (n > 1 or off or unnamed or names):
            vary = can_vary and (self.copies_vary.isChecked() or always)
            parts = [tr("Copies go from 1 to {top}.").format(top=MAX_COPIES)] if off else []
            if unnamed:
                parts.append(tr('To write the names on the booklets, turn on Add a "Name ______" line under Page text.')
                             if books else
                             tr('To write the names on the copies, turn on Add a "Name ______" line under Page text.'))
            # whole sentences, so each language can phrase them (and agree them with booklet or copy) its own way
            if names:
                many = len(jobs.parse_names(self.copies_names.text(), None)) > MAX_COPIES
                if n == 1:
                    sentence = tr("Print and Save PDF make 1 booklet, for the name.") if books else \
                        tr("Print and Save PDF make 1 copy, for the name.")
                elif books:
                    sentence = (tr("Print and Save PDF make {n} booklets, one for each name (the first {top}), each with "
                                   "its own designs (the first is the one shown).") if vary and many else
                                tr("Print and Save PDF make {n} booklets, one for each name, each with its own designs "
                                   "(the first is the one shown).") if vary else
                                tr("Print and Save PDF make {n} booklets, one for each name (the first {top}).") if many
                                else tr("Print and Save PDF make {n} booklets, one for each name."))
                else:
                    sentence = (tr("Print and Save PDF make {n} copies, one for each name (the first {top}), each with "
                                   "its own design (the first is the one shown).") if vary and many else
                                tr("Print and Save PDF make {n} copies, one for each name, each with its own design "
                                   "(the first is the one shown).") if vary else
                                tr("Print and Save PDF make {n} copies, one for each name (the first {top}).") if many
                                else tr("Print and Save PDF make {n} copies, one for each name."))
                parts.append(sentence.format(n=n, top=MAX_COPIES))
                if books:
                    parts.append(tr("Each name goes on its booklet's cover and Name lines, and heads its answers in "
                                    "the teacher's book.") if book_keys and self.copies_answer_book.isChecked() else
                                 tr("Each name goes on its booklet's cover, Name lines and answer pages."))
            elif n == 1:
                parts.append(tr("Print and Save PDF make 1 booklet.") if books else tr("Print and Save PDF make 1 copy."))
            elif books:
                parts.append((tr("Print and Save PDF make {n} booklets, each with its own designs (the first is the one "
                                 "shown).") if vary else tr("Print and Save PDF make {n} booklets, all alike.")).format(n=n))
            else:
                parts.append((tr("Print and Save PDF make {n} copies, each with its own design (the first is the one "
                                 "shown).") if vary else tr("Print and Save PDF make {n} copies, all alike.")).format(n=n))
            if levelled:
                parts.append(tr("Names with a level, such as Ava (4-6), get their booklet at that level.") if books else
                             tr("Names with a level, such as Ava (4-6), get their copy at that level."))
            if vary_note and (vary or not can_vary):
                parts.append(tr(vary_note))
            if book_keys and self.copies_answer_book.isChecked() and not names:
                parts.append(tr("The answers follow them all, in a teacher's book: each booklet is numbered to match."))
            if keyed and self.copies_answers.isChecked():
                parts.append(tr("Answer pages follow, one for each level.") if not vary and len(set(levels)) > 1 else
                             tr("One answer page follows.") if not vary else
                             tr("Answer pages follow, each labelled with its copy's name.") if names else
                             tr("Answer pages follow, and each copy is numbered to match them."))
            text = " ".join(parts)
            self.copies_hint.setText(text)
        self.copy_pager.setVisible(shown and n > 1)
        self.only_row.setVisible(multi)
        self.only_hint.setVisible(multi and bool(self.only_pages.text().strip()))
        if multi and self.only_pages.text().strip():
            self.only_hint.setText(self._only_note(s, is_pbook))
        if view is not None:
            self.pager.set_text(view.label)
            self.ppager.set_text(view.label)
            self.copy_pager.set_text(view.copy_label)
            p = view.pages[view.index] if view.pages and view.kind == "booklet" else None
            key = p.idx if p is not None and p.kind == "design" else "cover" if p is not None and p.kind == "cover" else None
            self.page_new.setEnabled(key is not None and not s.fold)
            # built page by page, a page's New design is Design's own button; the cover keeps its New cover art
            self.page_new.setVisible(not listing or key == "cover")
            self.page_new.setToolTip(tr("Turn off fold-and-staple to pick a single page") if s.fold else
                                     tr("Answer pages follow their puzzles") if key is None else "")
            self.page_new.setText(tr("New cover art") if p is not None and p.kind == "cover" else tr("New design for this page"))
            seeds = s.page_seeds or {}
            self.page_orig.setVisible(key is not None and (key in seeds or str(key) in seeds) and not s.fold
                                      and (not listing or key == "cover"))
            self.current_key = key
        # the footer's buttons: PNG isn't for posters; SVG suits designs and the vector photo styles
        poster = s.poster and not s.testpage
        self.png_btn.setEnabled(not poster)
        vector = not make and s.style in photo.VECTOR_STYLES
        self.svg_btn.setEnabled((make or vector) and not s.testpage and not fold)
        self.save_tips(s)
        self.update_reading()
        self.synced.emit()

    def _sync_arrange(self, s):
        """Arrange's options: the selected text box's, and what Add can still add (one title, one Name line)."""
        items = self.state.layout
        k = self.state.layout_sel
        item = items[k] if 0 <= k < len(items) else None
        text = item is not None and item.get("kind") == "text"
        self.text_box_opts.setVisible(text)
        kind = item.get("kind") if item is not None else None
        self.picture_box_opts.setVisible(kind == "picture")
        self.image_box_opts.setVisible(kind == "image")
        if kind in ("picture", "image"):
            was, self._loading = self._loading, True
            for i in range(self.picture_box_picture.count()):   # the pictures' names, in the language shown
                word = pictures.word(self.picture_box_picture.itemData(i), i18n.LANG)
                self.picture_box_picture.setItemText(i, word[:1].upper() + word[1:])
            if kind == "picture":
                self.picture_box_picture.set_value(item.get("picture", arrange.PICTURE))
            else:
                self.image_box_style.set_value(item.get("style", arrange.IMAGE_STYLE))
                self.image_box_brightness.setValue(int(item.get("brightness", Settings.brightness)))
                self.image_box_contrast.setValue(int(item.get("contrast", Settings.contrast)))
            self._loading = was
        if text:
            was, self._loading = self._loading, True
            if self.text_box_text.text() != item.get("text", ""):
                self.text_box_text.setText(item.get("text", ""))
            self.text_box_size.set_value(min(TEXT_SIZES, key=lambda n: abs(n - item.get("size", arrange.TEXT_SIZE))))
            self.text_box_align.set_value(item.get("align", "start"))
            self.text_box_bold.setChecked(bool(item.get("bold")))
            self._loading = was
        full = len(items) >= arrange.MAX_ITEMS
        kinds = {it.get("kind") for it in items}
        many = len(arrange.images(items)) >= arrange.MAX_IMAGES
        for kind, a in self.arrange_add_actions.items():
            a.setEnabled(not full and not (kind in ("title", "name") and kind in kinds) and not (kind == "image" and many))
        self.arrange_add_actions["image"].setToolTip(
            tr("A page holds up to {n} of your own pictures.").format(n=arrange.MAX_IMAGES) if many else "")
        self.arrange_add_btn.setToolTip(tr("A page holds up to {n} boxes.").format(n=arrange.MAX_ITEMS) if full else
                                        tr("Add a design, text, a line or a picture to the page"))
        rtl = arrange.rtl()   # Left and Right as they are on the page: a text box's start is its right in Arabic
        for i, value in enumerate(("start", "center", "end")):
            self.text_box_align.setItemText(i, tr({"start": "Right" if rtl else "Left", "center": "Centre",
                                                   "end": "Left" if rtl else "Right"}[value]))

    def save_tips(self, s):
        """The footer's save buttons' tooltips, with the shortcut each has (Ctrl+E saves Edit → Settings' format)."""
        fmt = getattr(self, "save_format", "pdf")
        make = s.mode == "make"
        # the footer's three shortcuts: a photo makes up no new design, but opens another photo
        self.keys.setText(tr("Ctrl+P print · Ctrl+N new design · ← → pages") if make else
                          tr("Ctrl+P print · Ctrl+O open image · ← → pages"))
        self.keys.setMinimumWidth(self.keys.sizeHint().width())   # on one line: the status message wraps instead
        self.pdf_btn.setToolTip(tr("Save PDF (Ctrl+E)") if fmt == "pdf" else
                                tr("Save PDF (Ctrl+Shift+E)") if fmt == "png" else tr("Save PDF"))
        self.png_btn.setToolTip(tr("Posters save as PDF (one page per sheet) or print directly")
                                if s.poster and not s.testpage else
                                tr("Save PNG (Ctrl+E)") if fmt == "png" else tr("Save PNG (Ctrl+Shift+E)"))
        vector = not make and s.style in photo.VECTOR_STYLES
        tips = {"engrave": tr("Engraving lines save as vector paths, for laser engravers and plotters"),
                "stipple": tr("Stippling dots save as vector circles, for laser engravers and plotters"),
                "nono": tr("Photo nonograms save as vector lines and text, for editing in Inkscape"),
                "dots": tr("Photo dot-to-dots save as vector dots and numbers, for editing in Inkscape"),
                "cbn": tr("Colour-by-number outlines save as vector lines, for editing in Inkscape")}
        tip = tips[s.style] if vector else tr("Vector lines for Inkscape, Cricut, Silhouette or laser cutters"
                                              if make else "Photos are made of pixels; choose Engraving, Stippling, "
                                                           "Colour by number or Nonogram for SVG")
        self.svg_btn.setToolTip(tr("{tip} (Ctrl+E)").format(tip=tip) if fmt == "svg" and (make or vector) else tip)

    def set_status(self, text):
        self.status.setText(text)

    def set_touch(self, on):
        """Hints that say click, double-click or scroll say tap, double-tap and pinch on a touch screen."""
        setters = (self.drag_hint.setText, self.page_list_hint.setText, self.paper_hint.setText, self.pbook_hint.setText,
                   self.page_change_btn.setToolTip, self.arrange_hint.setText)
        for put, english in zip(setters, TOUCH_HINTS):   # in TOUCH_HINTS' order
            put(tr(TOUCH_HINTS[english] if on else english))

    def _copy_design_number(self):
        from PySide6.QtWidgets import QApplication
        QApplication.clipboard().setText(str(self.design_number))
        self.notice.emit(tr("Copied the design number, {n}.").format(n=self.design_number))

    def _place_text_section(self, make):
        """Page text on Create, or on Photo with a photo: it's written on the page either way."""
        col = self._page_cols["make" if make else "photo"]
        if col.indexOf(self.text_section) < 0:
            col.insertWidget(col.count() - 1, self.text_section)   # before the column's stretch
            self.text_section.show()
            main = self.folds["design" if make else "photo"]
            if not main.is_open() and not self.text_section.is_open():   # one of the page's folds open
                main.set_open(True)

    def _names_typed(self):
        """Names typed for a class set write themselves on the "Name ______" line: the first names typed turn it on
        (once for the project: turned off again, even after the names are cleared and typed again, the hint says how
        to turn it back on)."""
        typed = bool(jobs.parse_names(self.copies_names.text()))
        own_line = jobs.writes_names(self.state.settings)   # a sticker chart's: the names go there
        if typed and (not self._had_names or self._names_were_own) and self._auto_name_line \
                and not self._name_line_done and not self.state.settings.name_line and not own_line:
            self._name_line_done = True
            self.state.update(name_line=True)
            control, write = self._binds["name_line"]
            was, self._loading = self._loading, True
            write(True)
            self._loading = was
            self.changed.emit("name_line")
            self.notice.emit(tr('Turned on Add a "Name ______" line, so each name is written on its page.'))
        self._had_names = typed
        self._names_were_own = typed and own_line


class _CopiesValidator(QIntValidator):
    """1 to MAX_COPIES; leaving the field with 0 or more than the most puts in the nearest that prints."""

    def __init__(self, parent):
        super().__init__(1, MAX_COPIES, parent)

    def fixup(self, text):
        try:
            return str(max(1, min(MAX_COPIES, int(text))))
        except ValueError:
            return text


def _own_settings(s, p):
    """The settings a page of page_list is drawn with (its own on top of the booklet's)."""
    from dataclasses import replace
    return replace(s, **{k: p[k] for k in PAGE_KEYS if k in p})


def _page_detail(gen, p):
    """What tells a page apart from others of its pattern, for its row, in the person's language: a word search's
    theme, a word maze's word or a name page's name (those as typed, never translated)."""
    if gen in WORD_GENS:
        theme = tr("Your words") if p.get("ws_theme") == "custom" else tr(words.THEME_NAMES.get(p.get("ws_theme"), ""))
        return theme
    if gen == "speed":
        typed = speed.typed_tables(p.get("speed_tables", ""))
        return ", ".join(map(str, typed)) if typed else tr(speed.OPS.get(p.get("speed_op", "times"), ""))
    if gen == "drawread":
        return tr("Your sentences") if p.get("draw_source") == "custom" else ""
    if gen == "coords":
        return tr(coords.KINDS.get(p.get("coord_kind", "plot"), ""))
    if gen == "memory":
        return tr(memory.KINDS.get(p.get("memory_kind", "pictures"), ""))
    if gen == "bonds":
        return tr(bonds.DRAWN.get(p.get("bonds_style", "circles"), ""))
    if gen == "phonics":
        stage = p.get("phonics_stage", "auto")
        return tr(phonics.STAGES_NAMES[stage]) if stage in ("1", "2", "3") else ""
    if gen == "spelltest":
        return tr(spelltest.MODES["bee"]) if p.get("spell_kind") == "bee" else ""
    if gen == "wordday":
        return wordday.clean_word(p.get("wotd_word", ""))
    if gen == "vocab":
        theme = p.get("vocab_theme", "words")
        return tr("Your words") if theme == "custom" else tr(vocab.SOURCES.get(theme, ""))
    if gen == "blanks":
        return tr("Your words") if p.get("blanks_source") == "custom" else ""
    if gen == "maze" and p.get("maze_shape") == "word":
        return p.get("maze_word", "").strip()
    if gen == "name":
        return p.get("name_text", "").strip()
    if gen == "maths":
        return tr(maths.KINDS.get(p.get("maths_kind", "add"), ""))
    if gen == "ruled":
        return tr(ruled.KINDS.get(p.get("ruled_kind", "squared"), ""))
    if gen == "frames":
        return tr(frames.KINDS.get(p.get("frame_kind", "comic"), ""))
    if gen == "glass":
        return tr(glass.SHAPES.get(p.get("glass_shape", "arch"), ""))
    if gen == "column":
        return tr(column.KINDS.get(p.get("column_kind", "add"), ""))
    if gen == "charts":
        return tr(charts.KINDS.get(p.get("chart_kind", "tally"), ""))
    if gen == "reward":
        return tr(reward.KINDS.get(p.get("reward_kind", "chart"), ""))
    if gen == "early":
        return tr(early.KINDS.get(p.get("early_kind", "tenframe"), ""))
    if gen == "bingo":
        kind = p.get("bingo_kind", "numbers")
        if kind == "words":
            return tr("Your words") if p.get("bingo_theme") == "custom" else tr(words.THEME_NAMES.get(p.get("bingo_theme"), ""))
        return tr(bingo.KINDS.get(kind, ""))
    if gen == "fractions":
        return tr(fractions.KINDS.get(p.get("frac_kind", "fractions"), ""))
    if gen == "clock":
        return tr(clock.TASKS.get(p.get("clock_task", "read"), ""))
    if gen == "trace":
        return tr(trace.SOURCES.get(p.get("trace_source", "upper"), ""))
    if gen == "crossword":
        return tr("Your words") if p.get("cross_theme") == "custom" else tr(crossword.THEME_NAMES.get(p.get("cross_theme"), ""))
    if gen == "cryptogram":
        return tr("Your text") if p.get("crypto_source") == "custom" else tr(cryptogram.KINDS.get(p.get("crypto_code", "numbers"), ""))
    if gen == "ladder":
        return tr(ladder.KINDS.get(p.get("ladder_kind", "plain"), ""))
    if gen == "calendar":
        return tr(planner.KINDS.get(p.get("cal_kind", "month"), ""))
    return ""


class _PageList(QListWidget):
    """The booklet's page list: drag a page to move it. The drop only says where it went (moved); the window
    makes the change, as an undo step, and the list is filled again from the settings."""

    moved = Signal(int, int)   # (from, to): the page's row before, and after

    def __init__(self):
        super().__init__()
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setDropIndicatorShown(True)

    def drop_row(self, y):
        """Where a page dropped at y (viewport pixels) lands, as a row in the list before the move."""
        idx = self.indexAt(QPoint(10, int(y)))
        if not idx.isValid():
            return self.count() if y > 0 else 0
        r = self.visualRect(idx)
        return idx.row() + (1 if y > r.center().y() else 0)

    def dropEvent(self, e):
        src, dst = self.currentRow(), self.drop_row(e.position().y())
        e.setDropAction(Qt.DropAction.IgnoreAction)   # the list isn't changed here: it's filled again
        e.accept()
        to = dst - 1 if dst > src else dst
        if src >= 0 and to != src:
            self.moved.emit(src, to)


class _Elided(QLabel):
    """A one-line label that ends in … when it doesn't fit (2.x's text-overflow: ellipsis)."""

    def __init__(self, text):
        super().__init__()
        self.full = text
        self.setMinimumWidth(0)
        self.setToolTip(text)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.setText(self.fontMetrics().elidedText(self.full, Qt.TextElideMode.ElideRight, self.width()))

    def minimumSizeHint(self):
        return QSize(0, super().minimumSizeHint().height())


MEMORY_NO_BACKS = "Card backs print with a single page or copies, not in a booklet, a poster or a sheet of several designs."
# the photo styles each slider changes (the others don't read it: halftone, engraving and stippling have no threshold;
# a nonogram, dot-to-dot or colour by number sets its own cell size; colour by number reads the photo's own colours)
PHOTO_SLIDERS = {"brightness": set(photo.STYLES) - {"cbn"}, "contrast": set(photo.STYLES) - {"cbn"},
                 "threshold": set(photo.STYLES) - {"halftone", "engrave", "stipple"},
                 "dot": set(photo.STYLES) - {"nono", "cbn", "dots"}}
WORD_GENS = ("words", "scramble", "spelltest", "lscwc")   # the patterns whose words come from Words from
# each pattern's own options, in the order they sit in Design (between Age and Complexity): the patterns they're
# for, and the attributes building them makes. About half the window's widgets, for patterns most people never
# choose: each panel is built the first time its pattern is chosen, or one of its attributes is read
# (Sidebar.build_panel). tests/test_lazy_panels.py checks this table against what each _panel_ method makes.
PATTERN_PANELS = {
    "words": (WORD_GENS, "words_opts ws_note ws_theme ws_theme_row ws_words ws_words_row"),
    "spell": (("spelltest",), "bee_from bee_from_row spell_kind spell_note spell_opts"),
    "maze": (("maze",), "maze_opts maze_shape maze_word maze_word_row"),
    "name": (("name",), "name_bg name_opts name_text"),
    "spot": (("spot",), "spot_base spot_opts"),
    "maths": (("maths",), "maths_kind maths_opts money money_row"),
    "frac": (("fractions",), "frac_kind frac_opts"),
    "ruled": (("ruled",), "ruled_kind ruled_opts"),
    "frames": (("frames",), "frame_kind frames_opts"),
    "glass": (("glass",), "glass_opts glass_shape"),
    "column": (("column",), "column_kind column_opts"),
    "charts": (("charts",), "chart_kind charts_opts"),
    "reward": (("reward",), "reward_kind reward_opts reward_text"),
    "early": (("early",), "early_kind early_opts"),
    "bingo": (("bingo",), "bingo_kind bingo_note bingo_opts bingo_theme bingo_theme_row bingo_words bingo_words_row"),
    "crypto": (("cryptogram",), "crypto_code crypto_note crypto_opts crypto_source crypto_text crypto_text_row"),
    "ladder": (("ladder",), "ladder_kind ladder_note ladder_opts"),
    "cal": (("calendar",), "cal_art cal_date_row cal_kind cal_month cal_opts cal_start cal_year"),
    "scramble": (("scramble",), "scramble_kind scramble_opts"),
    "lscwc": (("lscwc",), "lscwc_note lscwc_opts"),
    "speed": (("speed",), "speed_count speed_note speed_op speed_opts speed_order speed_tables"),
    "draw": (("drawread",), "draw_note draw_opts draw_source draw_text draw_text_row"),
    "coord": (("coords",), "coord_answer_check coord_kind coord_opts"),
    "memory": (("memory",), "memory_backs_check memory_backs_hint memory_kind memory_no_backs_hint memory_note memory_opts memory_words memory_words_row"),
    "bonds": (("bonds",), "bonds_count bonds_missing bonds_opts bonds_style bonds_to"),
    "phonics": (("phonics",), "phonics_note phonics_opts phonics_stage phonics_task"),
    "wordday": (("wordday",), "wordday_opts wotd_boxes wotd_note wotd_word"),
    "blanks": (("blanks",), "blanks_bank_check blanks_count blanks_count_row blanks_note blanks_opts blanks_source blanks_text blanks_text_row"),
    "vocab": (("vocab",), "vocab_kind vocab_note vocab_opts vocab_theme vocab_words vocab_words_hint vocab_words_row"),
    "clock": (("clock",), "clock_opts clock_task"),
    "read": (("reading",), "read_dir read_opts"),
    "trace": (("trace",), "trace_dir trace_dir_row trace_hand trace_hand_row trace_hint trace_opts trace_source trace_style trace_text trace_text_row"),
    "cross": (("crossword",), "cross_note cross_opts cross_theme cross_words cross_words_hint cross_words_row"),
}
_PANEL_OF = {name: key for key, (_gens, names) in PATTERN_PANELS.items() for name in names.split()}
DAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")
SPELLING_USUAL = pack.SPELLING_DAYS


def _fit_rows(lst, row_h, most):
    """A list's rows row_h tall, or as tall as their buttons need (a finger's, on a touch screen), and the list as
    tall as its rows, up to most."""
    h = max([row_h] + [lst.itemWidget(lst.item(i)).sizeHint().height() for i in range(lst.count())])
    for i in range(lst.count()):
        lst.item(i).setSizeHint(QSize(0, h))
    lst.setFixedHeight(min(most, max(1, lst.count()) * (h + 4) + 4 + 2 * lst.frameWidth()))


def reading_text(text, kind):
    """The text children will read, from what's typed in a field of that kind (Sidebar._reading_hint)."""
    if kind == "blanks":   # "jump, happy; The [dog] barked.": the sentences, the word in its place
        return "; ".join(p.replace("[", "").replace("]", "").strip() for p in re.split(rf"[{SEMICOLONS}\n]", text) if "[" in p)
    if kind == "clues":    # "cat: Says miaow; sun: Our nearest star": the clues
        return "; ".join(partition_colon(p)[2].strip() for p in re.split(rf"[{SEMICOLONS}\n]", text) if partition_colon(p)[1])
    return text


def reading_note(text, kind, age):
    """What the reading level note under a field says, or "": the age its sentences read at (when there are enough to
    judge), and its words that may be hard for the age chosen under Age."""
    from inkengine import readability
    text = (text or "").strip()
    if not text:
        return ""
    words = re.split(rf"\s*[{COMMAS}{SEMICOLONS}\n]\s*", text) if kind in ("words", "blanks") else None
    read = reading_text(text, kind)
    parts = []
    if kind != "words":
        at = readability.level(read)
        if at is not None:
            band = tr(ages.AGES_IN_TEXT[readability.age_for(at)])
            mine = readability.AGE_LEVEL.get(age)
            got = readability.AGE_LEVEL[readability.age_for(at)]
            parts.append(tr("Reading level: about {band}.").format(band=band) if mine is None else
                         tr("Reading level: about {band}, the age chosen.").format(band=band) if got == mine else
                         tr("Reading level: about {band}, harder than {age}.").format(band=band, age=tr(ages.AGES_IN_TEXT[age]))
                         if got > mine else
                         tr("Reading level: about {band}, easier than {age}.").format(band=band, age=tr(ages.AGES_IN_TEXT[age])))
    if age in readability.AGE_LEVEL:
        source = read + " ; " + " ; ".join(w for w in words or [] if "[" not in w) if kind == "blanks" else \
            "; ".join(words) if words else read
        hard = readability.hard_words(source, age)
        if hard:
            shown = i18n.join_list(hard[:READING_HARD_SHOWN])
            if len(hard) > READING_HARD_SHOWN:
                shown = tr("{words} and {n} more").format(words=shown, n=len(hard) - READING_HARD_SHOWN)
            parts.append(tr("Words that may be hard for {age}: {words}.").format(age=tr(ages.AGES_IN_TEXT[age]),
                                                                              words=shown))
    return ("" if i18n.LANG in ("ja", "zh") else " ").join(parts)   # Japanese and Chinese put no space between sentences


READING_HARD_SHOWN = 5   # hard words a note names, at most


def _tools(*buttons):
    """Mini buttons side by side, from the left."""
    w = QWidget()
    lay = QHBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(theme.PAIR_GAP)
    for b in buttons:
        lay.addWidget(b)
    lay.addStretch(1)
    return w


def _row(first, second, *more):
    w = QWidget()
    lay = QHBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(theme.PAIR_GAP)
    if isinstance(first, QLabel):   # a label beside a button wraps rather than widening the sidebar (a longer
        first.setWordWrap(True)     # language, or a desktop font wider than Inkline's)
    lay.addWidget(first, 1)
    for b in (second, *more):
        lay.addWidget(b, 0)
    return w
