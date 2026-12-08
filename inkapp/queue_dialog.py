"""File → Print queue…: the sheets added with File → Add to print queue, to put in order, take out, then print or save
together. Laid out as Edit → My word lists is (a list with its buttons under it, hints, the buttons at the bottom
right), and like it, changes are kept as they're made: the window (window.set_print_queue) writes them to
print-queue.json."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QHBoxLayout, QListWidget, QListWidgetItem, QVBoxLayout, QWidget

from inkengine.i18n import tr

from . import theme
from .widgets import Hint, button, check


def describe(e):
    """("Sudoku 4: 30 copies and 8 answer pages", its pages), or (why it can't be made now, 0)."""
    from .jobs import Job
    try:
        j, _s = e.make()
    except Exception:   # pages that no longer make sense, or a damaged entry: it still shows, to take out
        return tr("{name}: can't be made now; remove it").format(name=e.name), 0
    what = j.amount() if isinstance(j, Job) and (j.count > 1 or j.label in ("copies", "booklets")) else tr("1 page")
    return tr("{name}: {what}").format(name=e.name, what=what), j.count


class QueueDialog(QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.action = None   # "print" or "pdf", once one is chosen
        self.setWindowTitle(tr("Print queue"))
        self.setObjectName("printQueue")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(theme.PAD_X, theme.PAD_X, theme.PAD_X, theme.PAD_X)
        outer.setSpacing(theme.SECTION_GAP)
        outer.addWidget(Hint("Add sheets with File → Add to print queue as you make them, then print them, or save "
                             "them as one PDF, all at once. Each keeps its own paper, copies and names."))
        self.items = QListWidget()
        self.items.setObjectName("printQueueItems")
        self.items.setAccessibleName(tr("Print queue"))
        outer.addWidget(self.items, 1)
        self.empty = Hint("The print queue is empty. Make a sheet, then choose File → Add to print queue.")
        outer.addWidget(self.empty)
        self.empty_room = QWidget()   # with nothing queued, the room the list would take, under the note
        outer.addWidget(self.empty_room, 1)
        tools = QHBoxLayout()
        tools.setSpacing(theme.PAIR_GAP)
        self.up_btn = button("Move up", "mini")
        self.down_btn = button("Move down", "mini")
        self.remove_btn = button("Remove", "mini", "Take the chosen sheet out of the queue")
        self.clear_btn = button("Empty the queue", "mini")
        for b in (self.up_btn, self.down_btn, self.remove_btn):
            tools.addWidget(b)
        tools.addStretch(1)
        tools.addWidget(self.clear_btn)
        outer.addLayout(tools)
        self.count = Hint()
        outer.addWidget(self.count)
        self.empty_after = check("Empty the queue once it's printed or saved", True)
        outer.addWidget(self.empty_after)
        row = QHBoxLayout()
        row.setSpacing(theme.PAIR_GAP)
        row.addStretch(1)
        close = button("Close")
        close.clicked.connect(self.reject)
        self.pdf_btn = button("Save PDF…", tip="Save every sheet in the queue as one PDF")
        self.print_btn = button("Print…", "primary", "Print every sheet in the queue")
        self.print_btn.setDefault(True)
        self.pdf_btn.clicked.connect(lambda: self._choose("pdf"))
        self.print_btn.clicked.connect(lambda: self._choose("print"))
        for b in (self.up_btn, self.down_btn, self.remove_btn, self.clear_btn, close, self.pdf_btn):
            b.setAutoDefault(False)
        row.addWidget(close)
        row.addWidget(self.pdf_btn)
        row.addWidget(self.print_btn)
        outer.addLayout(row)
        self.up_btn.clicked.connect(lambda: self.move(-1))
        self.down_btn.clicked.connect(lambda: self.move(1))
        self.remove_btn.clicked.connect(self.remove)
        self.clear_btn.clicked.connect(self.clear)
        self.items.currentRowChanged.connect(lambda _r: self._sync())
        self._fill(0)
        self.setMinimumWidth(520)
        self.resize(560, 420)

    def _fill(self, row):
        entries = self.window.print_queue
        self.items.blockSignals(True)
        self.items.clear()
        pages = 0
        for e in entries:
            text, n = describe(e)
            pages += n
            self.items.addItem(QListWidgetItem(text))
        self.items.blockSignals(False)
        if entries:
            self.items.setCurrentRow(max(0, min(row, len(entries) - 1)))
        n = len(entries)
        self.count.setText("" if not n else (tr("1 sheet, {pages} pages in all.") if n == 1 else
                                             tr("{n} sheets, {pages} pages in all.")).format(n=n, pages=pages))
        self.empty.setVisible(not n)
        self.empty_room.setVisible(not n)
        self.items.setVisible(bool(n))
        self._sync()

    def _sync(self):
        n, r = len(self.window.print_queue), self.items.currentRow()
        self.up_btn.setEnabled(r > 0)
        self.down_btn.setEnabled(0 <= r < n - 1)
        self.remove_btn.setEnabled(0 <= r < n)
        for w in (self.clear_btn, self.pdf_btn, self.print_btn, self.empty_after):
            w.setEnabled(n > 0)

    def move(self, step):
        q, r = list(self.window.print_queue), self.items.currentRow()
        if not (0 <= r < len(q) and 0 <= r + step < len(q)):
            return
        q[r], q[r + step] = q[r + step], q[r]
        if self.window.set_print_queue(q):
            self._fill(r + step)

    def remove(self):
        q, r = list(self.window.print_queue), self.items.currentRow()
        if not 0 <= r < len(q):
            return
        name = q.pop(r).name
        if self.window.set_print_queue(q, tr("Took {name} out of the print queue.").format(name=name)):
            self._fill(r)

    def clear(self):
        if self.window.set_print_queue([], tr("Emptied the print queue.")):
            self._fill(0)

    def _choose(self, action):
        self.action = action
        self.accept()
