"""The main window: menu bar, the sidebar on the left, the preview on the right.

Every change draws the preview again (after a short pause, on the renderer's worker) and is remembered
in ~/.config/inkline/last-settings.json, as 2.x did. Print and Save run their pages on a worker too,
with progress in the footer. Messages are 2.x's.
"""

import json
import math
import threading
import uuid
import os
import sys
import time
from dataclasses import replace

from PySide6.QtCore import QEvent, QMimeData, QObject, QTimer, Qt, QUrl, Signal
from PySide6.QtGui import QAction, QDesktopServices, QGuiApplication, QImage, QKeySequence, QShortcut, QUndoCommand, QUndoStack
try:
    from PySide6.QtPrintSupport import QAbstractPrintDialog, QPrintDialog, QPrinter
except ImportError:   # iOS: Qt has no printing there; Print goes through iOS's own dialog (ios_print)
    QAbstractPrintDialog = QPrintDialog = QPrinter = None
from PySide6.QtWidgets import (QAbstractItemView, QAbstractSlider, QAbstractSpinBox, QApplication, QCheckBox, QComboBox, QDialog,
                               QFileDialog, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QMainWindow, QMenu, QMenuBar, QMessageBox,
                               QStackedWidget, QUndoView, QVBoxLayout, QWidget)
from PySide6.QtGui import QPdfWriter

from inkengine import ages, arrange, book, pack, photo, term
from inkengine import i18n
from inkengine.i18n import tr
from inkengine.engine import CURRENT as ENGINE
from inkengine.page import PAGE_KEYS, Settings, clean_page, design_box, geometry, single_page
from inkengine.patterns import NAMES

from . import files as chosen
from . import (android_print, classset, config, ios_print, jobs, printqueue, project, recovery, settings, template, theme,
               update_ui, whatsnew, wordlists)
from .layout import BottomBar, MenuButton
from .preview import ZOOM_STEP, Preview
from .render import PREVIEW_DPI, Renderer, render_view, view
from .sample import sample_photo
from .sidebar import MARGINS, MAX_BOOK_PAGES, MAX_PHOTOS, Sidebar
from .state import BUILTIN_PRESETS, State, arranging, new_seed

IMAGE_FILTER = "Images (*.png *.jpg *.jpeg *.webp *.bmp *.gif *.tif *.tiff)"
MAX_RECENT = 10      # File → Open recent lists this many photos
# Help → Help translate Inkline: the review site (packaging/translation_sheet.py site), a page per language
TRANSLATE_URL = "https://gshoe2006.github.io/inkline/"

# What Edit → Undo says for a change to each setting ("Undo Complexity"); others use the setting's name.
STEP_NAMES = {"gen": "Pattern", "complexity": "Complexity", "weight": "Line weight", "frame": "Border", "cbn": "Colour by number",
              "cbn_colours": "Colours", "seed": "New design", "page_seeds": "New design for this page", "booklet": "Booklet",
              "pages": "Design pages", "ramp": "Get harder", "mix": "Mix every pattern", "cover": "Cover page",
              "page_nums": "Page numbers", "key": "Answer pages", "maze_shape": "Maze shape", "maze_word": "Word or name", "spot_base": "Picture",
              "ws_theme": "Words from", "ws_words": "Your words", "name_text": "Name or word", "name_bg": "Around the letters",
              "maths_kind": "Sums", "money": "Money", "clock_task": "Clocks", "frac_kind": "Worksheet", "ruled_kind": "Paper", "frame_kind": "Frames", "glass_shape": "Window", "column_kind": "Method", "chart_kind": "Chart", "reward_kind": "Reward", "reward_text": "Reward for", "bingo_kind": "Bingo", "early_kind": "Early maths", "bingo_theme": "Bingo words from", "bingo_words": "Your bingo words", "crypto_code": "Code", "crypto_source": "Put in code", "crypto_text": "Text in code", "ladder_kind": "Ladder help", "cal_kind": "Calendar", "cal_month": "Month", "cal_year": "Year", "cal_start": "Week starts on", "cal_art": "Picture", "scramble_kind": "Unscramble sheet", "speed_count": "How many facts", "speed_tables": "Tables", "speed_order": "Order", "speed_op": "Times or sharing", "speed_chart": "Progress chart", "draw_source": "Sentences", "draw_text": "Your sentences", "coord_kind": "Coordinate grid", "coord_answer": "Draw the picture joined up", "memory_kind": "Cards", "memory_words": "Your pairs", "memory_backs": "Card backs", "bonds_to": "Numbers", "bonds_missing": "Missing number", "bonds_style": "Drawn as", "bonds_count": "How many", "phonics_stage": "Sounds", "phonics_task": "Task", "wotd_word": "Word", "wotd_boxes": "Boxes", "blanks_source": "Sentences", "blanks_text": "Your words", "blanks_count": "How many", "blanks_bank": "Word bank", "pack_theme": "Worksheet pack", "pack_words": "Spelling words", "pack_days": "Worksheet pack days", "easy_read": "Easier to read", "large_print": "Large print", "show_level": "Say how hard", "digits": "Digits", "curriculum": "Learning goal", "cream": "Cream paper", "trace_source": "Trace", "trace_dir": "Writing direction", "read_dir": "Writing direction", "trace_style": "Letters", "trace_hand": "Handwriting style", "trace_text": "Words to trace",
              "cbn_maths": "Colour by maths", "age": "Age", "sheet": "On the sheet", "panel_gens": "Designs on the sheet", "cross_theme": "Crossword words", "cross_words": "Crossword words and clues", "vocab_theme": "Vocabulary words", "vocab_words": "Vocabulary words and meanings", "vocab_kind": "Sections", "spell_kind": "Spelling test mode", "bee_from": "Bee words",
              "mode": "Mode", "style": "Style", "brightness": "Brightness", "contrast": "Contrast", "threshold": "Threshold",
              "dot": "Dot size", "fit": "Placement", "invert": "Invert", "pnono_size": "Squares across",
              "pnono_answer": "Show the answer", "pdots_n": "Dots", "pdots_answer": "Show the answer", "pcbn_colours": "Colours", "photobook": "Photo book", "pcover": "Cover page",
              "ppage_nums": "Page numbers", "title": "Title", "name_line": "Name line", "poster": "Poster", "grid": "Sheets",
              "overlap": "Overlap", "testpage": "Printer test page", "fold": "Fold-and-staple", "paper": "Paper size",
              "orient": "Orientation", "margin": "Margin", "dpi": "Resolution", "page_list": "Pages",
              "layout": "Arrange the page"}
KEEP_SECONDS = 60     # unsaved work is copied for recovery at most this often
STATUS_SECONDS = 8    # the status line's message goes after this long (longer messages stay longer)
PAGES_MIME = "application/x-inkline-pages"   # booklet pages on the clipboard: {"app": "Inkline", "pages": [...]}
MERGE_SECONDS = 1.5   # changes to the same thing this close together (a slider drag, typing) are one step
BOOKLET_LOOK = ("weight", "frame", "title", "name_line", "paper", "orient", "margin", "fold")   # drawn on every page


class _Snapshot:
    """The part of the state Undo restores: settings, which photos and in what order, and each one's crop.
    Which page is shown and which photo is being cropped aren't edits, so they don't count as changes."""

    def __init__(self, state):
        self.settings = state.settings
        self.photos = list(state.photos)
        self.crops = [(p.rot, p.zoom, p.panx, p.pany) for p in state.photos]
        self.sel = state.sel
        self.book_sel = state.book_sel
        self.design_sel = state.design_sel

    def edits(self):
        """The settings that count as edits. In a booklet built page by page the Design section's top-level
        values only show the selected page (State.mirror), so choosing another page isn't a change; on a page arranged
        by hand they show the design chosen on it."""
        d = self.settings.to_dict()
        s = self.settings
        if (s.page_list and s.booklet and s.mode == "make" and not s.poster) or arranging(s, self.book_sel):
            d = {k: v for k, v in d.items() if k not in PAGE_KEYS or k == "seed"}
        return d

    def same(self, other):
        return (self.edits() == other.edits() and [id(p) for p in self.photos] == [id(p) for p in other.photos]
                and self.crops == other.crops)

    def what(self, before):
        """A name for the change from before to this, for "Undo …"."""
        if self.settings.mode != before.settings.mode:
            return tr(STEP_NAMES["mode"])
        if [id(p) for p in self.photos] != [id(p) for p in before.photos]:
            n, m = len(self.photos), len(before.photos)
            return tr("Add photos") if n > m else tr("Remove photo") if n < m else tr("Move photo")
        if self.crops != before.crops:
            return tr("Crop")
        a, b = self.settings.to_dict(), before.settings.to_dict()
        changed = [k for k in a if a[k] != b[k]]
        if "page_list" in changed and self.settings.page_list and before.settings.page_list:
            # a page's own setting changed: its top-level copy changed with it, and names the step
            pa, pb = self.settings.page_list, before.settings.page_list
            if len(pa) == len(pb):
                keys = {k for x, y in zip(pa, pb) for k in set(x) | set(y) if x.get(k) != y.get(k)}
                changed = sorted(keys) if keys else changed
        if len(changed) == 1:
            return tr(STEP_NAMES.get(changed[0], changed[0].replace("_", " ").capitalize()))
        return tr("Changes")


class _Step(QUndoCommand):
    """One undo step. gesture is what the change belongs to (a slider held down, one drag of the photo,
    typing in one field): changes in the same gesture are one step however slow. timed steps (a
    slider's arrow keys, the wheel) join when they come within MERGE_SECONDS. Clicks never join."""

    def __init__(self, window, before, after, text, gesture=None, timed=False):
        super().__init__(text)
        self.window, self.before, self.after = window, before, after
        self.gesture, self.timed = gesture, timed
        self.when = time.monotonic()
        self._first = True

    def id(self):
        return hash(self.text()) & 0x7FFFFFFF

    def mergeWith(self, other):
        if other.text() != self.text():
            return False
        if self.gesture is not None and other.gesture == self.gesture:
            pass
        elif not (self.gesture is None and other.gesture is None and self.timed and other.timed
                  and other.when - self.when <= MERGE_SECONDS):
            return False
        self.after, self.when = other.after, other.when
        if self.after.same(self.before):   # back where it started (on and off again): no step at all
            self.setObsolete(True)
        return True

    def redo(self):
        if self._first:      # pushed after the change was made: nothing to do the first time
            self._first = False
            return
        self.window._restore_snapshot(self.after)

    def undo(self):
        self.window._restore_snapshot(self.before)


class FileOpener(QObject):
    """macOS sends a file opened from the Finder (a project or a template) to the running app as an event, not as an
    argument: it's opened as one named at start would be."""

    def __init__(self, window, parent=None):
        super().__init__(parent)
        self.window = window

    def eventFilter(self, obj, e):
        if e.type() == QEvent.Type.FileOpen and e.file():
            self.window.open_file(e.file())
            return True
        return super().eventFilter(obj, e)


def start_folder(platform=None, home=None):
    """Where the first Open or Save starts: ~/Pictures if there is one, else home. On iPhone and iPad, the app's
    Documents folder, which the Files app shows as On My iPhone (iPad) → Inkline (a save dialog there can't leave
    the app's own folders)."""
    home = home or os.path.expanduser("~")
    if (platform or sys.platform) == "ios":
        return ios_print.documents_folder(home)
    pictures = os.path.join(home, "Pictures")
    return pictures if os.path.isdir(pictures) else home


class Window(QMainWindow):
    status = Signal(str)

    def __init__(self, version="dev", remember=True):
        theme.apply_direction(QApplication.instance())   # Arabic and Hebrew: the whole window mirrored, before it's built
        super().__init__()
        self.version, self.remember = version, remember
        self.setWindowTitle(f"Inkline {version}")
        self.resize(1280, 860)
        self.setMinimumSize(900, 600)
        self.setAcceptDrops(True)
        self.state = State()
        self.saved_presets = config.read("presets.json")
        self.class_lists = classset.read_class_lists(config.read("class-lists.json"))   # their levels too
        self.word_lists = wordlists.read_store(config.read(wordlists.FILE))   # My word lists: {name: [(word, clue)]}
        self._saved_class_set = project.class_set({})   # what the open project's file holds
        # File → Add to print queue: sheets to print or save together, kept in print-queue.json until they are
        self.print_queue, skipped = printqueue.load() if remember else ([], 0)
        if skipped:
            print(f"inkline: left {skipped} damaged sheet(s) out of the print queue")
        # the printer last chosen in the Print dialog ("" is the system's default): its dead edges are shown
        printers = config.read("printer.json") if remember else {}
        self.printer_name = printers.get("name", "")   # the printer last printed to: its edges show on the preview
        if not isinstance(self.printer_name, str):
            self.printer_name = ""
        self.print_with = printers.get("default", "")  # Edit → Settings' printer, which Print starts with
        if not isinstance(self.print_with, str):
            self.print_with = ""
        self._view = None
        recent = config.read("recent.json") if remember else {}
        self.recent = [p for p in recent.get("photos", []) if isinstance(p, str)][:MAX_RECENT]
        self.recent_projects = [p for p in recent.get("projects", []) if isinstance(p, str)][:MAX_RECENT]
        self.project_path = None   # the .inkline file open, if any
        self._clip_id = uuid.uuid4().hex   # marks the booklet pages this window puts on the clipboard
        restored = self._restore()
        if not restored:   # a first start: Edit → Settings' paper defaults, if chosen
            self.state.settings = replace(self.state.settings, **(settings.defaults() if remember else {}))
        self.state.mirror()
        self.last_dir = start_folder()

        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)
        lay = QHBoxLayout(central)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.sidebar = Sidebar(self.state, version)
        self.preview = Preview()
        # 6.0: the rail, the options it chooses, then the toolbar, the preview and the status line
        lay.addWidget(self.sidebar.rail)
        lay.addWidget(self.sidebar)
        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(0)
        right.addWidget(self.sidebar.toolbar)
        right.addWidget(self.preview, 1)
        right.addWidget(self.sidebar.statusbar)
        lay.addLayout(right, 1)
        if self.remember:   # the gallery's patterns: those used last
            used = config.read("preferences.json").get("recent_patterns")
            self.sidebar.recent_gens = [g for g in used if isinstance(g, str)] if isinstance(used, list) else []
            self.sidebar._fill_gallery(self.state.settings)
        self.sidebar.fill_presets(self.saved_presets)

        self.renderer = Renderer()
        self.renderer.finished.connect(self._rendered)
        self.renderer.failed.connect(self._render_failed)
        self.shown = 0   # the last preview request whose result reached the window (tests wait for it)
        # (the renderers aren't the window's children: connected to its methods, not to lambdas that hold it, so a
        # closed window can be freed; a lambda kept alive by a renderer's connection kept the window too)
        self.renderer.busy.connect(self._render_busy)
        self.renderer.converting.connect(self._converting)
        self.worker = Renderer()        # saving and printing
        self.worker.finished.connect(self._job_done)
        self.worker.failed.connect(self._worker_failed)
        self.status.connect(self.sidebar.set_status)
        # a message goes after a while, or with the next change made (not while a print or save shows its progress)
        self._status_timer = QTimer(self, singleShot=True, timeout=lambda: self.sidebar.set_status(""))
        self._render_timer = QTimer(self, singleShot=True, interval=40, timeout=self._render)
        self._remember_timer = QTimer(self, singleShot=True, interval=400, timeout=self._save_settings)
        # a copy of unsaved work, to get it back if Inkline closes unexpectedly (not for windows that remember nothing)
        self.keeper = recovery.Keeper(version) if remember else None
        self._keep_timer = QTimer(self, singleShot=True, interval=KEEP_SECONDS * 1000, timeout=self._keep_copy)
        self._busy_saving = False
        self._cancel = threading.Event()   # set by Cancel (or Esc) while a print or save is drawing
        self._job_path = None              # the PDF being written, deleted if it's cancelled
        self._job_deliver = None           # (Android) the PDF written here, and the address it goes to
        self._job_stopped = ""             # what the status line says when it's cancelled
        self._pending_save = None          # a PNG or SVG being drawn, before its file is chosen
        self._pan_start = None
        self.history = QUndoStack(self)
        self._history_view = None   # Edit → History…, made the first time it's opened
        self._drags = 0      # counts finished slider and photo drags, so the next drag is a new step
        self._focus_moves = 0   # leaving a field and coming back starts a new typing step
        QApplication.instance().focusChanged.connect(self._focus_moved)
        QApplication.instance().focusChanged.connect(self._first_focus)
        self._last = _Snapshot(self.state)
        self._restoring = False

        self._wire()
        self.updates = update_ui.Updates(self, version)
        self._menus()
        self.apply_save_format()
        # touch screens: the menus from a toolbar button, and in a phone-width window one column with a bottom bar
        self.bottom = BottomBar()
        self.bottom.setParent(self.centralWidget())   # hidden until one column: never a window of its own
        self.bottom.hide()
        self.bottom.chosen.connect(self._bottom_chosen)
        self.menu_btn = MenuButton(self._top_menus)
        self.menu_btn.presets.triggered.connect(lambda: self.sidebar.presets_btn.open(under=self.menu_btn))
        self.sidebar.toolbar.layout().addWidget(self.menu_btn)
        # Tab: the rail, the options, then the toolbar left to right and the preview (New design and More designs
        # are made with the options: put them where they're shown)
        sb = self.sidebar
        tab = [sb.presets_btn, sb.new_design, sb.more_btn, sb.pdf_btn, sb.png_btn, sb.svg_btn, sb.print_btn,
               self.menu_btn, self.preview.page]
        for a, b in zip(tab, tab[1:]):
            QWidget.setTabOrder(a, b)
        self.sidebar.page_shown.connect(self._page_shown)
        self.sidebar.guide_wanted.connect(lambda page, anchor: self.show_guide(page, anchor))
        self.sidebar.synced.connect(self._match_bottom)
        self._narrow = False   # built wide, above
        self.turns = None      # the options page and the preview, taking turns (phone width)
        self.set_touch(theme.TOUCH["on"], save=False)
        # Ctrl+1 to Ctrl+5: the rail's Create, Photo, Booklet, Poster and Print, as clicking them does
        from .layout import RAIL
        for i, (key, _text) in enumerate(RAIL):
            sc = QShortcut(QKeySequence(f"Ctrl+{i + 1}"), self)
            sc.activated.connect(lambda k=key: self._rail_key(k))
        f1 = QShortcut(QKeySequence(Qt.Key.Key_F1), self)
        f1.activated.connect(lambda: self.show_guide())
        QApplication.instance().installEventFilter(self)
        theme.follow_system(QApplication.instance(), self.preview.page.update)
        if self.state.settings.mode == "convert" and not self.state.photos:
            self.state.photos = [sample_photo()]
            self.sidebar.fill_photos()
        if restored:
            self._msg(tr("Reopened with your last settings. Presets → Start fresh resets them."))
        self._last = _Snapshot(self.state)   # where the history starts: nothing to undo yet
        self.history.cleanChanged.connect(self._update_title)
        self.history.cleanChanged.connect(lambda clean: self._keep_copy() if clean else None)   # undone back to saved
        self._update_title()
        self.schedule()

    # --- wiring -------------------------------------------------------------------------------------
    def _wire(self):
        sb, pv = self.sidebar, self.preview
        sb.changed.connect(self._clear_status)   # first: a message _changed() gives is kept
        sb.changed.connect(self._changed)
        sb.notice.connect(self._msg)
        sb.cancel_btn.clicked.connect(self.cancel_job)
        esc = QShortcut(QKeySequence(Qt.Key.Key_Escape), self)
        esc.activated.connect(self._escape)
        sb.mode_changed.connect(self._set_mode)
        sb.reroll.connect(self.new_design)
        sb.more_designs.connect(self.more_designs)
        sb.page_step.connect(self.step_page)
        sb.swap_page.connect(self._swap_page)
        sb.open_images.connect(self.open_images)
        sb.sample.connect(lambda: self.add_photos([sample_photo()], self.state.settings.photobook))
        sb.preset_chosen.connect(self._apply_preset)
        sb.preset_save.connect(self._save_preset)
        sb.preset_delete.connect(self._delete_preset)
        sb.preset_share.connect(lambda name: self.export_template(preset=name))
        sb.class_list_save.connect(self._save_class_list)
        sb.class_list_delete.connect(self._delete_class_list)
        sb.class_list_import.connect(self.import_names)
        sb.class_levels_wanted.connect(self.edit_class_levels)
        sb.word_list_insert.connect(self.insert_word_list)
        sb.word_list_save.connect(self.save_word_list)
        sb.word_lists_manage.connect(lambda: self.show_word_lists())
        sb.word_lists = self.word_lists
        sb.fill_class_lists(self.class_lists)
        sb.class_set_changed.connect(self._class_set_changed)
        sb.copy_step.connect(self.step_copy)
        sb.photo_selected.connect(self._select_photo)
        sb.photo_moved.connect(self._move_photo)
        sb.photo_removed.connect(self._remove_photo)
        sb.pages_edit.connect(self._edit_pages)
        sb.book_page_selected.connect(self._select_book_page)
        sb.book_page_added.connect(self._add_book_page)
        sb.pack_make.connect(lambda: self._make_pack(None))
        sb.pack_preview.connect(self.preview_pack)
        sb.book_page_moved.connect(self._move_book_page)
        sb.book_page_copied.connect(self._copy_book_page)
        sb.book_page_removed.connect(self._remove_book_page)
        sb.page_answer.connect(self._set_page_answer)
        sb.pages_copy.connect(lambda: self.copy_pages(False))
        sb.crop.connect(self._crop)
        sb.print_.connect(self.print_)
        sb.save.connect(self.save)
        sb.synced.connect(self._sync_actions)
        sb.arrange_start.connect(self._arrange_start)
        sb.arrange_stop.connect(self._arrange_stop)
        sb.arrange_add.connect(self._arrange_add)
        sb.arrange_text.connect(self._arrange_text)
        sb.arrange_image.connect(self._replace_image)
        ar = pv.page.arranger
        ar.selected.connect(self._layout_selected)
        ar.changed.connect(self._layout_changed)
        ar.finished.connect(self._drag_ended)
        ar.removed.connect(self._remove_box)
        ar.duplicated.connect(self._duplicate_box)
        ar.menu_wanted.connect(self._box_menu)
        pv.page.pan.connect(self._pan)
        pv.page.zoom.connect(self._wheel_zoom)
        pv.page.pan_end.connect(self._drag_ended)
        self._hooked = set()   # the sliders whose release ends a drag step (a pattern's own, once built: panel_built)

        def hook_sliders(*_a):
            for control, _write in sb._binds.values():
                if isinstance(control, QAbstractSlider) and id(control) not in self._hooked:
                    self._hooked.add(id(control))
                    control.sliderReleased.connect(self._drag_ended)
        hook_sliders()
        sb.panel_built.connect(hook_sliders)
        for s in (sb.zoom, sb.panx, sb.pany):
            s.sliderReleased.connect(self._drag_ended)

    def _menus(self):
        mb = self.menuBar()

        def act(menu, text, fn, keys=None):
            a = QAction(tr(text), self)
            if keys:
                a.setShortcut(QKeySequence(keys))
            a.triggered.connect(fn)
            menu.addAction(a)
            return a

        f = mb.addMenu(tr("&File"))
        self._top_menus = [f]   # File, Edit, View, Help: the toolbar's Menu button holds them on a touch screen
        act(f, "Ne&w project", self.new_project, "Ctrl+Shift+N")
        act(f, "Open pro&ject…", lambda: self.open_project(), "Ctrl+Shift+O")
        self.recent_projects_menu = f.addMenu(tr("Open recen&t project"))
        self.recent_projects_menu.aboutToShow.connect(self._fill_recent_projects)
        self.recent_projects_menu.setEnabled(bool(self.recent_projects))
        act(f, "Sa&ve project", self.save_project, "Ctrl+S")
        act(f, "Save project &as…", self.save_project_as, "Ctrl+Shift+S")
        f.addSeparator()
        # templates: a design to share (no photos or names), as a project is the whole work to keep
        act(f, "Starter temp&lates…", self.show_starters)   # the templates that come with Inkline
        act(f, "&Import template…", lambda: self.import_template())
        act(f, "Export te&mplate…", lambda: self.export_template())
        act(f, "S&hare in the gallery…", lambda: self.share_template())   # GitHub's form, filled in (share.py)
        f.addSeparator()
        act(f, "&Open image…", lambda: self.open_images(self.state.settings.photobook), "Ctrl+O")
        self.recent_menu = f.addMenu(tr("Open &recent image"))
        self.recent_menu.aboutToShow.connect(self._fill_recent)
        self.recent_menu.setEnabled(bool(self.recent))
        f.addSeparator()
        self.act_pdf = act(f, "Save &PDF…", lambda: self.save("pdf"), "Ctrl+E")
        self.act_png = act(f, "Save P&NG…", lambda: self.save("png"), "Ctrl+Shift+E")
        self.act_svg = act(f, "Save &SVG…", lambda: self.save("svg"))
        f.addSeparator()
        act(f, "&Print…", self.print_, "Ctrl+P")
        act(f, "A&dd to print queue", self.add_to_queue, "Ctrl+Shift+P")
        act(f, "Print queu&e…", self.show_print_queue)
        f.addSeparator()
        act(f, "&Quit", self.close, "Ctrl+Q")
        e = mb.addMenu(tr("&Edit"))
        self._top_menus.append(e)
        undo = self.history.createUndoAction(self, tr("&Undo"))
        undo.setShortcuts(QKeySequence.StandardKey.Undo)
        redo = self.history.createRedoAction(self, tr("&Redo"))
        redo.setShortcuts(QKeySequence.StandardKey.Redo)
        undo.setData(tr("Undo"))   # its name in Help → Keyboard shortcuts (its text says what it undoes)
        redo.setData(tr("Redo"))
        e.addAction(undo)
        e.addAction(redo)
        e.addSeparator()
        # a booklet's pages through the clipboard (Ctrl+C in the page list; Ctrl+V pastes pages or a picture)
        act(e, "&Copy page\tCtrl+C", lambda: self.copy_pages(False))
        act(e, "Copy &all pages", lambda: self.copy_pages(True))
        # the design's number (its seed), as New design's right-click copies it: here for a touch screen too (Menu)
        self.act_number = act(e, "Copy design &number", self.sidebar._copy_design_number)
        act(e, "&Paste\tCtrl+V", self.paste)
        e.addSeparator()
        act(e, "&History…", self.show_history, "Ctrl+H")
        act(e, "My &word lists…", lambda: self.show_word_lists())
        e.addSeparator()
        act(e, "&Settings…", self.show_settings, "Ctrl+,")
        v = mb.addMenu(tr("&View"))
        self._top_menus.append(v)
        # Ctrl+N: a new design is what Inkline makes most; File → New project has Ctrl+Shift+N
        self.act_new = act(v, "&New design", self.new_design, "Ctrl+N")
        self.act_more = act(v, "&More designs…", self.more_designs, "Ctrl+Shift+M")
        act(v, "Pre&vious page\t←", lambda: self.step_page(-1))
        act(v, "Ne&xt page\t→", lambda: self.step_page(1))
        v.addSeparator()
        # the preview's own zoom, to look closer (pinching it, or Ctrl+wheel, does the same)
        page = self.preview.page
        zoom_in = act(v, "Zoom &in", lambda: page.zoom_by(ZOOM_STEP), "Ctrl++")
        zoom_in.setShortcuts([QKeySequence("Ctrl++"), QKeySequence("Ctrl+=")])   # + is shifted on most keyboards
        act(v, "Zoom &out", lambda: page.zoom_by(1 / ZOOM_STEP), "Ctrl+-")
        act(v, "&Whole page", page.reset_view, "Ctrl+0")
        v.addSeparator()
        self.act_test = act(v, "Printer &test page", self._toggle_test_page)
        self.act_test.setCheckable(True)
        v.addSeparator()
        lang_menu = v.addMenu(tr("&Language"))
        self.lang_actions = {}
        for code, name in i18n.LANGUAGES.items():   # each in its own language, so anyone can find theirs
            a = lang_menu.addAction(name)
            a.setCheckable(True)
            a.setChecked(code == i18n.LANG)
            a.triggered.connect(lambda _on=False, code=code: self._choose_language(code))
            self.lang_actions[code] = a
        self.theme_menu = v.addMenu(tr("T&heme"))   # the themes turned on in Edit → Settings → Appearance
        self.theme_menu.aboutToShow.connect(self._fill_theme_menu)
        self._fill_theme_menu()
        self.act_desktop = act(v, "Use my &desktop's style", self._toggle_desktop_style)
        self.act_desktop.setCheckable(True)
        self.act_desktop.setChecked(theme.DESKTOP["on"])
        name = theme.desktop_style_name()
        if name:
            self.act_desktop.setToolTip(tr("Look like your other apps ({name}) instead of Inkline's own style").format(
                name=name.capitalize()))
        else:   # the Flatpak, AppImage and .deb bring their own Qt, without the desktop's style plugins
            self.act_desktop.setEnabled(False)
            self.act_desktop.setToolTip(tr("This copy of Inkline brings its own Qt, which can't load your desktop's "
                                           "style. The Arch package and the .run installer use your system's Qt and can."))
        v.setToolTipsVisible(True)
        h = mb.addMenu(tr("&Help"))
        self._top_menus.append(h)
        # the guide at its contents; F1 (the window's own shortcut, below) opens it at the page for what's shown
        act(h, "User &guide\tF1", lambda: self.show_guide("index"))
        h.addSeparator()
        act(h, "&What's new", lambda: self.show_whats_new())
        act(h, "T&our of the window", lambda: self.show_tour())
        self.act_shortcuts = act(h, "&Keyboard shortcuts", self.show_shortcuts)   # (hidden with touch: no keyboard)
        act(h, "Check for &updates…", lambda: self.updates.check(asked=True))
        self.updates.add_menu(h.addMenu(tr("Check for updates au&tomatically")))
        self.act_translate = act(h, "Help t&ranslate Inkline…", self._help_translate)
        h.addSeparator()
        act(h, "Report a &problem…", lambda: self.report("problem"))
        act(h, "Suggest a &feature…", lambda: self.report("idea"))
        act(h, "&About Inkline", self._about)

    # --- state changes -------------------------------------------------------------------------------
    def _changed(self, key=""):
        control = self.sidebar._binds.get(key, (None,))[0]
        self._timed = isinstance(control, QAbstractSlider)   # a slider's arrow keys join; clicks don't
        self._typed = control if isinstance(control, QLineEdit) and control.hasFocus() else None
        st = self.state
        s = st.settings
        if key == "gen":   # the gallery shows the patterns used last
            self.sidebar.note_pattern(s.gen)
            if self.remember:
                config.write("preferences.json", {**config.read("preferences.json"),
                                                  "recent_patterns": self.sidebar.recent_gens[:12]}, "Preferences")
        # one multi-page mode at a time, and the pager starts again where 2.x restarted it
        if key == "booklet":
            st.page = 0
            if s.booklet:
                st.update(poster=False)
        elif key == "poster" and s.poster:
            st.update(booklet=False, photobook=False)
        elif key == "photobook" and s.photobook:
            st.update(poster=False)
            st.page = (1 if s.pcover else 0) + st.sel
        elif key == "pcover":
            st.page = (1 if s.pcover else 0) + st.sel
        elif key == "fold":
            st.page = 0
        elif key == "cover" and st.book_page is not None:
            self._show_book_page()
        if key == "sheet" and not s.booklet:   # Free layout: the boxes, from the sheet chosen before; another
            was = self._last.settings.sheet       # sheet: the boxes go (Undo brings them back)
            if s.sheet == "free" and was != "free":
                self._arrange_start("", start=was)
                return
            if s.sheet != "free" and was == "free":
                st.update(layout=[])
                st.layout_sel = -1
                self._sync_arranger()
        more = {}
        if key == "age":   # an age: complexity and options to suit (one step with the age itself)
            more = ages.for_age(st.settings)
        elif key == "gen" and s.age != "any":   # another pattern at the age chosen: its complexity for that age
            more = ages.for_pattern(st.settings)
        if more:
            st.update(**more)
            self.sidebar.load()
            self._step_name = tr(STEP_NAMES.get(key, key))   # "Undo Age", not "Undo Changes"
        if st.arranging and st.design_item is not None and (key in PAGE_KEYS or more) and key != "seed":
            # a page arranged by hand: the Design section edits the design chosen on it
            st.write_item(st.design_sel, **{k: getattr(st.settings, k) for k in [key, *more] if k in PAGE_KEYS})
            if st.listing:
                self.sidebar.fill_pages()
        elif st.book_page is not None and (key in PAGE_KEYS or more) and key != "seed":
            # the Design section edits the selected page
            st.write_page(**{k: getattr(st.settings, k) for k in [key, *more] if k in PAGE_KEYS})
            self.sidebar.fill_pages()
        elif st.listing and key in BOOKLET_LOOK:
            self.sidebar.refresh_thumbs()
        elif st.listing and key == "key":
            self.sidebar.fill_pages()   # rows say "no answer" only while there are answer pages   # every page's picture shows the booklet's line weight, border and paper
        if st.arranging and key in ("title", "name_line"):   # its title and Name line have a place of their own
            self._arranged_text_items(key)
        if key in ("booklet", "poster", "photobook"):
            self.sidebar.only_pages.clear()   # a choice of pages was for that book: a different one starts with all
            st.mirror()   # back to a booklet built page by page: Design shows the page being edited again
            self.sidebar.load()
            self.sidebar.fill_pages()
        self.sidebar.sync()
        self.act_test.setChecked(s.testpage)
        self.schedule()
        self.remember_soon()

    def eventFilter(self, obj, e):
        """← → (and Page Up/Down) turn booklet and photo book pages wherever the keyboard is, except in a
        field, list or slider that uses them itself (2.x's rule), so a focused button doesn't stop them."""
        if e.type() == QEvent.Type.KeyPress and self.isActiveWindow():
            d = {Qt.Key.Key_Left: -1, Qt.Key.Key_PageUp: -1, Qt.Key.Key_Right: 1, Qt.Key.Key_PageDown: 1}.get(e.key())
            if d and e.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right) and self.isRightToLeft():
                d = -d   # right to left, a book's pages turn the other way: ← is the next page, as the pager's arrows
            mods = e.modifiers() & ~Qt.KeyboardModifier.KeypadModifier
            focus = QApplication.focusWidget()
            if (d and mods == Qt.KeyboardModifier.NoModifier and QApplication.activePopupWidget() is None
                    and not isinstance(obj, (QMenu, QMenuBar)) and not isinstance(
                        focus, (QLineEdit, QComboBox, QAbstractSlider, QAbstractSpinBox, QAbstractItemView, QMenuBar))
                    and not (focus is not None and focus.objectName() == "galleryItem")   # its arrows: layout.ArrowKeys
                    and not (focus is self.preview.page and self.preview.page.zoomed()   # the arrows move the zoomed
                             and e.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right))      # view; Page Up/Down still turn
                    and not (focus is self.preview.page and self.preview.page.arranger.sel >= 0   # or nudge a box
                             and e.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right))
                    and self.step_page(d)):
                return True   # taken only when there were pages to turn; menus keep their arrow keys
        if obj is self.sidebar and e.type() == QEvent.Type.Resize and not theme.TOUCH["on"]:
            QTimer.singleShot(0, self, self._fit_toolbar)   # wider options (a wider font): less room for the toolbar
        return super().eventFilter(obj, e)

    def _set_mode(self, mode):
        self.state.update(mode=mode)
        if self.state.listing:   # back to the booklet built page by page: its rows and their pictures
            self.state.mirror()
            self.sidebar.load()
            self.sidebar.fill_pages()
        if mode == "convert" and not self.state.photos:
            self.state.photos = [sample_photo()]
            self.state.sel = 0
            self.sidebar.fill_photos()
            self.sidebar.load_crop()
        self.sidebar.sync()
        self.schedule()
        self.remember_soon()

    def new_design(self):
        if self.state.settings.mode != "make":
            return
        if self._listing():   # a booklet built page by page: a new design for the page being edited
            self.state.write_page(seed=new_seed())
            self.sidebar.fill_pages()
        else:   # a fresh booklet drops any swapped pages; a new design is made by today's puzzle engine
            self.state.update(seed=new_seed(), page_seeds={}, engine=ENGINE)
        self._step_name = tr("New design")   # however many settings that changed
        self._changed("seed")

    def design_options(self):
        """What More designs… offers, for whatever New design would change: (candidate(seed) -> (settings,
        spec), chosen(seed), what it changes), or None outside Make one up."""
        st = self.state
        s = st.settings
        if s.mode != "make":
            return None
        if self._listing():   # a booklet built page by page: the page being edited
            designs = [p for p in book.book_pages(s) if p.kind == "design"]
            i = max(0, min(st.book_sel, len(designs) - 1))
            spec = designs[i]

            def chosen(seed):
                st.write_page(seed=seed)
                self.sidebar.fill_pages()
                self._step_name = tr("New design")
                self._changed("seed")
            return (lambda seed: (s, replace(spec, seed=seed))), chosen, tr("page {n}").format(n=i + 1)
        if s.booklet and not s.poster:   # a quick booklet: its seed, seen on the design page shown
            v = view(st)
            if v.kind == "fold" and v.pages:   # a folded side: the first design page on it
                shown = [v.pages[k] for k in book.fold_order(len(v.pages))[v.index]]
            else:
                shown = [v.pages[v.index]] if v.kind == "booklet" and v.pages else []
            i = next((p.idx for p in shown if p.kind == "design"), 0)

            def candidate(seed):
                s2 = replace(s, seed=seed, page_seeds={}, engine=ENGINE)
                return s2, [d for d in book.book_pages(s2) if d.kind == "design"][i]

            def chosen(seed):
                st.update(seed=seed, page_seeds={}, engine=ENGINE)
                self._step_name = tr("New design")
                self._changed("seed")
            return candidate, chosen, tr("the whole booklet (each shows page {n})").format(n=i + 1 + (1 if s.cover else 0))

        def chosen(seed):
            st.update(seed=seed, page_seeds={}, engine=ENGINE)   # as New design does
            self._step_name = tr("New design")
            self._changed("seed")
        # a single page, or a poster's design, shown on one page (a poster's sheets would be too small to judge)
        one = replace(s, poster=False, fold=False, booklet=False, engine=ENGINE)
        return (lambda seed: (replace(one, seed=seed), single_page(replace(one, seed=seed)))), chosen, \
            tr("the poster's design (shown on one page)") if s.poster else tr("this page")

    def more_designs(self):
        offer = self.design_options()
        if offer is None:
            return
        from .options import Options
        Options(self, *offer).exec()

    # --- a booklet built page by page -----------------------------------------------------------------------
    def _listing(self):
        return self.state.listing

    def _show_book_page(self):
        """Turn the preview to the page being edited (a folded side holds several, so it stays put)."""
        s = self.state.settings
        if not s.fold:
            self.state.page = (1 if s.cover else 0) + self.state.book_sel

    def _edit_pages(self, on):
        st = self.state
        s = st.settings
        if on:
            # the booklet as it is now, page for page: each page keeps its pattern, design and complexity
            pages = book.book_pages(s)
            designs = [p for p in pages if p.kind == "design"]
            shown = view(st)
            p = shown.pages[shown.index] if shown.kind == "booklet" and shown.pages else None
            base = {k: getattr(s, k) for k in PAGE_KEYS}
            self._step_name = tr("Edit pages one by one")
            st.update(page_list=[{**base, "gen": d.gen, "seed": d.seed, "complexity": d.c} for d in designs])
            st.book_sel = p.idx if p is not None and p.kind == "design" else 0
        else:
            self._step_name = tr("Back to quick booklet")
            st.update(page_list=[], pages=max(2, min(MAX_BOOK_PAGES, len(s.page_list))))
            st.book_sel = 0
        self._list_changed()

    def _list_changed(self):
        """After the page list changed: show the page being edited, in the controls and the preview."""
        self.state.mirror()
        self._show_book_page()
        self.sidebar.load()
        self.sidebar.fill_pages()
        self.schedule()
        self.remember_soon()

    def _select_book_page(self, i):
        if not self._listing() or i == self.state.book_sel:
            return
        self.state.book_sel = i   # not an edit: the undo history doesn't change
        self.state.mirror()
        self._show_book_page()
        # the list isn't filled again, so a drag that starts with this click goes on
        self.sidebar.load()
        self.sidebar.show_selected_page()
        self.schedule()
        self.remember_soon()   # the remembered settings show the page being edited

    def _set_page_answer(self, on):
        if self.state.book_page is None:
            return
        self._step_name = tr("Include its answer") if on else tr("Leave its answer out")
        self.state.write_page(answer=on)
        self.sidebar.fill_pages()
        self.sidebar.sync()
        self.schedule()
        self.remember_soon()

    def _add_book_page(self):
        pl = self.state.settings.page_list
        if not pl or len(pl) >= MAX_BOOK_PAGES:
            return
        self._step_name = tr("Add page")
        new = {k: v for k, v in pl[-1].items() if k != "answer"}   # a new page has its answer, like any new page
        self.state.update(page_list=[*pl, {**new, "seed": new_seed()}])
        self.state.book_sel = len(pl)
        self._list_changed()

    def _copy_book_page(self, i):
        pl = self.state.settings.page_list
        if len(pl) >= MAX_BOOK_PAGES:
            return
        self._step_name = tr("Duplicate page")
        self.state.update(page_list=[*pl[:i + 1], {**pl[i], "seed": new_seed()}, *pl[i + 1:]])   # same settings, a new design
        self.state.book_sel = i + 1
        self._list_changed()

    def copy_pages(self, everything=False):
        """The selected page (or every page) onto the clipboard, to paste into this or another booklet."""
        if not self._listing():
            self._msg(tr("Copying pages works in a booklet built page by page: turn on Edit pages one by one."))
            return
        pl = self.state.settings.page_list
        pages = list(pl) if everything else [pl[self.state.book_sel]]
        md = QMimeData()
        # "from": this window, so closing it only touches pages it put there itself, not another Inkline's
        md.setData(PAGES_MIME, json.dumps({"app": "Inkline", "from": self._clip_id, "pages": pages}).encode("utf-8"))
        names = [NAMES.get(p.get("gen"), "page") for p in pages]
        md.setText(tr("Inkline booklet pages:") + " " + ", ".join(tr(n) for n in names))
        QGuiApplication.clipboard().setMimeData(md)
        self._msg(tr("Copied {n} pages. Paste them into a booklet with Ctrl+V.").format(n=len(pages)) if len(pages) > 1 else
                  tr("Copied page {n} ({name}). Paste it into a booklet with Ctrl+V.").format(
                      n=self.state.book_sel + 1, name=tr(names[0])))

    def _release_clipboard(self):
        """Closing: pages this window put on the clipboard stay there as their description (plain text). Data
        made in Python and still on the clipboard when Qt shuts down crashes PySide 6.12 as the app quits."""
        cb = QGuiApplication.clipboard()
        md = cb.mimeData()
        if md is None or not md.hasFormat(PAGES_MIME):
            return
        try:
            mine = json.loads(bytes(md.data(PAGES_MIME)).decode("utf-8")).get("from") == self._clip_id
        except (ValueError, AttributeError, UnicodeDecodeError):
            mine = False
        if mine:
            cb.setText(md.text())

    def paste_pages(self, raw):
        """Pages copied from Inkline, after the selected page: exactly as copied (same designs), one undo step."""
        try:
            data = json.loads(raw.decode("utf-8"))
            pages = [clean_page(p) for p in data.get("pages", []) if isinstance(p, dict)]
        except (ValueError, AttributeError, UnicodeDecodeError):
            pages = []
        pages = [p for p in pages if p.get("gen") in NAMES]
        if not pages:
            self._msg(tr("There are no pages to paste."))
            return
        if not self._listing():
            self._msg(tr("To paste pages, turn on Make a multi-page booklet, then Edit pages one by one."))
            return
        pl = self.state.settings.page_list
        room = MAX_BOOK_PAGES - len(pl)
        if room <= 0:
            self._msg(tr("A booklet holds up to {n} design pages, so there's no room to paste.").format(n=MAX_BOOK_PAGES))
            return
        kept = pages[:room]
        at = self.state.book_sel + 1
        self._step_name = tr("Paste pages") if len(kept) > 1 else tr("Paste page")
        self.state.update(page_list=[*pl[:at], *kept, *pl[at:]])
        self.state.book_sel = at
        self._list_changed()
        left = len(pages) - len(kept)
        self._msg(tr("Pasted {n} of {m} pages: a booklet holds up to {top}.").format(n=len(kept), m=len(pages), top=MAX_BOOK_PAGES)
                  if left else (tr("Pasted {n} pages after page {at}.") if len(kept) > 1 else
                                tr("Pasted 1 page after page {at}.")).format(n=len(kept), at=at))

    def _move_book_page(self, i, d):
        """Move page i by d places (↑ ↓ are ±1; a drag can be any distance)."""
        pl = list(self.state.settings.page_list)
        j = i + d
        if d == 0 or not (0 <= i < len(pl) and 0 <= j < len(pl)):
            return
        order = list(range(len(pl)))
        order.insert(j, order.pop(i))
        self._step_name = tr("Move page")
        self.state.update(page_list=[pl[k] for k in order])
        old = max(0, min(self.state.book_sel, len(pl) - 1))
        self.state.book_sel = order.index(old)   # the page being edited stays selected, wherever it went
        self._list_changed()

    def _remove_book_page(self, i):
        pl = self.state.settings.page_list
        if len(pl) < 2:
            return
        self._step_name = tr("Remove page")
        self.state.update(page_list=pl[:i] + pl[i + 1:])
        sel = self.state.book_sel
        self.state.book_sel = sel - 1 if sel > i else sel
        self._list_changed()

    def step_page(self, d):
        s, v = self.state.settings, view(self.state)
        if v.kind not in ("booklet", "photobook", "fold"):
            return False
        self.state.page = max(0, min(self.state.page + d, v.count - 1))
        if v.kind == "photobook" and self.state.photos:   # paging selects that page's photo, to crop what's shown
            self.state.sel = max(0, min(self.state.page - (1 if s.pcover else 0), len(self.state.photos) - 1))
            self.sidebar.fill_photos()
            self.sidebar.load_crop()
        p = v.pages[max(0, min(self.state.page, v.count - 1))] if v.kind == "booklet" and v.pages else None
        if p is not None and p.kind == "design" and self._listing() and p.idx != self.state.book_sel:
            self.state.book_sel = p.idx   # paging to a design page edits that page
            self.state.mirror()
            self.sidebar.load()
            self.sidebar.fill_pages()
        self.schedule()
        return True

    def _swap_page(self, new):
        key = getattr(self.sidebar, "current_key", None)
        if key is None:
            return
        seeds = {k: v for k, v in (self.state.settings.page_seeds or {}).items() if str(k) != str(key)}
        if new:
            import random
            seeds[key] = random.randrange(4294967296)
        self.state.update(page_seeds=seeds)
        self._changed("page_seeds")

    # --- a page arranged by hand (inkengine.arrange; the preview's Arranger) -------------------------------------
    def _arrange_start(self, again="", start=None):
        """Arrange the page (or On the sheet → Free layout): its boxes, laid out as the page is now (start: the
        sheet it was; a booklet page: one design); with again, Start again from that layout. Every design keeps the
        settings it has now (arrange.with_page_keys)."""
        st = self.state
        s = st.settings
        if s.mode != "make" or s.poster or (s.booklet and st.book_page is None):
            return
        start = again or (start if start in arrange.STARTS else None)
        base = replace(s, sheet="one") if s.booklet else s
        items = arrange.with_page_keys(arrange.starting_layout(base, start), s)
        self._step_name = tr("Start again") if again and st.arranging else tr(
            "Arrange the page" if s.booklet else "Free layout")
        if not s.booklet:
            st.update(sheet="free")
        st.set_layout(items)
        st.layout_sel = -1
        st.design_sel = next((k for k, it in enumerate(items) if it["kind"] == "design"), 0)
        self._arranged()

    def _arrange_stop(self):
        """Back to a fixed layout: the page as one design again (the one being changed), the boxes gone (Undo brings
        them back)."""
        st = self.state
        if not st.arranging:
            return
        self._step_name = tr("Back to a fixed layout")
        if st.listing:
            pl = list(st.settings.page_list)
            page = {k: v for k, v in pl[st.book_sel].items() if k != "layout"}
            page.update({k: getattr(st.settings, k) for k in PAGE_KEYS if k != "seed"})
            pl[st.book_sel] = page
            st.update(page_list=pl)
        else:
            st.update(sheet="one", layout=[])
        st.layout_sel = -1
        self._arranged()

    def _arranged(self):
        """After the boxes changed (not a drag): the controls show the design being changed; draw again."""
        self.state.mirror()
        self.sidebar.load()
        if self.state.listing:
            self.sidebar.fill_pages()
        self._sync_arranger()
        self.schedule()
        self.remember_soon()

    def _arranged_text_items(self, key):
        """A title typed, or the Name line turned on, on a page arranged by hand without a place for it: one at the top
        (in the same undo step)."""
        st = self.state
        s, items = st.settings, st.layout
        kind = "title" if key == "title" else "name"
        if (kind == "title" and not s.title.strip()) or (kind == "name" and not s.name_line):
            return
        if any(it["kind"] == kind for it in items) or len(items) >= arrange.MAX_ITEMS:
            return
        st.set_layout([*items, arrange.new_item(kind, items, box=self._top_box(kind))])
        self._sync_arranger()

    def _top_box(self, kind):
        return [0, 0, 0.55, 0.06] if kind == "title" else [0.6, 0, 0.4, 0.06]

    def _arrange_add(self, kind):
        if kind == "design":   # which pattern: the All patterns window
            from .layout import show_all_patterns
            from .sidebar import GEN_OPTIONS
            d = show_all_patterns(self, NAMES, dict(GEN_OPTIONS), self.state.settings.gen,
                                  lambda gen: self.add_box("design", gen))
            self._add_patterns = d
            d.open()
        elif kind == "image":   # which picture: the system's file chooser
            picked = self._pick_image()
            if picked:
                self.add_box("image", **picked)
        else:
            self.add_box(kind)

    def _pick_image(self):
        """A picture file chosen with the system's file chooser, as an image box keeps it: {"image", "name", "aspect"}
        (aspect: its width over its height as shares of the arranged area), or None (cancelled, or not a picture)."""
        f = chosen.ask_open(self, tr("Choose a picture"), self.last_dir, tr(IMAGE_FILTER))
        if not f:
            return None
        self.last_dir = chosen.folder(f, self.last_dir)
        from PySide6.QtGui import QImage
        try:
            with chosen.reading(f) as local:   # (Android: a copy of what its file chooser gave)
                img = QImage(str(local))
        except OSError:
            img = QImage()
        data = arrange.image_data(img)
        if not data:
            self._msg(tr("Couldn't read {files} as an image. Try PNG, JPEG or WebP.").format(files=chosen.name(f)))
            return None
        g = geometry(self.state.settings, PREVIEW_DPI)
        return {"image": data, "name": chosen.name(f), "aspect": (img.width() / img.height()) / (g.box.w / g.box.h)}

    def _replace_image(self):
        """The selected image box → Choose another picture…: the new one in its place and at its size."""
        st = self.state
        k, items = st.layout_sel, st.layout
        if not (0 <= k < len(items)) or items[k].get("kind") != "image":
            return
        picked = self._pick_image()
        if not picked:
            return
        st.write_item(k, image=picked["image"], name=picked["name"][:arrange.MAX_NAME])
        self._step_name = tr("Choose another picture")
        self._arranged()

    def add_box(self, kind, gen=None, image=None, name="", aspect=None):
        """Add a box to the page being arranged (a design: of the pattern gen, with the options Create shows; an
        image: its data, the file's name and its shape, from _pick_image)."""
        st = self.state
        items = st.layout
        if not st.arranging:
            return
        if len(items) >= arrange.MAX_ITEMS:
            self._msg(tr("A page holds up to {n} boxes.").format(n=arrange.MAX_ITEMS))
            return
        if kind == "image" and len(arrange.images(items)) >= arrange.MAX_IMAGES:
            self._msg(tr("A page holds up to {n} of your own pictures.").format(n=arrange.MAX_IMAGES))
            return
        new = arrange.new_item(kind, items, gen=gen, box=self._top_box(kind) if kind in ("title", "name") else None,
                               image=image, name=name, aspect=aspect)
        if kind == "design":
            new = arrange.with_page_keys([new], st.settings)[0]
            new["gen"] = gen
        self._step_name = {"design": tr("Add design"), "text": tr("Add text box"), "line": tr("Add line"),
                           "title": tr("Add title"), "name": tr("Add Name line"), "picture": tr("Add picture"),
                           "image": tr("Add your own picture")}[kind]
        st.set_layout([*items, new])
        st.layout_sel = len(items)
        if kind == "design":
            st.design_sel = len(items)
        if kind == "name" and not st.settings.name_line:   # a Name line to see: Page text's switch on
            st.update(name_line=True)
        if kind == "title" and not st.settings.title.strip():
            self._msg(tr("Type the title under Page text → Title."))
        self._arranged()

    def _layout_selected(self, k):
        """A box chosen on the preview (not an edit): a design's options show in Create's controls."""
        st = self.state
        st.layout_sel = k
        items = st.layout
        if 0 <= k < len(items) and items[k].get("kind") == "design" and k != st.design_sel:
            st.design_sel = k
            st.mirror()
            self.sidebar.load()
            self._last = _Snapshot(st)   # the next step starts from this design
        else:
            self.sidebar.sync()
        self.preview.page.setAccessibleDescription(self._page_description(self._view) if self._view else "")

    def _layout_changed(self, items, how):
        """A box moved or resized on the preview: one undo step for a whole drag; nudges close together join."""
        st = self.state
        st.set_layout(arrange.shown(items))   # (the boxes as drawn: mirrored back in Arabic and Hebrew)
        self._step_name = {"move": tr("Move box"), "resize": tr("Resize box"), "nudge": tr("Move box"),
                           "size": tr("Resize box")}[how]
        self._timed = how in ("nudge", "size")   # key presses close together: one step
        self.schedule()
        self.remember_soon()

    def _remove_box(self, k):
        st = self.state
        items = st.layout
        if not 0 <= k < len(items):
            return
        if len(items) == 1:
            self._msg(tr("A page needs at least one box. Back to a fixed layout, under Design, lays it out again."))
            return
        self._step_name = tr("Delete box")
        st.set_layout(items[:k] + items[k + 1:])
        st.layout_sel = -1
        if st.design_sel > k:
            st.design_sel -= 1
        self._arranged()

    def _duplicate_box(self, k):
        st = self.state
        items = st.layout
        if not 0 <= k < len(items):
            return
        if len(items) >= arrange.MAX_ITEMS:
            self._msg(tr("A page holds up to {n} boxes.").format(n=arrange.MAX_ITEMS))
            return
        if items[k].get("kind") == "image" and len(arrange.images(items)) >= arrange.MAX_IMAGES:
            self._msg(tr("A page holds up to {n} of your own pictures.").format(n=arrange.MAX_IMAGES))
            return
        x, y, w, h = items[k]["box"]
        copy = {key: v for key, v in items[k].items() if key != "seed"}
        # down and along, towards the line's end as it's drawn (to the left in Arabic and Hebrew: page_box)
        copy["box"] = arrange.clean_box([x + 0.03, y + 0.03, w, h])
        if copy["kind"] == "design":   # the same settings, its own design
            copy["n"] = arrange.free_slot(items)
        self._step_name = tr("Duplicate box")
        st.set_layout([*items, copy])
        st.layout_sel = len(items)
        if copy["kind"] == "design":
            st.design_sel = len(items)
        self._arranged()

    def _order_box(self, k, front):
        st = self.state
        items = list(st.layout)
        item = items.pop(k)
        items = [*items, item] if front else [item, *items]
        new = len(items) - 1 if front else 0
        if st.design_sel == k:
            st.design_sel = new
        elif front and st.design_sel > k:
            st.design_sel -= 1
        elif not front and st.design_sel < k:
            st.design_sel += 1
        self._step_name = tr("Bring to front") if front else tr("Send to back")
        st.set_layout(items)
        st.layout_sel = new
        self._arranged()

    def _box_menu(self, k, pos):
        """A box's menu (a right click, a long press, the Menu key): duplicate, delete, its size a step at a time (as
        Alt and the arrows), its place in the pile. The keys are written as this computer writes them (⌘D on a Mac),
        the arrows as they point on the screen: right to left, the box ends on the left, so Wider is Alt+←."""
        from .shortcuts import native
        items = self.state.layout
        if not 0 <= k < len(items):
            return
        m = QMenu(self)
        m.addAction(tr("Duplicate") + "\t" + native("Ctrl+D"), lambda: self._duplicate_box(k))
        m.addAction(tr("Delete") + "\t" + native(QKeySequence.StandardKey.Delete), lambda: self._remove_box(k))
        size = m.addMenu(tr("Box size"))
        rtl = self.isRightToLeft()
        out, back = ("Left", "Right") if rtl else ("Right", "Left")
        for name, key, dx, dy in (("Wider", out, 1, 0), ("Narrower", back, -1, 0), ("Taller", "Down", 0, 1),
                                  ("Shorter", "Up", 0, -1)):
            dx = -dx if rtl else dx   # the arrow's way on the screen: the end edge moves that way
            size.addAction(tr(name) + "\t" + native("Alt+" + key), lambda dx=dx, dy=dy: self._size_box(k, dx, dy))
        m.addSeparator()
        front = m.addAction(tr("Bring to front"), lambda: self._order_box(k, True))
        back = m.addAction(tr("Send to back"), lambda: self._order_box(k, False))
        front.setEnabled(k < len(items) - 1)
        back.setEnabled(k > 0)
        self._box_menu_shown = m
        m.popup(self.preview.page.mapToGlobal(pos.toPoint()))

    def _size_box(self, k, dx, dy):
        """The box's menu → Box size: a step wider, narrower, taller or shorter, as Alt and an arrow."""
        ar = self.preview.page.arranger
        if ar.sel != k:
            ar.select(k)
        ar.resize_by(dx, dy)

    def _arrange_text(self, key, value):
        """The selected box's own setting, from Arrange's options: a text box's text, size, alignment or boldness, a
        picture's picture, an image's style, brightness or contrast."""
        st = self.state
        k, items = st.layout_sel, st.layout
        owns = {"text": ("text", "size", "align", "bold"), "picture": ("picture",),
                "image": ("style", "brightness", "contrast")}
        if not (0 <= k < len(items)) or key not in owns.get(items[k].get("kind"), ()):
            return
        st.write_item(k, **{key: value})
        self._step_name = tr({"text": "Text box", "picture": "Picture"}.get(items[k]["kind"]) or
                             {"brightness": "Brightness", "contrast": "Contrast"}.get(key, "Style"))
        self._timed = key in ("brightness", "contrast")   # a slider dragged or stepped: one undo step, as Zoom
        self._typed = self.sidebar.text_box_text if key == "text" else None
        self._sync_arranger()
        self.schedule()
        self.remember_soon()

    def _shown_arranged(self, v):
        """The page the preview shows, when it's the page being arranged (else None)."""
        st = self.state
        if v is None or not st.arranging:
            return None
        if v.kind == "page" and not st.settings.booklet:
            return single_page(st.settings)
        if v.kind == "booklet" and v.pages and st.listing:
            p = v.pages[v.index]
            if p.kind == "design" and p.idx == st.book_sel and p.layout:
                return p
        return None

    def _sync_arranger(self, v=None):
        """The preview's boxes: those of the page shown when it's being arranged, else none."""
        from PySide6.QtCore import QRectF
        v = v or self._view
        spec = self._shown_arranged(v)
        page = self.preview.page
        if spec is None:
            page.arranger.set_items([], QRectF(0, 0, 1, 1), -1)
            return
        g = geometry(self.state.settings, PREVIEW_DPI)
        a = arrange.layout_area(g, spec)
        page.arranger.set_items(arrange.shown(self.state.layout), QRectF(a.x / g.W, a.y / g.H, a.w / g.W, a.h / g.H),
                                self.state.layout_sel)

    def _focus_moved(self, *_a):
        self._focus_moves += 1

    def _drag_ended(self):
        self._pan_start = None
        self._drags += 1

    def _sync_actions(self):
        """The File menu's saves are enabled exactly when the footer's buttons are (2.x clicked the button); New
        design and More designs only where a design is made up (a photo's page is the photo: they'd do nothing)."""
        if hasattr(self, "act_pdf"):
            sb = self.sidebar
            make = self.state.settings.mode == "make"
            for a in (self.act_new, self.act_more, self.act_number):
                a.setEnabled(make)
            if sb.new_design.isHidden() == make:   # the toolbar has them only on Create
                sb.new_design.setVisible(make)
                self._fit_toolbar()
            # Ctrl+E saves Edit → Settings' format, or PDF when that can't save this page (SVG of a photo)
            buttons = {"pdf": sb.pdf_btn, "png": sb.png_btn, "svg": sb.svg_btn}
            fmt = getattr(self, "_save_format", "pdf")
            fmt = fmt if buttons[fmt].isEnabled() else "pdf"
            second = "pdf" if fmt == "png" else "png"
            for kind, a in (("pdf", self.act_pdf), ("png", self.act_png), ("svg", self.act_svg)):
                a.setShortcut(QKeySequence("Ctrl+E" if kind == fmt else "Ctrl+Shift+E" if kind == second else ""))
            if sb.save_format != fmt:
                sb.save_format = fmt
                sb.save_tips(self.state.settings)
            for a, b in ((self.act_pdf, sb.pdf_btn), (self.act_png, sb.png_btn), (self.act_svg, sb.svg_btn)):
                a.setEnabled(b.isEnabled())
                a.setToolTip(b.toolTip())

    def _rail_key(self, key):
        b = self.sidebar.rail.buttons[key]
        if b.isEnabled():
            b.click()
        else:   # Booklet with a photo: say why nothing happened
            self._msg(tr("A photo book is made on the Photo page.") if theme.TOUCH["on"] else
                      tr("A photo book is made on the Photo page (Ctrl+2)."))

    # --- touch screens -------------------------------------------------------------------------------------
    def set_touch(self, on, save=True):
        """Larger controls for a finger, the menus in the toolbar, and one column below theme.ONE_COLUMN_WIDTH (Edit →
        Settings → Appearance; always on Android)."""
        theme.TOUCH["on"] = bool(on)
        self.menuBar().setVisible(not on)
        self.menu_btn.setVisible(bool(on))
        self.sidebar.keys.setVisible(not on)   # the keyboard shortcuts: no keyboard
        self.act_shortcuts.setVisible(not on)  # (and Help → Keyboard shortcuts)
        self.sidebar.set_touch(on)             # hints say tap and pinch rather than click and scroll
        if on:
            self.setMinimumSize(360, 480)   # the bottom bar's six entries
        else:
            self.setMinimumSize(900, 600)
        theme.apply(QApplication.instance())
        self.preview.set_pad(theme.TOUCH_STAGE_PAD if on else theme.STAGE_PAD)
        self.preview.page.update()
        if self.state.photos:   # the lists' rows as tall as their buttons now are
            self.sidebar.fill_photos()
        if self.state.listing:
            self.sidebar.fill_pages()
        self._arrange(bool(on) and self.width() < theme.ONE_COLUMN_WIDTH)
        self._fit_guide()
        self._fit_tablet()
        self._fit_toolbar()
        if save and self.remember:
            err = config.write("preferences.json", {**config.read("preferences.json"), "touch": bool(on)}, "Preferences")
            if err:
                self._msg(err)

    def _first_focus(self, old, new):
        """The window's first focus, given when it opens, lands on the rail's first page (or, on a phone, the toolbar's
        first button): a focus ring nobody asked for, round the page chosen it looks like a second thing chosen. Nothing
        has the focus at the start; the first Tab goes to the rail."""
        if new is None or new.window() is not self:
            return
        self._fit_toolbar()   # shown, with the sidebar at its width: the toolbar's room is known
        QApplication.instance().focusChanged.disconnect(self._first_focus)
        bars = (self.sidebar.rail, self.sidebar.toolbar, getattr(self, "bottom", None))   # a phone's: New design
        if old is None and any(bar is not None and bar.isAncestorOf(new) for bar in bars):
            QTimer.singleShot(0, self, new.clearFocus)

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        if not theme.TOUCH["on"]:
            self._fit_toolbar()
        if theme.TOUCH["on"]:
            narrow = self.width() < theme.ONE_COLUMN_WIDTH
            if narrow != self._narrow:
                self._arrange(narrow)
            elif narrow:
                self._fit_guide()   # one column, a new size: the guide fills the window still
            self._fit_tablet()
            self._fit_toolbar()

    def _arrange(self, narrow):
        """Put the same rail, options, toolbar, preview and status line in the wide layout (rail | page | preview)
        or, phone width, in one column: the toolbar, the page or the preview, the status line, the bottom bar."""
        if narrow == self._narrow:   # laid out so already (the window is built wide)
            return
        sb = self.sidebar
        focused = QApplication.focusWidget()   # moving the widgets hides them for a moment: keep the focus where it was
        parts = (sb.rail, sb, sb.toolbar, self.preview, sb.statusbar, self.bottom)
        central = QWidget()
        central.setObjectName("central")
        for w in parts:
            w.setParent(central)   # out of the old layout (the old central goes, without them)
        if narrow:
            col = QVBoxLayout(central)
            col.setContentsMargins(0, 0, 0, 0)
            col.setSpacing(0)
            self.turns = QStackedWidget()
            self.turns.addWidget(sb)
            self.turns.addWidget(self.preview)
            col.addWidget(sb.toolbar)
            col.addWidget(self.turns, 1)
            col.addWidget(sb.statusbar)
            col.addWidget(self.bottom)
            sb.rail.hide()
            self.bottom.show()
        else:
            lay = QHBoxLayout(central)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(0)
            lay.addWidget(sb.rail)
            lay.addWidget(sb)
            right = QVBoxLayout()
            right.setContentsMargins(0, 0, 0, 0)
            right.setSpacing(0)
            right.addWidget(sb.toolbar)
            right.addWidget(self.preview, 1)
            right.addWidget(sb.statusbar)
            lay.addLayout(right, 1)
            self.turns = None
            self.bottom.hide()
            sb.rail.show()
        for w in (sb, sb.toolbar, self.preview, sb.statusbar):
            w.show()
        sb.set_full_width(narrow)
        self._narrow = narrow
        self._fit_toolbar()
        self.setCentralWidget(central)
        self._page_shown(sb.page_key())
        self._match_bottom()
        self._fit_guide()
        if focused is not None and focused.isVisible():
            focused.setFocus()

    def _fit_toolbar(self):
        """Touch-sized buttons don't all fit: the toolbar keeps what's used most, the rest being in the menus (the
        brand; Save PNG and SVG and More designs in File and View; in one column, Save PDF too)."""
        sb = self.sidebar
        touch = theme.TOUCH["on"]
        make = self.state.settings.mode == "make"   # More designs only where designs are made up
        for w in (sb.brand, sb.png_btn, sb.svg_btn):
            w.setVisible(not touch)
        sb.more_btn.setVisible(make and not touch)
        phone = touch and self._narrow
        sb.pdf_btn.setVisible(not phone)
        sb.presets_btn.setVisible(not phone)   # in the Menu button instead
        if hasattr(self, "menu_btn"):   # not yet while the window is built (set_touch fits it again once it is)
            self.menu_btn.presets.setVisible(phone)
        m = 8 if touch and self._narrow else 14
        sb.toolbar.layout().setContentsMargins(m, 8, m, 8)
        if touch and not phone and make:   # a tablet: More designs too, when the toolbar has room for it
            room = self.width() - sb.rail.width() - sb.width()
            sb.toolbar.layout().invalidate()   # measured without it (hidden above)
            sb.more_btn.setVisible(sb.toolbar.sizeHint().width() + theme.PAIR_GAP + sb.more_btn.sizeHint().width() <= room)
        if not touch:   # a longer language or a wider font: the brand gives way before a button is cut short
            room = self.width() - sb.rail.width() - sb.width()
            sb.toolbar.layout().invalidate()
            sb.brand.setVisible(sb.toolbar.sizeHint().width() <= room)

    def _fit_tablet(self):
        """Touch, wide (a tablet held sideways): a portrait page is as tall as the window lets it be, so the room
        beside it that it can't use goes to the options, up to theme.TOUCH_SIDEBAR_WIDTH; a landscape page keeps it."""
        sb, page = self.sidebar, self.preview.page
        least = theme.SIDEBAR_WIDTH
        if theme.TOUCH["on"] and not self._narrow:
            img = page.image
            aspect = img.width() / img.height() if img is not None and img.height() else 8.5 / 11
            pad = self.preview.pad()
            needs = page.height() * aspect + 2 * pad   # the preview's width that shows the page as tall as it can be
            spare = self.width() - sb.rail.width() - theme.SIDEBAR_WIDTH - needs
            least += int(max(0, min(theme.TOUCH_SIDEBAR_WIDTH - theme.SIDEBAR_WIDTH, spare)))
        if sb.least != least:
            sb.least = least
            sb.fit_width()

    def _bottom_chosen(self, key):
        if key == "preview":
            if self.turns is not None:
                self.turns.setCurrentWidget(self.preview)
            self.bottom.show_key("preview")
            return
        self.sidebar._rail_chosen(key)

    def _page_shown(self, key):
        """A page of options shown (the bottom bar, the Ctrl+1 to 5 keys, a field revealed): in one column, the page
        rather than the preview."""
        if self.turns is not None:
            self.turns.setCurrentWidget(self.sidebar)
        self.bottom.show_key(key)

    def _match_bottom(self):
        for key, b in self.sidebar.rail.buttons.items():
            self.bottom.buttons[key].setEnabled(b.isEnabled())
            self.bottom.buttons[key].setToolTip(b.toolTip())

    # --- themes ----------------------------------------------------------------------------------------
    def themes_offered(self):
        shown = config.read("preferences.json").get("themes_offered") if self.remember else None
        return [k for k in theme.EXTRA_THEMES if isinstance(shown, list) and k in shown]

    def _fill_theme_menu(self):
        """View → Theme: following the system, light, dark, and the extras turned on in Settings."""
        self.theme_menu.clear()
        self.theme_actions = {}
        for key in theme.offered(self.themes_offered()):
            a = self.theme_menu.addAction(tr(theme.THEME_NAMES[key]))
            a.setCheckable(True)
            a.setChecked(key == theme.CHOSEN["name"])
            a.triggered.connect(lambda _on=False, k=key: self.set_theme(k))
            self.theme_actions[key] = a

    def set_theme(self, key):
        """Use a theme now, and from the next start."""
        theme.use_theme(QApplication.instance(), key)
        self.preview.page.update()
        for k, a in getattr(self, "theme_actions", {}).items():
            a.setChecked(k == key)
        if self.remember:
            err = config.write("preferences.json", {**config.read("preferences.json"), "theme": key}, "Preferences")
            if err:
                self._msg(err)
        self._msg(tr("Using the {theme} theme.").format(theme=tr(theme.THEME_NAMES[key])) if key != "system" else
                  tr("Following the system's light or dark look."))
        if theme.DESKTOP["on"]:
            self._msg(tr("Your desktop's style is on, so the theme only colours the preview. Turn it off under View to "
                         "see the theme everywhere."))

    def offer_theme(self, key, on):
        """Turn an extra theme on or off in the theme lists; turning off the one in use goes back to the system's."""
        shown = [k for k in self.themes_offered() if k != key] + ([key] if on else [])
        if self.remember:
            err = config.write("preferences.json", {**config.read("preferences.json"),
                                                    "themes_offered": [k for k in theme.EXTRA_THEMES if k in shown]},
                               "Preferences")
            if err:
                self._msg(err)
        if not on and theme.CHOSEN["name"] == key:
            self.set_theme("system")
        self._fill_theme_menu()

    def _toggle_desktop_style(self, on):
        theme.use_desktop(QApplication.instance(), on)
        self.preview.page.update()
        if self.remember:
            err = config.write("preferences.json", {**config.read("preferences.json"), "desktop_style": bool(on)},
                               "Preferences")
            if err:
                self._msg(err)
        self._msg(tr("Using your desktop's style ({name}).").format(name=theme.desktop_style_name().capitalize()) if on
                  else tr("Using Inkline's own style."))

    def _choose_language(self, code):
        """View → Language: remembered, and used from the next start (the window is built in its language)."""
        for c, a in self.lang_actions.items():
            a.setChecked(c == code)
        err = config.write("preferences.json", {**config.read("preferences.json"), "language": code}, "Preferences")
        if err:
            self._msg(err)
            return
        from inkengine import qt
        if code == "ja" and not qt.japanese_family():   # said in the language in use: Japanese can't be shown yet
            self._msg(tr("No Japanese font was found, so Japanese would show as empty boxes. Install one, such as "
                         "Noto Sans CJK JP (on Linux, the fonts-noto-cjk package), then restart Inkline."))
        elif code == "zh" and not qt.cjk_family("zh"):
            self._msg(tr("No Chinese font was found, so Chinese would show as empty boxes. Install one, such as "
                         "Noto Sans CJK SC (on Linux, the fonts-noto-cjk package), then restart Inkline."))
        elif code == "ko" and not qt.cjk_family("ko"):
            self._msg(tr("No Korean font was found, so Korean would show as empty boxes. Install one, such as "
                         "Noto Sans CJK KR (on Linux, the fonts-noto-cjk package), then restart Inkline."))
        elif code == i18n.LANG:
            self._msg(tr("Inkline is in {language}.").format(language=i18n.LANGUAGES[code]))
        else:   # said in the language chosen, which the person can read
            i18n_next = i18n.catalog(code)
            text = "Restart Inkline to use {language}."
            self._msg(i18n_next.get(text, text).format(language=i18n.LANGUAGES[code]))

    def _toggle_test_page(self):
        self.state.update(testpage=not self.state.settings.testpage)
        self.sidebar.load()
        self._changed("testpage")

    # --- photos --------------------------------------------------------------------------------------
    def open_images(self, append=False):
        files = chosen.ask_open_many(self, tr("Add photos" if append else "Open image"), self.last_dir,
                                     tr(IMAGE_FILTER))
        if files:
            self.last_dir = chosen.folder(files[0], self.last_dir)
            self._load_files(files, append)

    def _load_files(self, files, append):
        ok, bad, opened = [], [], []
        for f in (files if append else files[:1]):
            try:
                with chosen.reading(f) as local:   # (Android: a copy of what its file chooser gave)
                    p = photo.load_photo(local)
                p.name = chosen.name(f)
                ok.append(p)
                opened.append(chosen.absolute(f))
            except OSError:
                bad.append(chosen.name(f))
        if bad:
            self._msg(tr("Couldn't read {files} as an image. Try PNG, JPEG or WebP.").format(files=", ".join(bad)))
        st = self.state
        room = MAX_PHOTOS - len(st.photos) if append and st.photos else MAX_PHOTOS
        self._add_recent(opened[:max(0, room)])   # only the photos add_photos will keep
        if ok:
            self.add_photos(ok, append)

    # File → Open recent: the photos opened lately, newest first, kept in recent.json
    def _add_recent(self, paths):
        if not paths or not self.remember:
            return
        newest = list(dict.fromkeys(reversed(paths)))   # newest first, each file once
        self._set_recent(newest + [p for p in self.recent if p not in newest])

    def _set_recent(self, paths):
        self.recent = paths[:MAX_RECENT]
        self.recent_menu.setEnabled(bool(self.recent))
        self._write_recent("Recent photos")

    def _write_recent(self, what):
        if self.remember:
            err = config.write("recent.json", {"photos": self.recent, "projects": self.recent_projects}, what)
            if err:
                self._msg(err)

    # --- projects (.inkline files) ------------------------------------------------------------------------
    def _unsaved(self):
        """Changes the project file doesn't have: an undo step, or (in a project) its class set."""
        if not self.history.isClean():
            return True
        return self.project_path is not None and \
            project.class_set(self.sidebar.class_set()) != project.class_set(self._saved_class_set)

    def step_copy(self, d):
        """The copy pager: show the class set's next or previous copy in the preview."""
        cs = self.sidebar.class_set_view()
        if cs is None:
            return
        self.state.copy = max(0, min(self.state.copy + d, cs.count - 1))
        self.schedule()

    def _class_set_changed(self):
        """Copies, Names or their switches changed: the preview (it shows one of the copies), the title's unsaved
        mark, and a recovery copy as for any change."""
        self.schedule()
        self._update_title()
        if self.keeper is not None and self.project_path is not None and not self._keep_timer.isActive():
            self._keep_timer.start()

    def _update_title(self, *_a):
        name = project.title(self.project_path) if self.project_path else ""
        # untitled work shows no unsaved mark: it was never a file (and the settings are remembered anyway)
        self.setWindowTitle(f"{name}[*] — Inkline {self.version}" if name else f"Inkline {self.version}")
        if name:
            self.setWindowModified(self._unsaved())

    def _ask_to_save(self):
        """Before the work is replaced: True to go on (saved, or the changes aren't wanted), False to stop."""
        if not self._unsaved():
            return True
        name = project.title(self.project_path) if self.project_path else ""
        box = QMessageBox(QMessageBox.Icon.Question, tr("Save changes?"),
                          tr("Save the changes to “{name}”?").format(name=name) if name else tr("Save your work as a project first?"),
                          QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard
                          | QMessageBox.StandardButton.Cancel, self)
        box.button(QMessageBox.StandardButton.Discard).setText(tr("Don't save"))
        box.setInformativeText(tr("Your changes will be lost if you don't save them."))
        box.setDefaultButton(QMessageBox.StandardButton.Save)
        answer = box.exec()
        if answer == QMessageBox.StandardButton.Save:
            return self.save_project()
        return answer == QMessageBox.StandardButton.Discard

    def _use_project(self, proj, path):
        """Make what the project holds the work in the window, with a fresh history."""
        st = self.state
        st.settings, st.photos, st.sel, st.book_sel, st.page = proj.settings, list(proj.photos), proj.sel, proj.book_sel, 0
        st.copy = 0   # another class set: its first copy
        st.mirror()
        self.project_path = path
        self.sidebar.load()
        self.sidebar.fill_photos()
        self.sidebar.fill_pages()
        self.sidebar.load_crop()
        self.act_test.setChecked(False)
        self.sidebar.only_pages.clear()   # another book: every page again
        self.sidebar.set_class_set(proj.class_set)   # the project's class set, or none
        self._saved_class_set = project.class_set(proj.class_set or {})
        self.history.clear()        # Undo doesn't reach back into the work that was open before
        self._last = _Snapshot(st)
        self.history.setClean()
        self._keep_copy()           # nothing unsaved now: no copy
        self._update_title()
        self.schedule()
        self.remember_soon()

    def new_project(self):
        if not self._ask_to_save():
            return
        fresh = replace(State().settings, **(settings.defaults() if self.remember else {}))
        self._use_project(project.Project(fresh), None)
        self._msg(tr("New project, with your paper settings from Edit → Settings.") if self.remember and settings.defaults()
                  else tr("New project. Settings are back to their defaults."))

    def open_project(self, path=None):
        asked = path is None
        if asked:   # asked before the file is chosen, as other apps do
            if not self._ask_to_save():
                return False
            path = chosen.ask_open(self, tr("Open project"), self.last_dir, tr(project.FILTER))
            if not path:
                return False
        name = chosen.name(path)
        if not chosen.exists(path):   # found missing before asking about the work open now
            self._msg(tr("Couldn't find {name}. It may have been moved or deleted.").format(name=name))
            if path in self.recent_projects:
                self._set_recent_projects([p for p in self.recent_projects if p != path])
            return False
        if not asked and not self._ask_to_save():
            return False
        try:
            with chosen.reading(path) as local:
                proj = project.load(local)
        except project.ProjectError as why:
            self._msg(tr("Couldn't open {name}: it {why}. Choose another project, or a copy of this one.").format(
                name=name, why=tr(str(why))))
            return False
        except OSError:
            self._msg(tr("Couldn't open {name}. Check that you're allowed to read it.").format(name=name))
            return False
        self.last_dir = chosen.folder(path, self.last_dir)
        self._use_project(proj, chosen.absolute(path))
        self._add_recent_project(self.project_path)
        lost = proj.skipped
        self._msg(((tr("Opened {name}, without {n} damaged photos.") if lost > 1 else
                    tr("Opened {name}, without 1 damaged photo.")) if lost else tr("Opened {name}.")).format(name=name, n=lost))
        return True

    def save_project(self):
        if self.project_path is None:
            return self.save_project_as()
        return self._write_project(self.project_path)

    def save_project_as(self):
        name = project.title(self.project_path) if self.project_path else tr("My project")
        path = self._ask_path(tr("Save project"), name, project.EXT, project.FILTER)
        return self._write_project(path) if path else False

    def _write_project(self, path):
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)   # big photos take a moment to pack
        try:
            cs = self.sidebar.class_set()
            with chosen.writing(path) as local:
                project.save(local, self.state, self.version, project.class_set_json(cs))
        except (OSError, ValueError):
            self._msg(tr("Couldn't save {name}. Check that the folder exists and you can write to it.").format(
                name=chosen.name(path)))
            return False
        finally:
            QApplication.restoreOverrideCursor()
        self.project_path = chosen.absolute(path)
        self._saved_class_set = project.class_set(cs)
        self.history.setClean()
        self._keep_copy()           # saved: the recovery copy goes
        self._update_title()
        self._add_recent_project(self.project_path)
        self._msg(tr("Saved {name}.").format(name=chosen.name(path)))
        return True

    def open_file(self, path):
        """A file named at start, or opened from the file manager (macOS sends it to the running app): a project
        opens, a template is imported."""
        if path.lower().endswith("." + template.EXT):
            return self.import_template(path)
        if path.lower().endswith("." + wordlists.EXT):
            return self.import_word_list(path)
        return self.open_project(path)

    # --- templates (.inklinetemplate files): a design to share, without photos or names --------------------
    def export_template(self, preset=None):
        """File → Export template… (the design open now), or Presets → Share… (a saved preset)."""
        if preset is not None:
            values = self.saved_presets.get(preset)
            if values is None:
                return False
            st = State()
            st.apply_preset(values)
            s, name = st.settings, preset
        else:
            s = self.state.settings
            name = project.title(self.project_path) if self.project_path else ""
        d = self._export_dialog(name)
        if d.exec() != QDialog.DialogCode.Accepted:
            return False
        name, description = d.values()
        filename = "".join("-" if c in '/\\:*?"<>|' else c for c in template.clean_text(name, template.MAX_NAME))
        path = self._ask_path(tr("Export template"), filename.strip(". ") or tr("Template"), template.EXT, template.FILTER)
        if not path:
            return False
        try:
            with chosen.writing(path) as local:
                template.save(local, s, name, description, self.version)
        except (OSError, ValueError):
            self._msg(tr("Couldn't save {name}. Check that the folder exists and you can write to it.").format(
                name=chosen.name(path)))
            return False
        self._msg(tr("Exported the template {name}. Photos and names aren't in it.").format(name=chosen.name(path)))
        return True

    def share_template(self):
        """File → Share in the gallery…: the design open now, checked as the gallery takes templates, then GitHub's
        Share a template form opened in the browser, filled in. Nothing is sent until the person presses Submit
        there. A template too long for a link goes on the clipboard, to paste into the form."""
        from . import share
        name = project.title(self.project_path) if self.project_path else ""
        d = self._share_dialog(self.state.settings, name)
        if d.exec() != QDialog.DialogCode.Accepted:
            return False
        raw, languages, age, author = d.values()
        url, whole = share.issue_url(raw, languages, age, author)
        if not whole:
            QGuiApplication.clipboard().setText(share.compact(raw))
        if not QDesktopServices.openUrl(QUrl.fromEncoded(url.encode("ascii"))):
            QGuiApplication.clipboard().setText(url)
            self._msg(tr("Couldn't open your browser. The form's link is on the clipboard: paste it into your browser."))
            return False
        if whole:
            self._msg(tr("The gallery's form is open in your browser, filled in. Read it, then press Submit."))
        else:
            self._msg(tr("The gallery's form is open in your browser. The template is too long for the link, so it's "
                         "on the clipboard: paste it into the form, then press Submit."))
        return True

    def _share_dialog(self, s, name):
        from .template_dialog import ShareDialog
        return ShareDialog(self, s, name, self.version)

    def _export_dialog(self, name):
        from .template_dialog import ExportDialog
        return ExportDialog(self, name)

    def import_template(self, path=None):
        """File → Import template…, a template dropped on the window or opened from the file manager: its design
        on the work open now (one undo step), and with Add to Presets, kept as a saved preset too."""
        if path is None:
            path = chosen.ask_open(self, tr("Import template"), self.last_dir, tr(template.FILTER))
            if not path:
                return False
        name = chosen.name(path)
        if not chosen.exists(path):
            self._msg(tr("Couldn't find {name}. It may have been moved or deleted.").format(name=name))
            return False
        try:
            with chosen.reading(path) as local:
                t = template.load(local)
        except template.TemplateError as why:
            self._msg(tr("Couldn't import {name}: it {why}.").format(name=name, why=why.text()))
            return False
        except OSError:
            self._msg(tr("Couldn't open {name}. Check that you're allowed to read it.").format(name=name))
            return False
        self.last_dir = os.path.dirname(os.path.abspath(path))
        ok, add = self._confirm_template(t)
        if not ok:
            return False
        self._use_template(t)
        if add:
            self._template_preset(t)
        else:
            self._msg(tr("Imported “{name}”. Undo takes it back.").format(name=t.name))
        return True

    def _describe_template(self, t):
        s = t.settings
        if s.get("booklet") and s.get("mode", "make") == "make" and not s.get("poster"):
            n = len(s.get("page_list") or []) or s.get("pages", 10)
            return (tr("A booklet of {n} pages.") if n != 1 else tr("A booklet of 1 page.")).format(n=n)
        if s.get("mode") == "convert":
            return tr("A photo style, for your own photos.")
        return tr("One design: {pattern}.").format(pattern=tr(NAMES.get(s.get("gen"), s.get("gen", ""))))

    def _confirm_template(self, t):
        """Ask before importing: (import it, also add it to Presets)."""
        box = QMessageBox(QMessageBox.Icon.Question, tr("Import template"),
                          tr("Import “{name}”?").format(name=t.name), QMessageBox.StandardButton.Cancel, self)
        box.setTextFormat(Qt.TextFormat.PlainText)   # the name and description come from the file: shown as text
        go = box.addButton(tr("Import"), QMessageBox.ButtonRole.AcceptRole)
        box.setDefaultButton(go)
        box.setInformativeText("\n\n".join(x for x in (t.description, self._describe_template(t) + " " + tr(
            "It replaces the design and the booklet's pages. Your photos, class names and paper stay as they are, "
            "and Undo takes it back.")) if x))
        info = box.findChild(QLabel, "qt_msgbox_informativelabel")
        if info is not None:
            info.setTextFormat(Qt.TextFormat.PlainText)
        add = QCheckBox(tr("Add to Presets"))
        box.setCheckBox(add)
        box.exec()
        return box.clickedButton() is go, add.isChecked()

    def show_starters(self):
        """File → Starter templates…: the templates that come with Inkline, as pictures; choosing one starts from it.
        Under them, the gallery of templates other teachers have shared (asked once whether to look)."""
        from .template_dialog import StartersDialog
        d = StartersDialog(self, self.state.settings, self.use_starter, host=self)
        self._starters = d
        d.exec()

    # --- the shared gallery (File → Starter templates… → Gallery (online); inkapp/gallery.py) -------------------------
    def gallery_available(self):
        from . import gallery
        return gallery.available(self.updates.kind)

    def gallery_choice(self):
        """Whether the person said yes to looking at shared templates: True, False, or None (not asked yet)."""
        from . import gallery
        if not self.remember:
            return getattr(self, "_gallery_choice", None)
        return gallery.choice(config.read("preferences.json"))

    def set_gallery_choice(self, on):
        self._gallery_choice = bool(on)
        if self.remember:
            err = config.write("preferences.json", {**config.read("preferences.json"), "gallery": bool(on)},
                               "Preferences")
            if err:
                self._msg(err)

    def use_shared(self, t):
        """A template from the gallery, after asking as File → Import template asks (its name and description are
        shown as plain text): on the work open now as one undo step, and with Add to Presets, kept as a preset too.
        Whether it was used."""
        ok, add = self._confirm_template(t)
        if not ok:
            return False
        self._use_template(t, tr("Shared template"))
        if add:
            self._template_preset(t)
        else:
            self._msg(tr("Started from “{name}”. Undo takes it back.").format(name=t.name))
        return True

    def use_starter(self, starter):
        """A starter template on the work open now, as importing one puts it (one undo step; the photos, class set
        and paper stay)."""
        t = starter.shown()
        self._use_template(t, tr("Starter template"))
        self._msg(tr("Started from “{name}”. Undo takes it back.").format(name=t.name))

    def _use_template(self, t, step=None):
        st = self.state
        self._step_name = step or tr("Import template")   # Edit → Undo Import template
        st.settings = template.apply(st.settings, t)
        st.page = st.book_sel = 0
        st.mirror()
        self.sidebar.only_pages.clear()
        self.sidebar.load()
        self.sidebar.fill_pages()
        self.act_test.setChecked(False)
        if st.settings.mode == "convert" and not st.photos:   # a photo style: the sample photo to see it on
            st.photos = [sample_photo()]
            self.sidebar.fill_photos()
        self.schedule()
        self.remember_soon()

    def _template_preset(self, t):
        """Add to Presets: the template kept as a saved preset, under its name (numbered if the name is taken)."""
        name, n = t.name or tr("Template"), 2
        while name in BUILTIN_PRESETS or name in self.saved_presets:
            name = f"{t.name} {n}"
            n += 1
        nxt = {**self.saved_presets, name: t.preset()}
        err = config.write("presets.json", nxt, "Presets")
        if err:
            self._msg(tr("Imported “{name}”.").format(name=t.name) + " " + err)
            return
        self.saved_presets = nxt
        self.sidebar.fill_presets(nxt, f"s:{name}")
        self._msg(tr("Imported “{name}” and added it to Presets as “{preset}”.").format(name=t.name, preset=name))

    # --- getting work back after Inkline closes unexpectedly -----------------------------------------------
    def _worth_keeping(self):
        """Unsaved work that isn't remembered anywhere else: settings are (last-settings.json), photos and a
        booklet's own pages aren't, and an open project's changes aren't in its file."""
        st = self.state
        return self._unsaved() and bool(st.photos or st.settings.page_list or self.project_path)

    def _keep_copy(self):
        if self.keeper is None:
            return
        if not self._worth_keeping():
            self._keep_timer.stop()
            self.keeper.forget()
            return
        st = self.state   # a snapshot, as the preview draws from: the worker never sees the work change under it
        snap = State(replace(st.settings), [replace(p) for p in st.photos], st.sel, st.page, st.book_sel)
        self.keeper.keep(snap, self.project_path, project.class_set_json(self.sidebar.class_set()))

    def offer_recovery(self):
        """At start: if a session closed without saving its work, offer to bring that work back."""
        if self.keeper is None:
            return False
        for path in recovery.leftovers():
            try:
                proj, data = project.read(path)
            except (project.ProjectError, OSError):
                recovery.discard(path)   # a damaged copy is no use to anyone
                continue
            box = QMessageBox(QMessageBox.Icon.Question, tr("Recover unsaved work?"),
                              tr("Inkline closed before your work was saved. Recover it?"),
                              QMessageBox.StandardButton.Discard, self)
            recover = box.addButton(tr("Recover"), QMessageBox.ButtonRole.AcceptRole)
            box.setInformativeText(recovery.describe(path, data))
            box.setDefaultButton(recover)
            box.exec()
            if box.clickedButton() is recover:
                src = (data.get("recovery") or {}).get("project")
                self._use_project(proj, src if isinstance(src, str) and src else None)
                self.history.resetClean()   # recovered, not saved: the title shows it and closing asks
                self._update_title()
                self._keep_copy()           # this session keeps it now
                self._msg(tr("Recovered your unsaved work. Save it as a project to keep it."))
            recovery.discard(path)
            return box.clickedButton() is recover
        return False

    # File → Open recent project: the projects opened or saved lately, newest first, kept in recent.json
    def _add_recent_project(self, path):
        self._set_recent_projects([path] + [p for p in self.recent_projects if p != path])

    def _set_recent_projects(self, paths):
        self.recent_projects = paths[:MAX_RECENT]
        self.recent_projects_menu.setEnabled(bool(self.recent_projects))
        self._write_recent("Recent projects")

    def _fill_recent_projects(self):
        m = self.recent_projects_menu
        m.clear()
        for i, path in enumerate(self.recent_projects):
            label = project.title(path).replace("&", "&&")
            a = m.addAction(f"&{i + 1} {label}" if i < 9 else f"1&0 {label}")
            a.setToolTip(path)
            a.triggered.connect(lambda _c=False, p=path: self.open_project(p))
        m.setToolTipsVisible(True)
        m.addSeparator()
        m.addAction("&Clear list", lambda: self._set_recent_projects([]))

    def _fill_recent(self):
        m = self.recent_menu
        m.clear()
        for i, path in enumerate(self.recent):
            label = chosen.name(path).replace("&", "&&")
            a = m.addAction(f"&{i + 1} {label}" if i < 9 else f"1&0 {label}")
            a.setToolTip(path)
            a.triggered.connect(lambda _c=False, p=path: self.open_recent(p))
        m.setToolTipsVisible(True)
        m.addSeparator()
        m.addAction("&Clear list", lambda: self._set_recent([]))

    def open_recent(self, path):
        if not chosen.exists(path):   # (an Android address may not be readable after Inkline restarts)
            self._msg(tr("Couldn't find {name}. It may have been moved or deleted.").format(name=chosen.name(path)))
            self._set_recent([p for p in self.recent if p != path])
            return
        self.last_dir = chosen.folder(path, self.last_dir)
        self._load_files([path], self.state.settings.photobook)

    def add_photos(self, new, append):
        st = self.state
        first = 0
        if append and st.photos:
            room = MAX_PHOTOS - len(st.photos)
            if room <= 0:
                self._msg(tr("A photo book holds up to {n} photos.").format(n=MAX_PHOTOS))
                return
            if len(new) > room:
                self._msg(tr("Added {n} photos; a photo book holds up to {top}.").format(n=room, top=MAX_PHOTOS))
            first = len(st.photos)
            st.photos.extend(new[:room])
        else:
            st.photos = new[:MAX_PHOTOS]
        self._select_photo(first)
        if st.settings.mode != "convert":
            self.state.update(mode="convert")
            self.sidebar.load()
        self.schedule()

    def _select_photo(self, i):
        st = self.state
        st.sel = max(0, min(i, len(st.photos) - 1))
        if st.settings.photobook:
            st.page = (1 if st.settings.pcover else 0) + st.sel
        self.sidebar.fill_photos()
        self.sidebar.load_crop()
        self.sidebar.sync()
        self.schedule()

    def _move_photo(self, i, d):
        st, j = self.state, i + d
        if 0 <= j < len(st.photos):
            st.photos[i], st.photos[j] = st.photos[j], st.photos[i]
            self._select_photo(j if st.sel == i else i if st.sel == j else st.sel)

    def _remove_photo(self, i):
        st = self.state
        if len(st.photos) >= 2:
            del st.photos[i]
            self._select_photo(st.sel - 1 if st.sel > i else st.sel)

    def _crop(self, kind):
        ph = self.state.photo
        if not ph:
            return
        if kind == "rotl":
            ph.rot = (ph.rot + 270) % 360
        elif kind == "rotr":
            ph.rot = (ph.rot + 90) % 360
        elif kind == "reset":
            ph.rot, ph.zoom, ph.panx, ph.pany = 0, 100, 0, 0
            self.sidebar.load_crop()
        else:
            sb = self.sidebar
            ph.zoom, ph.panx, ph.pany = sb.zoom.value(), sb.panx.value(), sb.pany.value()
            self._timed = True
        self.schedule()

    def _overhang(self):
        """How far the cropped photo overhangs its box on each side, in page pixels at the preview's dpi."""
        s, ph = self.state.settings, self.state.photo
        g = geometry(s, PREVIEW_DPI)
        spec = single_page(s, ph)
        box = design_box(g, spec, s, frame=False) if spec.header else g.box
        iw, ih = ph.image.width(), ph.image.height()
        rw, rh = (ih, iw) if ph.rot % 180 else (iw, ih)
        fit = max if s.fit == "cover" else min
        sc = fit(box.w / rw, box.h / rh) * ph.zoom / 100
        return max(0, rw * sc - box.w) / 2, max(0, rh * sc - box.h) / 2

    def _pan(self, dx, dy):
        ph = self.state.photo
        if not ph:
            return
        if self._pan_start is None:
            self._pan_start = (ph.panx, ph.pany)
        ex, ey = self._overhang()
        px, py = self._pan_start
        ph.panx = round(max(-100, min(100, px + dx / ex * 100))) if ex else px
        ph.pany = round(max(-100, min(100, py + dy / ey * 100))) if ey else py
        self.sidebar.load_crop()
        self.schedule()

    def _wheel_zoom(self, d):
        ph = self.state.photo
        if ph:
            ph.zoom = max(100, min(400, ph.zoom + 10 * d))
            self._timed = True
            self.sidebar.load_crop()
            self.schedule()

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls() or e.mimeData().hasImage():
            e.acceptProposedAction()
            self.preview.set_drop(True)

    def dragLeaveEvent(self, _e):
        self.preview.set_drop(False)

    def dropEvent(self, e):
        self.preview.set_drop(False)
        md = e.mimeData()
        files = [u.toLocalFile() for u in md.urls() if u.isLocalFile()]
        projects = [f for f in files if f.lower().endswith("." + project.EXT)]
        templates = [f for f in files if f.lower().endswith("." + template.EXT)]
        word_files = [f for f in files if f.lower().endswith("." + wordlists.EXT)]
        if word_files and not projects and not templates:   # word lists go into My word lists, each of them
            for f in word_files:
                self.import_word_list(f)
        elif projects:   # a project dropped on the window opens (only the first, as Open project opens one)
            self.open_project(projects[0])
        elif templates:   # a template is imported (asked first, as File → Import template asks)
            self.import_template(templates[0])
        elif files:
            self._load_files(files, self.state.settings.photobook)
        elif md.hasImage():   # an image dragged straight from a browser or another app
            img = QImage(md.imageData())
            if not img.isNull():
                self.add_photos([photo.Photo(img.convertToFormat(QImage.Format.Format_ARGB32), name="dropped image")],
                                self.state.settings.photobook)

    def paste(self):
        """Ctrl+V: booklet pages copied from Inkline go into the booklet; a picture becomes the photo."""
        md = QGuiApplication.clipboard().mimeData()
        if md is not None and md.hasFormat(PAGES_MIME):
            self.paste_pages(bytes(md.data(PAGES_MIME)))
            return
        img = QGuiApplication.clipboard().image()
        if not img.isNull():
            self.add_photos([photo.Photo(img.convertToFormat(QImage.Format.Format_ARGB32), name="pasted image")],
                            self.state.settings.photobook)

    def keyReleaseEvent(self, e):
        if e.matches(QKeySequence.StandardKey.Paste) and not isinstance(QApplication.focusWidget(), QLineEdit):
            self.paste()
        super().keyReleaseEvent(e)

    # --- the preview ---------------------------------------------------------------------------------
    def schedule(self):
        self._record()
        self.preview.set_busy(tr("rendering…"))
        self._render_timer.start()

    # --- undo and redo ---------------------------------------------------------------------------------
    def _record(self):
        """After every change: one undo step if the edits differ from the last step (schedule() calls this)."""
        if self._restoring or not hasattr(self, "history"):
            return
        timed, self._timed = getattr(self, "_timed", False), False
        name, self._step_name = getattr(self, "_step_name", None), None
        now = _Snapshot(self.state)
        if now.same(self._last):
            self._last = now   # no edit, but the next step starts from the page and photo chosen now
            return
        self.history.push(_Step(self, self._last, now, name or now.what(self._last), self._gesture(), timed))
        if self.keeper is not None and not self._keep_timer.isActive():
            self._keep_timer.start()   # a copy within the minute, then again a minute after the next change
        self._last = now

    def _gesture(self):
        """What the change in progress belongs to: a slider held down, a drag of the photo, typing in one field."""
        if self._pan_start is not None:
            return ("drag", self._drags)
        if self.preview.page.arranger.dragging():   # a box moved or resized: the whole drag is one step
            return ("arrange", self._drags)
        for key, (control, _write) in self.sidebar._binds.items():
            if isinstance(control, QAbstractSlider) and control.isSliderDown():
                return ("slider", key, self._drags)
        if self.sidebar.zoom.isSliderDown() or self.sidebar.panx.isSliderDown() or self.sidebar.pany.isSliderDown():
            return ("crop", self._drags)
        typed, self._typed = getattr(self, "_typed", None), None
        if typed is not None:     # typed into that field, and the cursor has stayed in it since
            return ("typing", id(typed), self._focus_moves)
        return None

    def _restore_snapshot(self, snap):
        st = self.state
        self._restoring = True
        try:
            st.settings = snap.settings
            st.photos = list(snap.photos)
            for p, (rot, zoom, panx, pany) in zip(st.photos, snap.crops):
                p.rot, p.zoom, p.panx, p.pany = rot, zoom, panx, pany
            st.sel = max(0, min(snap.sel, len(st.photos) - 1))
            st.book_sel = snap.book_sel
            st.design_sel = snap.design_sel
            st.layout_sel = min(st.layout_sel, len(st.layout) - 1)
            st.mirror()
            if st.listing:
                self._show_book_page()   # the preview shows the page the list highlights
            self._last = _Snapshot(st)
            self.sidebar.load()
            self.sidebar.fill_photos()
            self.sidebar.fill_pages()
            self.sidebar.load_crop()
            self.act_test.setChecked(st.settings.testpage)
            self.schedule()
        finally:
            self._restoring = False
        self.remember_soon()
        if self.keeper is not None and not self._keep_timer.isActive():
            self._keep_timer.start()   # undone or redone away from what's saved: a copy, as for any change

    def _render(self):
        st = self.state
        snap = State(replace(st.settings), [replace(p) for p in st.photos], st.sel, st.page,
                     copy=st.copy, class_set=self.sidebar.class_set_view())
        self.renderer.submit(lambda: render_view(snap))

    def _render_failed(self, n, _why):
        self.shown = max(self.shown, n)
        self._msg(tr("The preview couldn't be drawn. Try another setting, or start fresh from Presets."))

    @property
    def preview_settled(self):
        """Every preview asked for has been drawn and shown: nothing scheduled, drawing or on its way."""
        return not self._render_timer.isActive() and self.renderer.idle and self.shown == self.renderer.latest

    def _render_busy(self, on):
        if not on and self.renderer.idle:
            self.preview.set_busy("")

    def _converting(self):
        self.preview.set_busy(tr("converting photo…"))

    def _rendered(self, n, r):
        self.shown = max(self.shown, n)
        if n != self.renderer.latest:
            return
        self.state.page = r.view.index
        self.state.copy = r.view.copy
        what = (self.state.settings.mode, self.state.settings.gen, self.project_path)
        if what != getattr(self, "_zoomed_on", what):   # another mode, pattern or project: the whole page again
            self.preview.page.reset_view()
        self._zoomed_on = what
        self.preview.page.set_image(r.image, r.poster)
        self.preview.page.set_pannable(self.state.settings.mode == "convert" and bool(self.state.photos)
                                       and r.view.kind not in ("fold", "testpage"))
        self.preview.set_info(r.info)
        self._sync_arranger(r.view)
        self.preview.page.setAccessibleDescription(self._page_description(r.view))
        if theme.TOUCH["on"]:   # a page of another shape: the room beside it changes
            self._fit_tablet()
            self._fit_toolbar()
        self.preview.set_busy("")
        self.sidebar.set_render_note(r.note)
        self.sidebar.sync(r.view)
        self._view = r.view
        self._sync_arranger(r.view)
        self._show_printer_edges()

    def _page_description(self, v):
        """What a screen reader says the preview shows, and on a page arranged by hand, the box chosen."""
        text = self._what_is_shown(v)
        ar = self.preview.page.arranger
        if ar.items and 0 <= ar.sel < len(ar.items):
            from .arrange import item_name
            text += " · " + tr("Chosen: {name}, box {i} of {n}").format(name=item_name(ar.items[ar.sel]), i=ar.sel + 1,
                                                                         n=len(ar.items))
        elif ar.items:
            text += " · " + tr("Arranged by hand: Tab goes from box to box")
        return text

    def _what_is_shown(self, v):
        """What a screen reader says the preview shows: "Page 2 of 10: Maze", or the design's (or photo's) name."""
        s, ph = self.state.settings, self.state.photo
        if v.kind == "testpage":
            return tr("Printer test page")
        if v.kind in ("booklet", "photobook") and v.pages:
            p = v.pages[v.index]
            what = (os.path.basename(getattr(p.photo, "name", "")) if p.kind == "photo"
                    else tr(NAMES.get(p.gen, p.gen)) if p.kind == "design" else "")   # a cover's label says so
            return tr("{page}: {what}").format(page=v.label, what=what) if what else v.label
        if v.kind == "fold":
            return v.label
        what = os.path.basename(ph.name) if s.mode == "convert" and ph else tr(NAMES.get(s.gen, s.gen))
        return tr("{page}: {what}").format(page=tr("Poster"), what=what) if v.kind == "poster" else what

    def _show_printer_edges(self):
        """Hatch what the printer can't reach, and say so when the design runs into it."""
        v, s = self._view, self.state.settings
        found = jobs.printer_margins(self.printer_name, s, jobs.printed_orient(s, v.kind)) if v else None
        if not found:
            self.preview.page.set_dead(None)
            self.sidebar.set_margin_warning("")
            return
        name, (left, top, right, bottom), (w, h) = found
        # a whole poster shows no sheet margins to hatch; the warning still applies to every sheet
        self.preview.page.set_dead(None if v.kind == "poster" else (left / w, top / h, right / w, bottom / h))
        worst = max(left, top, right, bottom)
        if v.kind == "testpage" or worst <= s.margin + 1e-6:   # the test page is there to measure the printer
            self.sidebar.set_margin_warning("")
            return
        reach = f"{math.ceil(round(worst * 100, 6)) / 100:g}"   # up to the next hundredth: 0.07 stays 0.07
        enough = next((label for m, label in MARGINS if m >= worst - 1e-6), None)
        fix = tr("Choose a {margin} margin or more.").format(margin=tr(enough)) if enough else \
            tr("No margin choice is wide enough for it.")
        self.sidebar.set_margin_warning(tr("{printer} can't print the outer {reach} in of the page, so the design will be "
                                           "cut off.").format(printer=name, reach=reach) + " " + fix)

    # --- presets and remembered settings -------------------------------------------------------------
    def _apply_preset(self, group, name):
        p = BUILTIN_PRESETS.get(name) if group == "b" else self.saved_presets.get(name)
        if p is None:
            return
        self._step_name = tr("“{name}”").format(name=tr(name) if group == "b" else name)   # Edit → Undo “Maze booklet with answers”
        if p.get("pack"):   # a worksheet pack: its pages are made for the age and theme chosen now
            self._make_pack(self._step_name, weeks=1)   # the preset is "a week", whatever Weeks says
            return
        self.state.apply_preset(p)
        self.state.mirror()
        self.sidebar.only_pages.clear()
        self.sidebar.load()
        self.sidebar.fill_pages()
        if self.state.settings.mode == "convert" and not self.state.photos:
            self.state.photos = [sample_photo()]
            self.sidebar.fill_photos()
        self._msg(tr("Applied “{name}”.").format(name=tr(name)))
        self.schedule()
        self.remember_soon()

    def _make_pack(self, step, weeks=None, seeds=None):
        """Booklet → Make a week of worksheets (or its preset): five pages for the age and theme chosen, one undo step.
        With Weeks above 1 (unless weeks says otherwise), a term: that many weeks of them, getting harder (term.py).
        step: the undo step's name, or None for the button's ("Make 4 weeks of worksheets"). seeds: the pages' seeds
        (the preview's, so it makes what was shown), or None for new ones."""
        s = self.state.settings
        weeks = s.pack_weeks if weeks is None else weeks
        n = term.weeks_for(s) if weeks > 1 else 1   # as the button and hint count them
        self._step_name = step or (tr("Make a week of worksheets") if n == 1 else
                                   tr("Make {n} weeks of worksheets").format(n=n))
        seeds = list(seeds) if seeds else [new_seed() for _ in range(term.pages_needed(s, weeks))]
        self.state.update(**term.plan(s, seeds, weeks))
        self.state.page = self.state.book_sel = 0
        self.state.mirror()
        self.sidebar.only_pages.clear()
        self.sidebar.load()
        self.sidebar.fill_pages()
        s = self.state.settings
        age = tr(ages.AGES_IN_TEXT[s.age if s.age in ages.EXTRAS else pack.DEFAULT_AGE])
        theme = tr(pack.THEME_NAMES[s.pack_theme])   # as written: German nouns keep their capitals
        if n > 1:
            self._msg(tr("Made {n} weeks of worksheets for {age}: {theme}. Change any page in the page list.").format(
                n=n, age=age, theme=theme))
        else:
            self._msg(tr("Made a week of worksheets for {age}: {theme}. Change any page in the page list.").format(
                age=age, theme=theme))
        self.schedule()
        self.remember_soon()

    def preview_pack(self):
        """Booklet → Worksheet pack → Preview…: the sheets Make would put in the booklet; its Make makes those."""
        d = self._pack_dialog()
        d.exec()
        d.deleteLater()
        return d.result() == QDialog.DialogCode.Accepted

    def _pack_dialog(self):
        from .pack_dialog import PackPreview
        return PackPreview(self, self.state.settings.pack_weeks)

    def _save_preset(self, name):
        if not name:
            self._msg(tr("Type a name for the preset first."))
            phone = self.sidebar.presets_btn.isHidden()   # in the Menu button, in one column
            self.sidebar.presets_btn.open(under=self.menu_btn if phone else None)   # the panel the name is typed in
            self.sidebar.preset_name.setFocus()
            return
        if name in BUILTIN_PRESETS:
            self._msg(tr("That name belongs to a built-in preset. Choose another."))
            return
        existed = name in self.saved_presets
        nxt = {**self.saved_presets, name: self.state.preset_values()}
        err = config.write("presets.json", nxt, "Presets")
        if err:
            self._msg(err)
            return
        self.saved_presets = nxt
        self.sidebar.preset_name.clear()
        self.sidebar.fill_presets(nxt, f"s:{name}")
        self._msg((tr("Updated preset “{name}”.") if existed else tr("Saved preset “{name}”.")).format(name=name))

    def _save_class_list(self, chosen):
        """Paper → Names → Save…: keep the names typed as a list, under a name (the chosen list's, to update it)."""
        names = self.sidebar.copies_names.text().strip()
        if not jobs.parse_names(names):
            self._msg(tr("Type or paste the names first, then save them as a list."))
            self.sidebar.reveal(self.sidebar.copies_names)
            self.sidebar.copies_names.setFocus()
            return
        name, ok = QInputDialog.getText(self, tr("Save class list"), tr("Name for this list:"), text=chosen)
        name = " ".join(name.split())[:40].strip()
        if not ok or not name:
            return
        existed = name in self.class_lists
        nxt = {**self.class_lists, name: names}
        err = config.write("class-lists.json", classset.class_lists_json(nxt), "Class lists")
        if err:
            self._msg(err)
            return
        self.class_lists = nxt
        self.sidebar.fill_class_lists(nxt, name)
        self._msg((tr("Updated the list “{name}”.") if existed else tr("Saved the list “{name}”.")).format(name=name))

    def import_names(self, path=None):
        """Paper → Names → Import names…: a class list file from the school's system (roster.py), its names checked in
        a dialog, then put in the Names field. True when they were."""
        from . import roster
        if path is None:
            path = chosen.ask_open(self, tr("Import names"), self.last_dir, tr(roster.FILTER))
            if not path:
                return False
        name = chosen.name(path)
        if not chosen.exists(path):
            self._msg(tr("Couldn't find {name}. It may have been moved or deleted.").format(name=name))
            return False
        try:
            with chosen.reading(path) as local:
                rows = roster.read(local)
        except roster.RosterError as why:
            self._msg(tr("Couldn't import {name}: it {why}.").format(name=name, why=why.text()))
            return False
        except OSError:
            self._msg(tr("Couldn't open {name}. Check that you're allowed to read it.").format(name=name))
            return False
        self.last_dir = chosen.folder(path, self.last_dir)
        d = self._import_names_dialog(rows, name, len(jobs.parse_names(self.sidebar.copies_names.text(), None)))
        try:
            if d.exec() != QDialog.DialogCode.Accepted or not d.names:
                return False
            n = len(d.names)
            self.sidebar.copies_names.setText(d.text())
        finally:
            d.deleteLater()
        self.sidebar.reveal(self.sidebar.copies_names)
        self._msg((tr("Put 1 name from {file} in Names.") if n == 1 else
                   tr("Put {n} names from {file} in Names.")).format(n=n, file=name) + " " +
                  tr("Save names as a list… keeps them for next time."))
        return True

    def _import_names_dialog(self, rows, name, typed):
        from .class_dialog import ImportNamesDialog
        return ImportNamesDialog(self, rows, name, typed)

    def edit_class_levels(self):
        """Paper → Names → Names and levels…: the names typed as a table, each with its own level; what's chosen goes
        back into the Names field (as "Ava (4-6), Ben")."""
        from .class_dialog import ClassLevelsDialog
        d = ClassLevelsDialog(self, self.sidebar.copies_names.text())
        self._class_levels = d   # (tests reach it while it's open)
        try:
            if d.exec() == QDialog.DialogCode.Accepted:
                self.sidebar.copies_names.setText(d.text())
        finally:
            self._class_levels = None
            d.deleteLater()

    # --- My word lists (word-lists.json, and .inklinewords files to share) ------------------------------------
    def set_word_lists(self, lists, what=None):
        """Keep My word lists as they are now: in word-lists.json, and in every Word lists menu. True when kept;
        with what, the status line says so."""
        err = config.write(wordlists.FILE, wordlists.store_json(lists), "Word lists")
        if err:
            self._msg(err)
            return False
        self.word_lists = dict(lists)
        self.sidebar.word_lists = self.word_lists
        if what:
            self._msg(what)
        return True

    def insert_word_list(self, key, name):
        """A words field's Word lists menu → a saved list: its words in the field (each with its clue where the field
        takes clues), in place of what was typed (Undo takes it back)."""
        words = self.word_lists.get(name)
        if not words:
            return False
        field = self.sidebar.word_field(key)
        text, left_out = wordlists.text_for(words, key, field.maxLength())
        field.setText(text)
        self._msg((tr("Put in the list “{name}”.") if not left_out else
                   tr("Put in the list “{name}”. {n} words didn't fit in the field.")).format(name=name, n=left_out))
        return True

    def save_word_list(self, key):
        """A words field's Word lists menu → Save these words as a list…: the words typed, kept under a name."""
        field = self.sidebar.word_field(key)
        words = wordlists.words_from_text(field.text(), key)
        if not words:
            self._msg(tr("Type the words first, then save them as a list."))
            field.setFocus()
            return False
        name, ok = QInputDialog.getText(self, tr("Save word list"), tr("Name for this list:"))
        name = wordlists.clean_name(name)
        if not ok or not name:
            return False
        existed = name in self.word_lists
        if not existed and len(self.word_lists) >= wordlists.MAX_LISTS:
            self._msg(tr("You have {n} word lists, the most Inkline keeps. Delete one under Edit → My word lists first.")
                      .format(n=wordlists.MAX_LISTS))
            return False
        return self.set_word_lists({**self.word_lists, name: words},
                                   (tr("Updated the list “{name}”.") if existed else
                                    tr("Saved the list “{name}”.")).format(name=name))

    def show_word_lists(self, select=""):
        """Edit → My word lists… (and each Word lists menu): every saved list, to rename, change, delete, import or
        export."""
        from .wordlists_dialog import WordListsDialog
        d = WordListsDialog(self, select)
        self._word_lists_dialog = d
        try:
            d.exec()
        finally:
            d.flush()
            self._word_lists_dialog = None
            d.deleteLater()

    def import_word_list(self, path=None, parent=None):
        """A word list file (.inklinewords), from My word lists → Import…, dropped on the window or opened from the
        file manager: kept in My word lists (as "Name (2)" when a list already has its name). The new list's name,
        or None."""
        if path is None:
            path = chosen.ask_open(parent or self, tr("Import word list"), self.last_dir, tr(wordlists.FILTER))
            if not path:
                return None
        name = chosen.name(path)
        if not chosen.exists(path):
            self._msg(tr("Couldn't find {name}. It may have been moved or deleted.").format(name=name))
            return None
        try:
            with chosen.reading(path) as local:
                wl = wordlists.load(local)
        except wordlists.WordListError as why:
            self._msg(tr("Couldn't import {name}: it {why}.").format(name=name, why=why.text()))
            return None
        except OSError:
            self._msg(tr("Couldn't open {name}. Check that you're allowed to read it.").format(name=name))
            return None
        self.last_dir = chosen.folder(path, self.last_dir)
        if len(self.word_lists) >= wordlists.MAX_LISTS:
            self._msg(tr("You have {n} word lists, the most Inkline keeps. Delete one under Edit → My word lists first.")
                      .format(n=wordlists.MAX_LISTS))
            return None
        list_name = wordlists.free_name(wl.name or tr("Word list"), self.word_lists)
        ok = self.set_word_lists({**self.word_lists, list_name: wl.words},
                                 tr("Imported the word list “{name}” into My word lists.").format(name=list_name))
        return list_name if ok else None

    def export_word_list(self, name, parent=None):
        """My word lists → Export…: a saved list as a small file to give another teacher."""
        words = self.word_lists.get(name)
        if not words:
            return False
        filename = "".join("-" if c in '/\\:*?"<>|' else c for c in name).strip(". ") or tr("Word list")
        path = chosen.ask_save(parent or self, tr("Export word list"),
                               os.path.join(self.last_dir, f"{filename}.{wordlists.EXT}"), tr(wordlists.FILTER))
        if not path:
            return False
        path = chosen.with_extension(path, wordlists.EXT)
        self.last_dir = chosen.folder(path, self.last_dir)
        try:
            with chosen.writing(path) as local:
                wordlists.save(local, wordlists.WordList(name, words), self.version)
        except (OSError, ValueError):
            self._msg(tr("Couldn't save {name}. Check that the folder exists and you can write to it.").format(
                name=chosen.name(path)))
            return False
        self._msg(tr("Exported the word list {name}.").format(name=chosen.name(path)))
        return True

    def _delete_class_list(self, name):
        if name not in self.class_lists:
            return
        nxt = {k: v for k, v in self.class_lists.items() if k != name}
        err = config.write("class-lists.json", classset.class_lists_json(nxt), "Class lists")
        if err:
            self._msg(err)
            return
        self.class_lists = nxt
        self.sidebar.fill_class_lists(nxt)
        self._msg(tr("Deleted the list “{name}”. The names typed stay until you clear them.").format(name=name))

    def _delete_preset(self, name):
        nxt = {k: v for k, v in self.saved_presets.items() if k != name}
        err = config.write("presets.json", nxt, "Presets")
        if err:
            self._msg(err)
            return
        self.saved_presets = nxt
        self.sidebar.fill_presets(nxt)
        self._msg(tr("Deleted preset “{name}”.").format(name=name))

    def _restore(self):
        if not self.remember:
            return False
        last = config.read("last-settings.json")
        if not last:
            return False
        s = Settings.from_dict({**Settings().to_dict(), **Settings.from_dict(last).to_dict()})
        if "seed" not in last and "seed" not in {k.lower() for k in last}:
            s = replace(s, seed=new_seed())
        self.state.settings = replace(s, testpage=False)
        return True

    def remember_soon(self):
        if self.remember:
            self._remember_timer.start()

    def _save_settings(self):
        config.write("last-settings.json", self.state.settings.to_dict(), "Settings")

    # --- saving and printing ----------------------------------------------------------------------------
    def _ask_path(self, title, name, ext, filt):
        path = chosen.ask_save(self, title, os.path.join(self.last_dir, f"{name}.{ext}"), tr(filt))
        if not path:
            return None
        path = chosen.with_extension(path, ext)   # (not an Android address: another ending is another address)
        self.last_dir = chosen.folder(path, self.last_dir)
        return path

    def save(self, kind):
        if self._busy_saving:
            return
        s, st = self.state.settings, self.state
        btn = {"png": self.sidebar.png_btn, "pdf": self.sidebar.pdf_btn, "svg": self.sidebar.svg_btn}[kind]
        if not btn.isEnabled():   # the menu and shortcuts do what the button would: nothing, and say why
            if kind == "svg" and s.mode != "make" and s.style not in photo.VECTOR_STYLES:
                self._msg(tr("Photos are made of pixels, so they save as PNG or PDF. Choose Engraving, Stippling, Colour by number or Nonogram for SVG."))
            elif kind == "png" and s.poster:
                self._msg(tr("Posters save as PDF (one page per sheet) or print directly."))
            return
        snap = State(replace(s), [replace(p) for p in st.photos], st.sel, st.page,
                     copy=st.copy, class_set=self.sidebar.class_set_view())   # PNG and SVG: the copy shown
        if kind == "pdf":
            j = self._job(snap)
            if j is None:
                return
            what = (tr("Save PDF of {what}").format(what=j.amount()) if j.label in ("copies", "booklets") or j.backs
                    else tr("Save {what} PDF").format(what=tr(j.label))) if j.count > 1 else tr("Save PDF")
            path = self._ask_path(what, j.name, "pdf", "PDF document (*.pdf)")
            if not path:
                self._msg(tr("Save cancelled."))
                return
            scratch = chosen.scratch_for(path)   # Android: written here, then copied to the address chosen
            self._job_deliver = (scratch, path)
            dev = QPdfWriter(scratch)
            dev.setPageLayout(jobs.page_layout(s, j.orient))
            dev.setResolution(j.geometry.dpi)
            dev.setTitle(j.name)
            dev.setCreator("Inkline")
            done = (tr("Saved {what} as {name}") if j.count > 1 else tr("Saved {name}")).format(
                what=j.amount(), name=chosen.name(path))
            self._start(j, dev, done, tr("Couldn't write {path}. Check the folder permissions.").format(
                path=chosen.name(path)), stopped=tr("Save cancelled: the PDF wasn't kept."), path=scratch)
            return
        ext, filt = ("png", "PNG image (*.png)") if kind == "png" else ("svg", "SVG vector image (*.svg)")

        def work():
            if kind == "png":
                img, nm = jobs.png(snap)
                return ("png", img, nm)
            text, nm = jobs.svg(snap)
            return ("svg", text, nm)
        self._pending_save = (kind, ext, filt)
        self._busy(True, tr("Rendering page {i} of {n}…").format(i=1, n=1))
        self.worker.submit(work)

    def _job_args(self):
        """jobs.job's arguments from the Paper section: its choice of pages, the copies, names and switches."""
        sb = self.sidebar
        names = sb.copies_names_list() if sb.shown(sb.copies_row) else []
        # a switch that isn't shown doesn't count (one copy has no answer pages)
        return {"only": sb.only_pages.text() if sb.shown(sb.only_row) else "",
                "copies": sb.copies_count() if sb.shown(sb.copies_row) else 1,
                "vary": sb.copies_vary.isChecked(), "names": names,
                "answers": sb.shown(sb.copies_answers) and sb.copies_answers.isChecked(),
                "answer_book": sb.shown(sb.copies_answer_book) and sb.copies_answer_book.isChecked(),
                "levels": sb.copies_levels_list() if names else []}

    def _job(self, snap):
        """What Print and Save PDF produce, with the Paper section's choice of pages; None (and why, in the status
        line) when that choice doesn't make sense."""
        try:
            a = self._job_args()
            return jobs.job(snap, a["only"], a["copies"], a["vary"], a["answers"], a["names"], a["answer_book"],
                            a["levels"])
        except ValueError as why:
            self._msg(tr("{why} Fix the pages under Print → Paper → Print or save only, or clear it to use every page.").format(
                why=why))
            self.sidebar.reveal(self.sidebar.only_pages)   # Print is in the toolbar: the field may be out of view
            self.sidebar.only_pages.setFocus()
            return None

    def print_(self):
        if self._busy_saving:
            return
        st = self.state
        # cream paper is for screens and PDFs: a printer gets white (no ink spent colouring the page)
        snap = State(replace(st.settings, cream=False), [replace(p) for p in st.photos], st.sel, st.page)
        j = self._job(snap)
        if j is None:
            return
        if android_print.available():   # no Qt print dialog on Android: a PDF, for Android's own
            return self._print_android(j, snap)
        if ios_print.available():       # nor on iPhone and iPad: a PDF, for iOS's own
            return self._print_ios(j, snap)
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setPageLayout(jobs.page_layout(snap.settings, j.orient))
        printer.setFullPage(True)
        printer.setDocName(j.name)
        printer.setColorMode(QPrinter.ColorMode.GrayScale)
        if self.print_with and self.print_with in settings.printers():   # Edit → Settings' choice
            printer.setPrinterName(self.print_with)
        if j.duplex:   # fold-and-staple books: double-sided, flipping on the short edge
            printer.setDuplex(QPrinter.DuplexMode.DuplexShortSide)
        elif j.backs:  # memory cards and their backs: double-sided, flipping on the long edge
            printer.setDuplex(QPrinter.DuplexMode.DuplexLongSide)
        self._msg(tr("Opening the print dialog…"))
        dialog = QPrintDialog(printer, self)
        # which pages print is chosen under Print → Paper → Print or save only: the dialog's own range would be ignored
        dialog.setOption(QAbstractPrintDialog.PrintDialogOption.PrintPageRange, False)
        if dialog.exec() != QPrintDialog.DialogCode.Accepted:
            self._msg(tr("Print cancelled."))
            return
        self._remember_printer(printer.printerName())
        sent = j.amount()
        times = printer.copyCount()   # the dialog's own Copies prints the whole job that many times
        if times > 1:
            done = (tr("Sent {what} to the printer, {times} times over (Copies in the print dialog).") if j.count > 1
                    else tr("Sent to the printer, {times} copies (Copies in the print dialog).")).format(what=sent, times=times)
        else:
            done = tr("Sent {what} to the printer.").format(what=sent) if j.count > 1 else tr("Sent to the printer.")
        self._start(j, printer, done, tr("The printer didn't accept the job. Check that it's connected."),
                    stopped=tr("Printing cancelled: nothing was sent to the printer."))

    def _print_android(self, j, snap):
        """Write the job as a PDF (as Save PDF does), then open Android's print dialog for it."""
        path = android_print.job_path(j.name)
        dev = QPdfWriter(path)
        dev.setPageLayout(jobs.page_layout(snap.settings, j.orient))
        dev.setResolution(j.geometry.dpi)
        dev.setTitle(j.name)
        dev.setCreator("Inkline")

        def opened():
            try:
                android_print.print_pdf(path, j.name, duplex=j.duplex)
            except OSError as e:
                self._msg(tr("Android's print dialog didn't open ({why}). Save a PDF and print it from another app.").format(
                    why=e))
                return
            self._msg(tr("Choose a printer in Android's print dialog."))
        self._start(j, dev, tr("Opening Android's print dialog…"),
                    tr("Couldn't write {path}. Check the folder permissions.").format(path=path),
                    stopped=tr("Printing cancelled: nothing was sent to the printer."), path=path, then=opened)

    def _print_ios(self, j, snap):
        """Write the job as a PDF (as Save PDF does), then open iOS's print dialog for it."""
        path = ios_print.job_path(j.name)
        dev = QPdfWriter(path)
        dev.setPageLayout(jobs.page_layout(snap.settings, j.orient))
        dev.setResolution(j.geometry.dpi)
        dev.setTitle(j.name)
        dev.setCreator("Inkline")

        def opened():
            try:
                ios_print.print_pdf(path, j.name, duplex=j.duplex, backs=bool(j.backs))
            except OSError as e:
                self._msg(tr("The print dialog didn't open ({why}). Save a PDF and print it from another app.").format(
                    why=e))
                return
            self._msg(tr("Choose a printer in the print dialog."))
        self._start(j, dev, tr("Opening the print dialog…"),
                    tr("Couldn't write {path}. Check the folder permissions.").format(path=path),
                    stopped=tr("Printing cancelled: nothing was sent to the printer."), path=path, then=opened)

    # --- File → Add to print queue / Print queue… (printqueue.py) -------------------------------------
    def add_to_queue(self):
        """The work open now, and what Print would make of it, added to the print queue as it is now."""
        if len(self.print_queue) >= printqueue.MAX_ENTRIES:
            self._msg(tr("The print queue is full ({n} sheets). Print it, or take some sheets out of it first.").format(n=printqueue.MAX_ENTRIES))
            return False
        st = self.state
        snap = State(st.settings, [replace(p) for p in st.photos], st.sel, st.page)
        if self.state.settings.testpage:
            self._msg(tr("The printer test page can't go in the print queue. Print it on its own."))
            return False
        j = self._job(snap)   # (says what's wrong with the pages chosen)
        if j is None:
            return False
        name = printqueue.sheet_name(snap, project.title(self.project_path) if self.project_path else "")
        e = printqueue.entry(snap, self._job_args(), name, self.version)
        q = [*self.print_queue, e]
        n = len(q)
        return self.set_print_queue(q, (tr("Added {name} to the print queue. 1 sheet is waiting: File → Print queue… "
                                           "prints it.") if n == 1 else
                                        tr("Added {name} to the print queue. {n} sheets are waiting: File → Print "
                                           "queue… prints them.")).format(name=name, n=n))

    def set_print_queue(self, entries, what=None):
        """Keep the print queue as it is now (print-queue.json). True when kept; with what, the status line says so."""
        if self.remember:
            err = printqueue.save(entries)
            if err:
                self._msg(err)
                return False
        self.print_queue = list(entries)
        if what:
            self._msg(what)
        return True

    def show_print_queue(self):
        """File → Print queue…: the queue, to put in order and take out of, then print or save."""
        d = self._queue_dialog()
        try:
            if d.exec() != QDialog.DialogCode.Accepted or not d.action:
                return None
            return self.run_print_queue(d.action, d.empty_after.isChecked())
        finally:
            d.deleteLater()

    def _queue_dialog(self):
        from .queue_dialog import QueueDialog
        return QueueDialog(self)

    def run_print_queue(self, action, empty_after=True):
        """Print the whole queue ("print": each sheet its own print job, through one print dialog) or save it as one
        PDF ("pdf"). With empty_after, the queue is emptied once that's done."""
        if self._busy_saving or not self.print_queue:
            return False
        try:   # a printer gets white paper, as Print gives it
            q = printqueue.Queue(self.print_queue, cream=action != "print")
        except (ValueError, project.ProjectError):
            self._msg(tr("A sheet in the print queue can't be made now: take it out of the queue first."))
            return False
        entries = list(self.print_queue)
        then = (lambda: self.set_print_queue([e for e in self.print_queue if e not in entries])) if empty_after else None
        first_s = q.parts[0][1]
        if action == "pdf" or android_print.available() or ios_print.available():
            if action == "pdf":
                path = self._ask_path(tr("Save PDF of {what}").format(what=q.amount()), q.name, "pdf",
                                      "PDF document (*.pdf)")
                if not path:
                    self._msg(tr("Save cancelled."))
                    return False
                scratch = chosen.scratch_for(path)
                self._job_deliver = (scratch, path)
                done = tr("Saved {what} as {name}").format(what=q.amount(), name=chosen.name(path))
                stopped = tr("Save cancelled: the PDF wasn't kept.")
            else:   # Android, iPhone and iPad: a PDF, for the system's own print dialog
                printer = android_print if android_print.available() else ios_print
                scratch = printer.job_path(q.name)

                def opened(after=then, printer=printer, path=scratch):
                    try:
                        printer.print_pdf(path, q.name)
                    except OSError as e:
                        self._msg(tr("The print dialog didn't open ({why}). Save a PDF and print it from another "
                                     "app.").format(why=e))
                        return
                    self._msg(tr("Choose a printer in the print dialog."))
                    if after:
                        after()
                then = opened
                done, stopped = tr("Opening the print dialog…"), tr("Printing cancelled: nothing was sent to the printer.")
            dev = QPdfWriter(scratch)
            dev.setResolution(q.geometry.dpi)
            dev.setTitle(tr("Print queue"))
            dev.setCreator("Inkline")
            self._start(q, dev, done, tr("Couldn't write {path}. Check the folder permissions.").format(
                path=chosen.name(scratch)), stopped=stopped, path=scratch, then=then)
            return True
        first = q.parts[0][0]
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setPageLayout(jobs.page_layout(first_s, first.orient))
        printer.setFullPage(True)
        printer.setDocName(tr("Print queue"))
        printer.setColorMode(QPrinter.ColorMode.GrayScale)
        if self.print_with and self.print_with in settings.printers():
            printer.setPrinterName(self.print_with)
        self._msg(tr("Opening the print dialog…"))
        dialog = QPrintDialog(printer, self)
        dialog.setOption(QAbstractPrintDialog.PrintDialogOption.PrintPageRange, False)
        if dialog.exec() != QPrintDialog.DialogCode.Accepted:
            self._msg(tr("Print cancelled."))
            return False
        self._remember_printer(printer.printerName())
        times = printer.copyCount()   # the dialog's own Copies prints each sheet that many times
        done = (tr("Sent {what} to the printer, {times} times over (Copies in the print dialog).") if times > 1 else
                tr("Sent {what} to the printer.")).format(what=q.amount(), times=times)
        self._start(q, printer, done,
                    tr("The printer didn't accept the job. Check that it's connected."),
                    stopped=tr("Printing cancelled: nothing was sent to the printer."), then=then)
        return True

    # --- Edit → Settings ------------------------------------------------------------------------------
    def show_settings(self):
        settings.SettingsDialog(self).exec()

    def set_printer(self, name):
        """The printer Print starts with ("" for the system's default); its margins show on the preview until
        another is printed to."""
        jobs.forget_printer_margins()
        self.print_with = name or ""
        self.printer_name = self.print_with
        if self.remember:
            err = config.write("printer.json", {"name": self.printer_name, "default": self.print_with}, "Printer")
            if err:
                self._msg(err)
        self._show_printer_edges()

    def set_save_format(self, fmt):
        if self.remember:
            err = config.write("preferences.json", {**config.read("preferences.json"), "save_format": fmt}, "Preferences")
            if err:
                self._msg(err)
                return
        self.apply_save_format(fmt)
        self._msg(tr("Ctrl+E now saves {format}.").format(format=tr(settings.FORMATS[fmt])))

    def apply_save_format(self, fmt=None):
        """Ctrl+E saves fmt (PDF unless Settings says otherwise); Ctrl+Shift+E saves PNG, or PDF when PNG has Ctrl+E."""
        self._save_format = fmt or (settings.save_format() if self.remember else "pdf")
        self._sync_actions()

    def use_paper(self, values):
        """Put Settings' paper defaults on the design open now, as if chosen in the Paper section (Undo takes it
        back)."""
        changed = [k for k, v in values.items() if getattr(self.state.settings, k) != v]
        if changed:   # one step, however many of them change
            self.state.update(**{k: values[k] for k in changed})
            self.sidebar.load()
            self._step_name = tr("Use my paper settings")
            self._changed(changed[0])
        self._msg(tr("The design now uses your paper settings.") if changed else
                  tr("The design already uses your paper settings."))

    def _remember_printer(self, name):
        jobs.forget_printer_margins()   # the printers, or the system's default, may have changed
        if self.remember and name and name != self.printer_name:
            self.printer_name = name
            err = config.write("printer.json", {"name": name, "default": self.print_with}, "Printer")
            if err:
                self._msg(err)
        self._show_printer_edges()

    def _start(self, j, device, done, failed, stopped="", path=None, then=None):
        """Draw a print or PDF job on the worker. stopped: the status line if it's cancelled; path: the PDF being
        written, deleted then; then(): what to do once it's written (Android: open its print dialog)."""
        self._device = device   # kept alive while the worker draws on it
        self._job_then = then
        self._cancel.clear()
        self._job_path, self._job_stopped = path, stopped or tr("Cancelled.")
        sb = self.sidebar
        bar = sb.progress
        bar.setRange(0, j.count)
        bar.setValue(0)
        sb.cancel_btn.setEnabled(True)
        sb.progress_row.setVisible(j.count > 1)
        rendering = tr("Rendering sheet {i} of {n}…") if j.unit == "sheet" else tr("Rendering page {i} of {n}…")
        self._busy(True, rendering.format(i=1, n=j.count))
        self._pending_save = None
        cancel = self._cancel

        def progress(i):
            if i >= j.count:   # a print: every page drawn, now it goes to the printer (and can't be stopped)
                self.status.emit(tr("Sending to the printer…"))
                QTimer.singleShot(0, lambda: sb.cancel_btn.setEnabled(False))
            elif not cancel.is_set():
                self.status.emit(rendering.format(i=i + 1, n=j.count))
            QTimer.singleShot(0, lambda: bar.setValue(i + 1))
        self.worker.submit(lambda: ("job", jobs.run(j, device, progress, cancel.is_set), done, failed))

    def _escape(self):
        """Esc: closes the tour if it's showing, lets go of the box chosen on a page arranged by hand, else cancels a
        print or save."""
        t = getattr(self, "_tour", None)
        if t is not None and t.isVisible():
            t.finish()
            return
        if self.preview.page.arranger.sel >= 0 and not self._busy_saving:
            self.preview.page.arranger.select(-1)
            return
        self.cancel_job()

    def cancel_job(self):
        """Cancel (or Esc): stop the print or save after the page being drawn."""
        # only a job with a Cancel button: a single page is done in a moment (and a PNG or SVG save can't stop)
        if not self._busy_saving or self._cancel.is_set() or self._pending_save is not None \
                or not self.sidebar.progress_row.isVisible() or not self.sidebar.cancel_btn.isEnabled():
            return
        self._cancel.set()
        self.sidebar.cancel_btn.setEnabled(False)
        self._msg(tr("Cancelling after this page…"))

    def _job_done(self, _n, r):
        kind = r[0]
        if kind == "job":
            _k, ok, done, failed = r
            device, self._device = self._device, None
            stopped = not ok and self._cancel.is_set()
            message = self._job_stopped if stopped else done if ok else failed
            path = self._job_path
            if stopped and not path and QPrinter is not None and isinstance(device, QPrinter) and device.outputFileName():
                path = device.outputFileName()   # the print dialog's "Print to file": nothing written, or not kept
                message = tr("Printing cancelled: no file was written.")
            if stopped and path and os.path.exists(path):   # a half-written PDF isn't kept
                try:
                    os.remove(path)
                except OSError:
                    pass
            deliver, self._job_deliver = getattr(self, "_job_deliver", None), None
            if deliver:
                device = None   # (the PDF writer finishes its file as it goes)
                if ok:
                    try:
                        chosen.deliver(*deliver)   # Android: the PDF copied to the address its chooser gave
                    except OSError as why:
                        print(f"inkline: couldn't copy the PDF to {deliver[1]!r}: {why}")
                        ok, message = False, failed
                else:
                    chosen.discard(*deliver)
            self._job_path = None
            self._busy(False, message)
            then, self._job_then = getattr(self, "_job_then", None), None
            if ok and then is not None:
                then()
            return
        _k, data, name = r
        k, ext, filt = self._pending_save
        self._busy(False, "")
        path = self._ask_path(tr("Save {kind}").format(kind=ext.upper()), name, ext, filt)
        if not path:
            self._msg(tr("Save cancelled."))
            return
        try:
            with chosen.writing(path) as local:   # (Android: copied to the address its chooser gave)
                if k == "png":
                    from inkengine.output import save_png
                    if not save_png(data, local):   # (greyscale when it is all grey: faster, half the size)
                        raise OSError
                else:
                    with open(local, "w", encoding="utf-8") as f:
                        f.write(data)
            self._msg(tr("Saved {name}").format(name=chosen.name(path)))
        except OSError:
            self._msg(tr("Couldn't write {path}. Check the folder permissions.").format(path=chosen.name(path)))

    def _worker_failed(self, _n, why):
        self._job_failed(why)

    def _job_failed(self, why):
        print(f"inkline: a print or save failed: {why!r}")
        deliver, self._job_deliver = getattr(self, "_job_deliver", None), None
        if deliver:
            chosen.discard(*deliver)
        self._job_path = None
        self._cancel.clear()
        self._busy(False, tr("That couldn't be finished. Check the folder permissions or the printer, then try again."))
        self._device = None

    def _busy(self, on, text):
        self._busy_saving = on
        sb = self.sidebar
        for b in (sb.print_btn, sb.png_btn, sb.pdf_btn, sb.svg_btn):
            b.setEnabled(not on)
        if not on:
            sb.progress_row.hide()
            sb.sync()
        self._msg(text)

    def _msg(self, text):
        self.status.emit(text)
        # long enough to read (more for a longer message), then gone: it doesn't stay on through later screens
        timer = getattr(self, "_status_timer", None)
        if timer is None:
            return
        if text and not getattr(self, "_busy_saving", False):
            timer.start(max(STATUS_SECONDS * 1000, 60 * len(text)))
        else:
            timer.stop()

    def _clear_status(self, *_a):
        """A change made: the last message was about what came before."""
        if not self._busy_saving and self.sidebar.status.text():
            self._status_timer.stop()
            self.sidebar.set_status("")

    def show_shortcuts(self):
        """Help → Keyboard shortcuts: every one, from the menus and the window."""
        from .shortcuts import ShortcutsDialog
        ShortcutsDialog(self).exec()

    def _fit_guide(self):
        """The guide (once opened) in one column filling the window on a phone, else beside it: as touch is switched
        and the window's width changes, while it's open too."""
        g = getattr(self, "_guide", None)
        if g is not None:
            g.set_one_column(theme.TOUCH["on"] and self._narrow)

    def show_guide(self, page=None, anchor=""):
        """Help → User guide (at its contents), or F1: at the page about the rail's page shown; a section's "?": at
        its page and heading. One guide window, beside this one, as History is; on a phone it fills the window."""
        from . import guide
        if page is None:
            page = guide.CONTEXT.get(self.sidebar.page_key(), "index")
        if getattr(self, "_guide", None) is None:
            self._guide = guide.GuideDialog(self)
        self._fit_guide()
        self._guide.open_page(page, anchor)
        return self._guide

    def show_history(self):
        """Every undo step in a list beside the window: choosing one goes back (or forward) to it."""
        if self._history_view is None:
            d = QDialog(self)
            d.setWindowTitle(tr("History"))
            view = QUndoView(self.history, d)
            view.setEmptyLabel(tr("Start"))    # the top row: how things were before the first step
            lay = QVBoxLayout(d)
            lay.setContentsMargins(8, 8, 8, 8)
            lay.addWidget(view)
            d.resize(260, 360)
            self._history_view = d
        self._history_view.show()
        self._history_view.raise_()
        self._history_view.activateWindow()

    def show_tour(self, first=False, then=None):
        """The window's tour; the first time, finishing or skipping it is remembered. then() runs when it ends."""
        from . import tour
        if getattr(self, "_tour", None) is not None and self._tour.isVisible():
            return self._tour
        seen = tour.mark_seen if first and self.remember else None

        def done():
            if seen:
                seen()
            if then:   # just after: not inside the tap or key that ended the tour (Android waits for that to finish)
                QTimer.singleShot(0, then)
        self._tour = tour.Tour(self, done=done if (seen or then) else None)
        self._tour.start()
        return self._tour

    def offer_tour(self, then=None):
        """At start: the tour, the first time 6.0 opens; then() when it ends (the question about updates waits for it:
        on a phone it opened over the tour, 7.1.0). Whether the tour was shown."""
        from . import tour
        if tour.due(self.remember):
            self.show_tour(first=True, then=then)
            return True
        return False

    def offer_whats_new(self):
        """At start: the first time after an update, what's changed since the version used last."""
        seen = whatsnew.due(self.version, self.remember)
        if seen is None:
            return False
        return self.show_whats_new(seen or None)

    def show_whats_new(self, seen=None):
        text = whatsnew.notes(self.version, seen)
        if not text:
            if seen is None:   # from the Help menu: say so rather than show nothing
                self._msg(tr("There are no release notes for this version of Inkline."))
            return False
        whatsnew.WhatsNew(self, self.version, text).exec()
        return True

    def report(self, kind):
        """Help → Report a problem… ("problem") or Suggest a feature… ("idea"): what Inkline adds to GitHub's form,
        shown first, then the form opened in the browser, filled in (report.py). Nothing is sent until the person
        presses Submit there. What's too long for a link goes on the clipboard, to paste into the form."""
        from . import report
        d = self._report_dialog(kind)
        d.copied.connect(lambda: self._msg(tr("The details are on the clipboard.")))
        if d.exec() != QDialog.DialogCode.Accepted:
            return False
        url, whole = report.issue_url(kind, self.version, d.chosen_settings())
        if not whole:
            QGuiApplication.clipboard().setText(d.text())
        if not QDesktopServices.openUrl(QUrl.fromEncoded(url.encode("ascii"))):
            QGuiApplication.clipboard().setText(url)
            self._msg(tr("Couldn't open your browser. The form's link is on the clipboard: paste it into your browser."))
            return False
        if whole:
            self._msg(tr("The form is open in your browser, filled in. Add what's missing, then press Submit."))
        else:
            self._msg(tr("The form is open in your browser. The details are too long for the link, so they're on the "
                         "clipboard: paste them into the form, then press Submit."))
        return True

    def _report_dialog(self, kind):
        from .report_dialog import ReportDialog
        return ReportDialog(self, kind, self.version, self.state.settings)

    def _help_translate(self):
        """Which languages still need a native speaker's check, then the review site in the browser: the page for
        Inkline's language when it's one of them, else the list of languages."""
        waiting = i18n.needs_review()
        box = QMessageBox(QMessageBox.Icon.Question, tr("Help translate Inkline"), (
            tr("No native speaker has checked Inkline's translations into these languages yet: {languages}.").format(
                languages=i18n.join_list(i18n.LANGUAGES[c] for c in waiting))
            if waiting else tr("Every translation has been checked by a native speaker.")),
            QMessageBox.StandardButton.Cancel, self)
        box.setInformativeText(tr("The review pages show each translation beside the English, with a box to change "
                                  "it in, and send what you change to GitHub for you. Nothing is sent from Inkline "
                                  "itself."))
        go = box.addButton(tr("Open the review pages"), QMessageBox.ButtonRole.AcceptRole)
        box.setDefaultButton(go)
        box.exec()
        if box.clickedButton() is go:
            page = f"{i18n.LANG}.html" if i18n.LANG in waiting else ""
            QDesktopServices.openUrl(QUrl(TRANSLATE_URL + page))

    def _about(self):
        from .about import AboutDialog
        AboutDialog(self, self.version).exec()

    def closeEvent(self, e):
        if self._busy_saving:   # a PDF or print job is still drawing from the work
            self._msg(tr("Cancel the save or print (or wait for it to finish), then close Inkline."))
            e.ignore()
            return
        # unsaved changes to a project, or to photos (they aren't remembered), ask first; untitled settings
        # are remembered as before
        if (self.project_path is not None or self.state.photos) and not self._ask_to_save():
            e.ignore()
            return
        if self.remember and self._remember_timer.isActive():
            self._save_settings()
        self._release_clipboard()
        if self.keeper is not None:   # closed properly: nothing to recover
            self._keep_timer.stop()
            self.keeper.finish()
            recovery.release()
        super().closeEvent(e)
