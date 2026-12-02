"""Files chosen to open or save, at a path or (Android) at an address a file chooser gives: Save PDF wrote an empty
file on a phone (7.1.0), as Inkline put ".pdf" on the address and Python's open() can't open one. Android's QFile is
stood in for here: the test computer has no content:// addresses."""

import os

import pytest
from PySide6.QtWidgets import QApplication, QFileDialog

from helpers import settle_layouts, wait_until
from inkapp import files

URI = "content://com.android.externalstorage.documents/document/primary%3ADownload%2Fsheet"


@pytest.fixture
def phone(monkeypatch):
    """Addresses that read and write a dict, as Android's QFile would its documents."""
    store = {}

    def read(path):
        if path not in store:
            raise OSError("no such document")
        return store[path]

    def write(path, data):
        store[path] = bytes(data)
    monkeypatch.setattr(files, "_read_uri", read)
    monkeypatch.setattr(files, "_write_uri", write)
    monkeypatch.setattr(files, "exists", lambda p: p in store if files.is_uri(p) else os.path.isfile(p))
    return store


@pytest.fixture
def win(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path / "config"))
    QApplication.instance() or QApplication([])
    from inkapp.window import Window
    w = Window("7.1.0", remember=False)
    w.show()
    settle_layouts()
    yield w
    wait_until(lambda: not w._busy_saving, timeout=60)
    w.history.setClean()   # closing doesn't ask
    w.close()
    w.deleteLater()
    settle_layouts()


def test_paths_are_as_before(tmp_path):
    p = str(tmp_path / "a")
    assert not files.is_uri(p)
    assert files.with_extension(p, "pdf") == p + ".pdf" and files.with_extension(p + ".PDF", "pdf") == p + ".PDF"
    assert files.folder(p, "/elsewhere") == str(tmp_path) and files.absolute("x") == os.path.abspath("x")
    with files.writing(p) as local:
        assert local == p
    with files.reading(p) as local:
        assert local == p


def test_an_address_keeps_its_ending_and_folder(tmp_path):
    assert files.is_uri(URI)
    assert files.with_extension(URI, "pdf") == URI                 # ".pdf" on the end made it another address
    assert files.folder(URI, str(tmp_path)) == str(tmp_path)       # no folder to start the next chooser in
    assert files.absolute(URI) == URI
    QApplication.instance() or QApplication([])
    assert files.name(URI) == "sheet"                               # the name, not the address


def test_writing_to_an_address_copies_what_was_written(phone):
    with files.writing(URI) as local:
        assert local != URI
        with open(local, "wb") as f:
            f.write(b"hello")
    assert phone[URI] == b"hello" and not os.path.exists(local)    # copied, and Inkline's own file gone
    with pytest.raises(RuntimeError):
        with files.writing(URI + "2") as local:
            raise RuntimeError("it failed half way")
    assert URI + "2" not in phone and not os.path.exists(local)    # nothing copied from a failed write


def test_reading_an_address_reads_a_copy(phone):
    phone[URI] = b"words"
    with files.reading(URI) as local:
        assert open(local, "rb").read() == b"words"
    assert not os.path.exists(local)


def test_save_pdf_to_an_address_writes_the_pdf_there(phone, win, monkeypatch):
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (URI, ""), raising=False)
    win.save("pdf")
    wait_until(lambda: URI in phone and not win._busy_saving, timeout=60)
    assert phone[URI].startswith(b"%PDF") and len(phone[URI]) > 1000   # a real PDF, not an empty file
    assert "sheet" in win.sidebar.status.text()                           # "Saved sheet", by its name


def test_save_project_and_open_it_again_at_an_address(phone, win, monkeypatch):
    win.state.update(gen="maze", complexity=7)
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (URI, ""), raising=False)
    assert win.save_project_as()
    assert phone[URI].startswith(b"{") and win.project_path == URI      # written there, and kept as its place
    win.new_project()
    assert win.open_project(URI) and win.state.settings.gen == "maze" and win.state.settings.complexity == 7
