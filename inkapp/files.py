"""Files the person chooses, wherever they are: an ordinary path, or on Android an address the system's file chooser
gives (content://…), which only Qt's QFile can read and write.

On Android, Save PDF wrote an empty file (7.1.0): Inkline put ".pdf" on the end of the address, which made it another
address, and Python's open() can't open one at all. So every file chosen to open or save goes through here: for an
ordinary path everything is as before; for an address, Inkline reads a copy of it, writes a file of its own and then
copies that to the address, and names it by the name the chooser shows.
"""

import contextlib
import os
import tempfile

URI_SCHEMES = ("content://",)


def is_uri(path):
    """Whether path is an address a file chooser gave (Android), not a path."""
    return isinstance(path, str) and path.startswith(URI_SCHEMES)


def name(path):
    """The file's name, to show: an address's name is the one its chooser shows (Qt asks Android for it)."""
    if not is_uri(path):
        return os.path.basename(path)
    from PySide6.QtCore import QFileInfo, QUrl
    shown = QFileInfo(path).fileName() or path.rsplit("/", 1)[-1]   # on Android, the name the chooser shows
    shown = QUrl.fromPercentEncoding(shown.encode())                 # elsewhere e.g. "primary%3ADownload%2Fsheet.pdf"
    return shown.rsplit("/", 1)[-1].rsplit(":", 1)[-1] or shown


def exists(path):
    if is_uri(path):
        from PySide6.QtCore import QFile
        return QFile.exists(path)
    return os.path.isfile(path)


def absolute(path):
    """As kept (in Open recent, as the project's place): an address as it is, a path made absolute."""
    return path if is_uri(path) else os.path.abspath(path)


def folder(path, otherwise):
    """The folder a chosen file is in, to start the next chooser there; for an address (no folder Inkline can use),
    otherwise."""
    return otherwise if is_uri(path) else os.path.dirname(os.path.abspath(path))


def with_extension(path, ext):
    """A chosen path ending in .ext, as asked for; an address as the chooser gave it (another ending makes it another
    address, and an empty file)."""
    if is_uri(path) or path.lower().endswith("." + ext.lower()):
        return path
    return path + "." + ext


def _read_uri(path):
    from PySide6.QtCore import QFile, QIODevice
    f = QFile(path)
    if not f.open(QIODevice.OpenModeFlag.ReadOnly):
        raise OSError(f"couldn't read {path}: {f.errorString()}")
    try:
        return bytes(f.readAll().data())
    finally:
        f.close()


def _write_uri(path, data):
    from PySide6.QtCore import QFile, QIODevice
    f = QFile(path)
    if not f.open(QIODevice.OpenModeFlag.WriteOnly | QIODevice.OpenModeFlag.Truncate):
        raise OSError(f"couldn't write {path}: {f.errorString()}")
    try:
        if f.write(data) != len(data):
            raise OSError(f"couldn't write all of {path}: {f.errorString()}")
    finally:
        f.close()


def _temp_path(path):
    suffix = os.path.splitext(name(path))[1] or ".tmp"
    fd, temp = tempfile.mkstemp(prefix="inkline-", suffix=suffix)
    os.close(fd)
    return temp


@contextlib.contextmanager
def reading(path):
    """A path to read the chosen file from: the path itself, or for an address a copy of it (removed afterwards)."""
    if not is_uri(path):
        yield path
        return
    temp = _temp_path(path)
    try:
        with open(temp, "wb") as f:
            f.write(_read_uri(path))
        yield temp
    finally:
        with contextlib.suppress(OSError):
            os.remove(temp)


@contextlib.contextmanager
def writing(path):
    """A path to write the chosen file to: the path itself, or for an address a file of Inkline's own, copied to the
    address once the block has written it (and not if it raised). OSError if the copy fails."""
    if not is_uri(path):
        yield path
        return
    temp = _temp_path(path)
    try:
        yield temp
        with open(temp, "rb") as f:
            _write_uri(path, f.read())
    finally:
        with contextlib.suppress(OSError):
            os.remove(temp)


def scratch_for(path):
    """For a job written later (Save PDF draws on the worker): where to write it, the path itself or for an address a
    file of Inkline's own, to deliver() once written."""
    return _temp_path(path) if is_uri(path) else path


def deliver(scratch, path):
    """Copy what was written at scratch to the chosen address, and remove scratch (nothing to do for a path).
    OSError if the copy fails."""
    if scratch == path:
        return
    try:
        with open(scratch, "rb") as f:
            _write_uri(path, f.read())
    finally:
        with contextlib.suppress(OSError):
            os.remove(scratch)


def discard(scratch, path):
    """A job that wasn't finished: its own file goes (a path's half-written file is removed by the caller, as before)."""
    if scratch != path:
        with contextlib.suppress(OSError):
            os.remove(scratch)
