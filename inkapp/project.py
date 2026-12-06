"""Project files (.inkline): everything being made, in one file to open again later or move to another computer.

A project is JSON: the settings (a booklet's own pages included), and each photo with its crop. Photos are kept
inside the file as PNG, so a project still opens when the pictures it was made from have moved or gone.

The settings hold the puzzle engine (inkengine/engine.py) beside the design numbers: a project saved before Inkline 7.0
has none and opens with engine 1, so every puzzle in it is the one it was. FORMAT stays 1: an older Inkline opens a
7.0 project, skipping the engine, and draws everything the same except its kakuros (made the 6.x way), which seemed
better than refusing the whole file.
"""

import base64
import json
import os
import threading
from dataclasses import dataclass, field, replace

from PySide6.QtCore import QBuffer, QByteArray, QIODevice
from PySide6.QtGui import QImage

from inkengine.page import Settings
from inkengine.photo import Photo

EXT = "inkline"
FILTER = "Inkline projects (*.inkline)"
FORMAT = 3          # bumped only if an older Inkline would read a newer file wrongly
# Format 2 (7.0): a class set's names can carry each child's own level ("Ava (4-6), Ben"), or a page is arranged by
# hand; an older Inkline would print the level as part of the name, or open the page as something else. Only such a
# file is written as format 2; any other is still format 1, so an older Inkline keeps opening it.
# Format 3 (8.0): a page arranged by hand has a picture (one of Inkline's, or the teacher's own), which a 7.x Inkline
# would leave out, losing it if the project were saved again there. Only such a file is format 3.


class ProjectError(Exception):
    """A project that can't be read: the message says why, for the status line."""


@dataclass
class Project:
    settings: Settings
    photos: list = field(default_factory=list)
    sel: int = 0          # the photo being cropped
    book_sel: int = 0     # the booklet page being edited
    skipped: int = 0      # photos in the file that couldn't be read (left out)
    class_set: dict = None   # Paper → Copies and Names: how many, the names, new designs, answers (None: none)


_PACKED = {}                  # photo id -> its PNG, base64: a photo's picture never changes (its crop is kept apart),
_PACKED_LOCK = threading.Lock()   # so saving again, or a recovery copy every minute, doesn't pack it again


def _packed(photo):
    with _PACKED_LOCK:
        text = _PACKED.get(photo.id)
    if text is None:
        text = _png(photo.image)
        with _PACKED_LOCK:
            if len(_PACKED) > 200:
                _PACKED.clear()
            _PACKED[photo.id] = text
    return text


def _png(img):
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    if not img.save(buf, "PNG"):
        raise OSError("couldn't pack a photo")
    return base64.b64encode(bytes(buf.data())).decode("ascii")


def _image(text):
    img = QImage()
    if not isinstance(text, str) or not img.loadFromData(QByteArray(base64.b64decode(text, validate=True)), "PNG"):
        raise ValueError("not a PNG")
    return img.convertToFormat(QImage.Format.Format_ARGB32)


def to_json(state, version="dev", extra=None):
    s = replace(state.settings, testpage=False)   # the printer test page is a look at the printer, not part of the work
    return {
        "app": "Inkline", "format": file_format(s, extra), "version": version,
        "settings": s.to_dict(),
        "photos": [{"name": p.name, "png": _packed(p), "rot": p.rot, "zoom": p.zoom, "panx": p.panx, "pany": p.pany,
                    "neutral": p.neutral} for p in state.photos],
        "sel": state.sel, "bookSel": state.book_sel,
        **(extra or {}),
    }


def uses_layouts(s):
    """Whether any page is arranged by hand (arrange.py): what an Inkline before 7.0 can't read."""
    return bool(s.layout) or any(p.get("layout") for p in s.page_list or [])


def uses_pictures(s):
    """Whether a page arranged by hand has a picture or an image (arrange.py): what an Inkline before 8.0 can't read."""
    from inkengine.arrange import has_pictures
    return has_pictures(s.layout) or any(has_pictures(p.get("layout")) for p in s.page_list or [])


def file_format(s, extra=None):
    """The format a file is written in: 1 (what every Inkline reads) unless a page is arranged by hand or the class
    set (extra) gives a child their own level, which an older Inkline would read as something else; then 2, which it
    refuses with a reason; 3 when an arranged page has a picture, which a 7.x Inkline refuses the same way."""
    from .classset import has_levels
    cs = (extra or {}).get("classSet")
    levels = isinstance(cs, dict) and has_levels(cs.get("names", ""))
    return 3 if uses_pictures(s) else 2 if uses_layouts(s) or levels else 1


def save(path, state, version="dev", extra=None):
    """Write the project (atomically: a crash never leaves half a file). Raises OSError. extra: more keys to
    keep in the file (a recovery copy's note of where the work came from)."""
    data = json.dumps(to_json(state, version, extra), ensure_ascii=False)
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(data)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def _num(v, default, lo, hi):
    try:
        return max(lo, min(hi, float(v)))
    except (TypeError, ValueError):
        return default


def from_json(data):
    try:
        return _from_json(data)
    except ProjectError:
        raise
    except Exception:   # anything else odd in the file (wrong types, absurd numbers, deep nesting): it's damaged
        raise ProjectError("isn't an Inkline project, or it's damaged") from None


def _from_json(data):
    if not isinstance(data, dict) or data.get("app") != "Inkline" or not isinstance(data.get("settings"), dict):
        raise ProjectError("isn't an Inkline project")
    try:
        fmt = int(data.get("format", 1))
    except (TypeError, ValueError):
        fmt = 0
    if fmt > FORMAT:
        from inkengine.i18n import tr
        raise ProjectError(tr("was saved by a newer Inkline ({version}). Update Inkline to open it").format(
            version=data.get("version", tr("unknown version"))))
    s = Settings.from_dict({**Settings().to_dict(), **Settings.from_dict(data["settings"]).to_dict()})
    photos, skipped = [], 0
    listed = data.get("photos") or []
    for p in listed if isinstance(listed, list) else []:
        if not isinstance(p, dict):
            continue
        try:
            img = _image(p.get("png"))
        except (ValueError, TypeError):
            skipped += 1   # one damaged photo doesn't lose the rest of the project
            continue
        rot = int(_num(p.get("rot"), 0, 0, 270)) // 90 * 90
        photos.append(Photo(img, rot=rot, zoom=_num(p.get("zoom"), 100, 100, 400), panx=_num(p.get("panx"), 0, -100, 100),
                            pany=_num(p.get("pany"), 0, -100, 100), neutral=bool(p.get("neutral", False)),
                            name=str(p.get("name") or "photo")))
    sel = int(_num(data.get("sel"), 0, 0, max(0, len(photos) - 1)))
    book_sel = int(_num(data.get("bookSel"), 0, 0, max(0, len(s.page_list) - 1)))
    return Project(replace(s, testpage=False), photos, sel, book_sel, skipped, class_set(data.get("classSet")))


def class_set(v):
    """A class set as kept in a project (Copies, Names, with each child's level, and their switches), each value
    checked; None if absent."""
    if not isinstance(v, dict):
        return None
    names = v.get("names")
    return {"copies": int(_num(v.get("copies"), 1, 1, 100)),
            "names": names[:4000] if isinstance(names, str) else "",
            "vary": v.get("vary") is not False, "answers": v.get("answers") is not False,
            "answer_book": v.get("answer_book") is True}


def class_set_json(cs):
    """What a project file keeps of a class set: {"classSet": ...}, or {} when it's as on a fresh start."""
    cs = class_set(cs)
    if cs is None or cs == class_set({}):
        return {}
    return {"classSet": cs}


def load(path):
    """The project in a file. Raises ProjectError with a reason fit to show (OSError if it can't be opened)."""
    return read(path)[0]


def read(path):
    """(the project, the file's JSON object), for keys beyond the project's own (a recovery copy's)."""
    with open(path, encoding="utf-8") as f:
        try:
            data = json.load(f)
        except (ValueError, RecursionError):
            raise ProjectError("isn't an Inkline project, or it's damaged") from None
    return from_json(data), data


def title(path):
    """The project's name, as the window title and recent list show it."""
    from .files import name as file_name   # (an Android address: the name its file chooser shows)
    name = file_name(path)
    return name[:-len(EXT) - 1] if name.lower().endswith("." + EXT) else name
