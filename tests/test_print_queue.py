"""File → Add to print queue / Print queue…: sheets gathered, then printed or saved together (inkapp/printqueue.py)."""

import json
import re
import time

import pytest
from PySide6.QtWidgets import QApplication, QDialog

from inkapp import config, printqueue
from inkapp.state import State
from inkengine.page import Settings
from conftest import settle


def _wait_done(w, seconds=60):
    app = QApplication.instance()
    end = time.time() + seconds
    while w._busy_saving and time.time() < end:
        app.processEvents()
        time.sleep(0.02)
    assert not w._busy_saving


def _boxes(path):
    return re.findall(rb"/MediaBox \[([^\]]*)\]", open(path, "rb").read())


def test_an_entry_keeps_the_work_and_what_print_makes_of_it():
    st = State(Settings(gen="sudoku", seed=4, dpi=72, name_line=True))
    e = printqueue.entry(st, {"copies": 1, "names": ["Ava", "Ben"], "levels": ["", "4-6"], "answers": True},
                         "Sudoku", "8.0.0")
    j, s = e.make()
    assert (j.label, j.count, s.seed) == ("copies", 3, 4)   # two copies and their answer page
    assert e.make(cream=False)[1].cream is False
    back, skipped = printqueue.from_json(json.loads(json.dumps({"entries": [e.to_json()]})))
    assert skipped == 0 and back[0].job == e.job and back[0].name == "Sudoku"


def test_a_damaged_entry_is_left_out():
    good = printqueue.entry(State(Settings(gen="maze")), {}, "Maze").to_json()
    data = {"entries": [good, {"name": "x", "job": {"wibble": 1}, "work": good["work"]},
                        {"name": "y", "job": {}, "work": {"app": "Other"}}, "nonsense"]}
    entries, skipped = printqueue.from_json(data)
    assert len(entries) == 1 and skipped == 3
    assert printqueue.from_json({"entries": [good] * 40})[0].__len__() == printqueue.MAX_ENTRIES


def test_sheet_names():
    assert printqueue.sheet_name(State(Settings(gen="sudoku"))) == "Sudoku"
    assert printqueue.sheet_name(State(Settings(gen="maze", title="Week 3 "))) == "Week 3"
    assert printqueue.sheet_name(State(Settings(gen="maze")), "Year 2") == "Year 2"
    assert printqueue.sheet_name(State(Settings(booklet=True))) == "Booklet"


@pytest.fixture
def win(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path / "config"))
    from inkapp.window import Window
    w = Window("8.0.0", remember=True)
    w.show()
    settle(w)
    w.msgs = []
    w.status.connect(w.msgs.append)
    yield w
    w.history.setClean()
    w.close()


def _make(w, **settings):
    w.state.update(dpi=72, **settings)
    w.sidebar.load()
    settle(w)


def test_sheets_added_are_kept_as_they_were_and_saved_as_one_pdf(win, tmp_path):
    _make(win, gen="sudoku")
    win.sidebar.copies.setText("3")
    settle(win)
    assert win.add_to_queue() and "1 sheet is waiting" in win.msgs[-1]
    win.sidebar.copies.setText("")
    _make(win, gen="maze", paper="a4", orient="landscape")
    assert win.add_to_queue() and "2 sheets are waiting" in win.msgs[-1]
    _make(win, gen="dots")   # changing the design afterwards doesn't change what's queued
    assert [e.name for e in win.print_queue] == ["Sudoku", "Maze"]
    assert json.loads(json.dumps(config.read(printqueue.FILE)))["entries"][1]["work"]["settings"]["gen"] == "maze"

    from inkapp.window import Window
    again = Window("8.0.0", remember=True)   # kept when Inkline closes
    assert [e.name for e in again.print_queue] == ["Sudoku", "Maze"]
    again.close()

    pdf = str(tmp_path / "queue.pdf")
    win._ask_path = lambda *a: pdf
    assert win.run_print_queue("pdf", empty_after=False)
    _wait_done(win)
    first = win.print_queue[0].make()[0].count   # three copies and their answer page
    assert f"Saved 2 sheets from the print queue ({first + 1} pages)" in win.msgs[-1]
    boxes = _boxes(pdf)
    assert len(boxes) == first + 1 and boxes[0].startswith(b"0 0 612") and boxes[-1].startswith(b"0 0 842")   # each
    assert all(b.startswith(b"0 0 612") for b in boxes[:first])                                             # its paper
    assert len(win.print_queue) == 2
    assert win.run_print_queue("pdf")
    _wait_done(win)
    assert win.print_queue == [] and config.read(printqueue.FILE) == {"entries": []}


def test_the_queue_has_a_limit_and_takes_no_test_page(win, monkeypatch):
    monkeypatch.setattr(printqueue, "MAX_ENTRIES", 1)
    _make(win, gen="maze")
    assert win.add_to_queue()
    assert not win.add_to_queue() and "full" in win.msgs[-1]
    monkeypatch.setattr(printqueue, "MAX_ENTRIES", 30)
    _make(win, testpage=True)
    assert not win.add_to_queue() and "test page" in win.msgs[-1]


def test_the_dialog_orders_removes_and_chooses(win):
    from inkapp.queue_dialog import QueueDialog
    d = QueueDialog(win)
    assert d.items.isHidden() and not d.empty.isHidden() and not d.print_btn.isEnabled()
    d.close()
    for gen in ("sudoku", "maze", "dots"):
        _make(win, gen=gen)
        win.add_to_queue()
    d = QueueDialog(win)
    assert d.items.count() == 3 and d.items.item(0).text() == "Sudoku: 1 page"
    assert d.count.text() == "3 sheets, 3 pages in all." and d.print_btn.isEnabled()
    assert not d.up_btn.isEnabled()
    d.items.setCurrentRow(2)
    d.move(-1)
    assert [e.work["settings"]["gen"] for e in win.print_queue] == ["sudoku", "dots", "maze"]
    assert d.items.currentRow() == 1
    d.remove()
    assert len(win.print_queue) == 2 and "out of the print queue" in win.msgs[-1]
    d._choose("pdf")
    assert d.action == "pdf" and d.result() == QDialog.DialogCode.Accepted
    d = QueueDialog(win)
    d.clear()
    assert win.print_queue == [] and d.items.isHidden()
    d.close()


def test_print_sends_each_sheet_as_its_own_job(win, monkeypatch):
    from inkapp import jobs
    sent = []

    class Printer:
        """Stands in for a QPrinter after the print dialog."""
        def __init__(self, *a):
            self.layouts, self.doc = [], ""

        def setPageLayout(self, layout):
            self.layouts.append(layout)

        def setDocName(self, n):
            self.doc = n

        def docName(self):
            return self.doc

        def setDuplex(self, d):
            sent.append(("duplex", d))

    calls = []
    monkeypatch.setattr(jobs, "print_parts", lambda parts, printer, progress, cancelled: calls.append(
        [(j.name, j.duplex) for j, _s in parts]) or True)
    _make(win, gen="maze")
    win.add_to_queue()
    _make(win, gen="maze", booklet=True, pages=3, fold=True)
    win.add_to_queue()
    q = printqueue.Queue(win.print_queue, cream=False)
    assert q.count == sum(e.make()[0].count for e in win.print_queue)
    assert [j.duplex for j, _s in q.parts] == [False, True]
    assert all(s.cream is False for _j, s in q.parts)
    assert q.run(jobs.QPrinter(jobs.QPrinter.PrinterMode.ScreenResolution))
    assert calls and calls[0][1][1] is True


def test_the_file_menu_has_the_queue_after_print(win):
    from inkengine.i18n import tr
    texts = [a.text() for a in win.menuBar().actions()[0].menu().actions()]
    i = texts.index(tr("&Print…"))
    assert texts[i + 1:i + 3] == [tr("A&dd to print queue"), tr("Print queu&e…")]


def test_show_print_queue_runs_what_the_dialog_chose(win, monkeypatch):
    class D:
        action, accepted = "pdf", True

        class empty_after:
            @staticmethod
            def isChecked():
                return False

        def exec(self):
            return QDialog.DialogCode.Accepted

        def deleteLater(self):
            pass
    ran = []
    monkeypatch.setattr(win, "_queue_dialog", lambda: D())
    monkeypatch.setattr(win, "run_print_queue", lambda action, empty: ran.append((action, empty)) or True)
    assert win.show_print_queue() and ran == [("pdf", False)]


def test_print_parts_sends_each_job_on_its_own(tmp_path):
    """Printed to a file, each job starts the file again: what's left is the last job, on its own paper."""
    from inkapp import jobs
    parts = [printqueue.entry(State(Settings(gen="maze", dpi=72)), {}, "Maze").make(cream=False),
             printqueue.entry(State(Settings(gen="dots", dpi=72, paper="a4", orient="landscape")),
                              {"copies": 2}, "Dots").make(cream=False)]
    printer = jobs.QPrinter(jobs.QPrinter.PrinterMode.ScreenResolution)
    printer.setOutputFormat(jobs.QPrinter.OutputFormat.PdfFormat)
    printer.setOutputFileName(str(tmp_path / "printed.pdf"))
    printer.setDocName("Print queue")
    seen = []
    assert jobs.print_parts(parts, printer, seen.append)
    boxes = _boxes(tmp_path / "printed.pdf")
    assert len(boxes) == parts[1][0].count and all(b.startswith(b"0 0 842") for b in boxes)
    assert seen[-1] == sum(j.count for j, _s in parts) and printer.docName() == "Print queue - " + parts[1][0].name
    assert not jobs.print_parts(parts, printer, None, lambda: True)   # cancelled while drawing: nothing sent
