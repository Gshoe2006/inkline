"""Edit → My word lists…: every saved word list, to rename, change, delete, import from a file or export to one. Laid
out as Edit → Settings is (labelled rows, hints, Close at the bottom right), and like it, changes are kept as they're
made: the window (window.set_word_lists) writes them to word-lists.json and puts them in every Word lists menu."""

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QListWidget, QListWidgetItem, QPlainTextEdit, QVBoxLayout,
                               QWidget)

from inkengine.i18n import tr

from . import theme, wordlists
from .widgets import Hint, OptionRow, button, line_edit

SAVE_AFTER_MS = 600   # words typed are kept once typing pauses (and when another list is chosen, or on Close)


class WordListsDialog(QDialog):
    def __init__(self, window, select=""):
        super().__init__(window)
        self.window = window
        self.setWindowTitle(tr("My word lists"))
        self.setObjectName("wordLists")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(theme.PAD_X, theme.PAD_X, theme.PAD_X, theme.PAD_X)
        outer.setSpacing(theme.SECTION_GAP)
        outer.addWidget(Hint("Save a list of words once, then put it into any page that takes words with the Word "
                             "lists button beside its words. Lists stay on this computer."))
        columns = QHBoxLayout()
        columns.setSpacing(theme.SECTION_GAP)
        left = QVBoxLayout()
        left.setSpacing(theme.ROW_GAP)
        self.lists = QListWidget()
        self.lists.setObjectName("wordListNames")
        self.lists.setAccessibleName(tr("Word lists"))
        left.addWidget(self.lists, 1)
        self.empty = Hint("No saved word lists yet. Make one with New list, or import a file a colleague sent.")
        left.addWidget(self.empty)
        self.empty_room = QWidget()   # with no lists, the room the list would take, under the note: it sits at the top
        left.addWidget(self.empty_room, 1)
        tools = QHBoxLayout()
        tools.setSpacing(theme.PAIR_GAP)
        self.new_btn = button("New list", "mini")
        self.delete_btn = button("Delete", "mini", "Delete the chosen list")
        tools.addWidget(self.new_btn)
        tools.addWidget(self.delete_btn)
        tools.addStretch(1)
        left.addLayout(tools)
        files = QHBoxLayout()
        files.setSpacing(theme.PAIR_GAP)
        self.import_btn = button("Import…", "mini", "Add a word list from a file (.inklinewords)")
        self.export_btn = button("Export…", "mini", "Save the chosen list as a file to share")
        files.addWidget(self.import_btn)
        files.addWidget(self.export_btn)
        files.addStretch(1)
        left.addLayout(files)
        columns.addLayout(left, 2)
        right = QVBoxLayout()
        right.setSpacing(theme.ROW_GAP)
        self.name = line_edit(max_length=wordlists.MAX_NAME)
        right.addWidget(OptionRow("Name", self.name))
        self.words = QPlainTextEdit()
        self.words.setTabChangesFocus(True)
        self.words.setPlaceholderText(tr("e.g.\nbecause\nfriend\ncat: Says miaow"))
        self.words_row = OptionRow("Words", self.words)
        right.addWidget(self.words_row, 1)
        right.addWidget(Hint("One word on each line. For a crossword or memory cards, put the clue or pair after a "
                             "colon: cat: Says miaow."))
        self.count = Hint()
        right.addWidget(self.count)
        columns.addLayout(right, 3)
        outer.addLayout(columns, 1)
        for b in (self.new_btn, self.delete_btn, self.import_btn, self.export_btn):
            b.setAutoDefault(False)
        row = QHBoxLayout()
        row.setSpacing(theme.PAIR_GAP)
        row.addStretch(1)
        close = button("Close", "primary")
        close.setAutoDefault(False)   # Enter in the name keeps it; it doesn't close the window
        close.clicked.connect(self.accept)
        row.addWidget(close)
        outer.addLayout(row)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(SAVE_AFTER_MS)
        self._timer.timeout.connect(self.flush)
        self._shown = None   # the list being edited, by name
        self.lists.currentItemChanged.connect(lambda cur, _prev: self._show(cur.data(Qt.ItemDataRole.UserRole)
                                                                            if cur else None))
        self.name.editingFinished.connect(self._rename)
        self.words.textChanged.connect(self._typed)
        self.new_btn.clicked.connect(self.new_list)
        self.delete_btn.clicked.connect(self.delete_list)
        self.import_btn.clicked.connect(self._import)
        self.export_btn.clicked.connect(lambda: self._shown and (self.flush(), window.export_word_list(self._shown, self)))
        self._fill(select)
        self.setMinimumWidth(620)
        self.resize(680, 480)

    # --- the list of lists --------------------------------------------------------------------------------------
    def _fill(self, select=""):
        lists = self.window.word_lists
        self.lists.blockSignals(True)
        self.lists.clear()
        for n in sorted(lists, key=str.lower):
            item = QListWidgetItem(n)
            item.setData(Qt.ItemDataRole.UserRole, n)
            self.lists.addItem(item)
        self.lists.blockSignals(False)
        names = sorted(lists, key=str.lower)
        chosen = select if select in lists else names[0] if names else None
        if chosen is not None:
            self.lists.setCurrentRow(names.index(chosen))
        self._show(chosen)
        self.empty.setVisible(not lists)
        self.empty_room.setVisible(not lists)
        self.lists.setVisible(bool(lists))

    def _show(self, name):
        self.flush()
        self._shown = name
        words = self.window.word_lists.get(name, []) if name else []
        for w in (self.name, self.words):
            w.blockSignals(True)
        self.name.setText(name or "")
        self.words.setPlainText(wordlists.box_text(words))
        for w in (self.name, self.words):
            w.blockSignals(False)
        for w in (self.name, self.words, self.delete_btn, self.export_btn):
            w.setEnabled(name is not None)
        self._count(words)

    def _count(self, words):
        clues = sum(1 for _w, c in words if c)
        if not words:
            text = ""
        elif len(words) == 1:
            text = tr("1 word, with a clue.") if clues else tr("1 word.")
        else:
            text = (tr("{n} words, {m} with a clue.") if clues else tr("{n} words.")).format(n=len(words), m=clues)
        self.count.setText(text)

    # --- changes, kept as they're made -------------------------------------------------------------------------
    def _typed(self):
        self._count(wordlists.words_from_text(self.words.toPlainText()))
        self._timer.start()

    def flush(self):
        """Keep the words typed for the list shown (if they changed)."""
        self._timer.stop()
        name = self._shown
        if name is None or name not in self.window.word_lists:
            return
        words = wordlists.words_from_text(self.words.toPlainText())
        if words and words != self.window.word_lists[name]:
            self.window.set_word_lists({**self.window.word_lists, name: words})

    def _rename(self):
        old, new = self._shown, wordlists.clean_name(self.name.text())
        if old is None or new == old:
            return
        if not new or new in self.window.word_lists:
            self.window._msg(tr("There's already a list called “{name}”.").format(name=new) if new else
                             tr("A list needs a name."))
            self.name.setText(old)
            return
        self.flush()
        lists = {(new if k == old else k): v for k, v in self.window.word_lists.items()}
        if self.window.set_word_lists(lists, tr("Renamed the list to “{name}”.").format(name=new)):
            self._shown = new
            self._fill(new)

    def new_list(self):
        self.flush()
        if len(self.window.word_lists) >= wordlists.MAX_LISTS:
            self.window._msg(tr("You have {n} word lists, the most Inkline keeps. Delete one under Edit → My word "
                                "lists first.").format(n=wordlists.MAX_LISTS))
            return None
        name = wordlists.free_name(tr("New list"), self.window.word_lists)
        if self.window.set_word_lists({**self.window.word_lists, name: [(tr("word"), "")]}):
            self._fill(name)
            self.words.setFocus()
            self.words.selectAll()
            return name
        return None

    def delete_list(self):
        name = self._shown
        if name is None:
            return
        self._timer.stop()
        self._shown = None
        lists = {k: v for k, v in self.window.word_lists.items() if k != name}
        self.window.set_word_lists(lists, tr("Deleted the list “{name}”.").format(name=name))
        self._fill()

    def _import(self):
        self.flush()
        name = self.window.import_word_list(parent=self)
        if name:
            self._fill(name)
