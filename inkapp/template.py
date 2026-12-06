"""Template files (.inklinetemplate): a design to share with another teacher, as a starting point.

A project (.inkline) is your own work, kept whole: its photos, the class set's names, everything. A template is
only how the page is made — the design's settings, and a booklet's (or worksheet pack's) own pages — so it's safe to
pass on. Left out: photos and class sets (never part of the settings), the name or word typed for name pages and
name mazes (often a child's name), the paper, margin and resolution (the printer's, which the one who imports keeps),
and the printer test page.

A template is small JSON:

    {"app": "Inkline", "kind": "template", "format": 1, "version": "6.4.0",
     "name": "Spelling week", "description": "Five days of worksheets, Year 2",
     "what": "booklet", "settings": {"gen": "maze", "complexity": 4, ..., "page_list": [{...}, ...]}}

It's read as untrusted input: at most MAX_BYTES, JSON only, every setting checked against what Settings allows
(type, range, choices, length). Anything out of place refuses the whole file with a reason; keys this version
doesn't know are skipped, so a template from a newer Inkline that only adds settings still imports.

The puzzle engine (inkengine/engine.py) goes with the design numbers: a template saved by Inkline 7.0 or later has
"engine", and one saved before has none and imports as engine 1, so its puzzles come out as they did for the teacher
who made it. A newer engine than this Inkline has is brought down to its newest (the template still imports, with
its kakuros made this Inkline's way). A preset made from a template has no design number, so no engine either.
"""

import json
import math
import os
import unicodedata
from dataclasses import fields, field

from inkengine import engine
from inkengine.arrange import ALIGNS, ITEM_KINDS, MAX_ITEMS, MAX_SLOT, MIN_SIZE, TEXT_SIZES
from inkengine.pictures import PICTURES
from inkengine.page import LENGTHS, PAGE_KEYS, PAGE_ONLY, RANGES, Settings, _choices

EXT = "inklinetemplate"
FILTER = "Inkline templates (*.inklinetemplate)"
FORMAT = 3               # bumped only if an older Inkline would read a newer template wrongly: 2, pages arranged
                         # by hand; 3, one of Inkline's pictures on one (each written only by templates that have
                         # one: project.file_format)
MAX_BYTES = 512 * 1024   # a booklet of 40 pages with every word list full is about 200 KB
MAX_NAME = 40            # as a preset's name
MAX_DESCRIPTION = 200
MAX_TEXT = 200           # a text setting with no length of its own (its choices are checked anyway)
MAX_PAGES = 40           # sidebar.MAX_BOOK_PAGES
# what a template never holds: the printer's paper (the importer keeps theirs), the printer test page, and names
PAPER_KEYS = ("paper", "orient", "margin", "dpi")
PERSONAL_KEYS = ("name_text", "maze_word")   # name pages and name mazes: often a child's name
LEFT_OUT = set(PAPER_KEYS) | set(PERSONAL_KEYS) | {"testpage"}
# what a preset made from a template leaves out, as Save preset does (state.NOT_IN_PRESETS)
NOT_IN_PRESETS = ("seed", "page_seeds", "engine")
_HIDDEN = {"‪", "‫", "‬", "‭", "‮", "⁦", "⁧", "⁨", "⁩"}   # bidi overrides


class TemplateError(Exception):
    """A template that can't be imported: the message (in English, for tr) says why, after "it"."""

    def __init__(self, message, **values):
        super().__init__(message)
        self.values = values

    def text(self):
        from inkengine.i18n import tr
        return tr(str(self)).format(**self.values)


class Template:
    def __init__(self, name, description, settings):
        self.name = name                # shown on import, and the preset's name with Add to Presets
        self.description = description
        self.settings = settings        # {setting: value}: only what a template holds, each checked

    @property
    def what(self):
        return "booklet" if self.settings.get("booklet") and self.settings.get("page_list") else "design"

    def preset(self):
        """The template as a saved preset (Presets → Saved), without the design number, as Save preset keeps one."""
        return {k: v for k, v in self.settings.items() if k not in NOT_IN_PRESETS}


def _types():
    return {f.name: type(f.default) for f in fields(Settings) if not isinstance(f.default, type(field()))}


def settings_of(s):
    """What a template keeps of the settings: {setting: value}, ready for JSON."""
    out = {k: v for k, v in s.to_dict().items() if k not in LEFT_OUT}
    out["page_seeds"] = {str(k): int(v) for k, v in (s.page_seeds or {}).items()}
    out["page_list"] = [{k: v for k, v in p.items() if k in PAGE_KEYS + PAGE_ONLY and k not in PERSONAL_KEYS}
                        for p in s.page_list[:MAX_PAGES]]
    for p, page in zip(out["page_list"], s.page_list):
        if page.get("layout"):
            p["layout"] = _layout_out(page["layout"])
    out.pop("layout", None)
    if s.layout:   # (left out when there's none: a template without one reads as it always did)
        out["layout"] = _layout_out(s.layout)
    return out


def _layout_out(items):
    """A page arranged by hand, as a template keeps it: a design's name or word for a name page left out, and the
    teacher's own pictures (images), as photos are."""
    return [{k: v for k, v in it.items() if k not in PERSONAL_KEYS} for it in items[:MAX_ITEMS] if it.get("kind") != "image"]


def clean_text(text, most):
    """A name or description as it may be shown: one line, no control or direction-changing characters."""
    text = "".join(" " if unicodedata.category(c) in ("Cc", "Zl", "Zp") else c for c in text if c not in _HIDDEN)
    return " ".join(text.split())[:most].strip()


def to_json(s, name, description="", version="dev"):
    t = Template(clean_text(name, MAX_NAME), clean_text(description, MAX_DESCRIPTION), settings_of(s))
    from inkengine.arrange import has_pictures
    from .project import file_format
    fmt = file_format(s)
    kept = t.settings.get("layout", []), *(p.get("layout", []) for p in t.settings.get("page_list", []))
    if fmt == 3 and not any(has_pictures(items) for items in kept):   # its only pictures were images, left out
        fmt = 2
    return {"app": "Inkline", "kind": "template", "format": fmt, "version": version,
            "name": t.name, "description": t.description, "what": t.what, "settings": t.settings}


def save(path, s, name, description="", version="dev"):
    """Write a template (atomically). Raises OSError."""
    data = json.dumps(to_json(s, name, description, version), ensure_ascii=False, indent=1)
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(data)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


# --- reading: never trusting the file -------------------------------------------------------------------
MESSAGES = {"damaged": "isn't an Inkline template, or it's damaged"}
DAMAGED = MESSAGES["damaged"]


def _bad(key):
    return TemplateError("has a setting this Inkline can't use ({setting})", setting=key)


def _value(k, v, types, choices):
    """v, if it's exactly what setting k may be; else TemplateError."""
    kind = types[k]
    if kind is bool:
        ok = isinstance(v, bool)
    elif kind is int:
        ok = isinstance(v, int) and not isinstance(v, bool)
    elif kind is float:
        ok = isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
    else:
        ok = isinstance(v, str) and len(v) <= LENGTHS.get(k, MAX_TEXT)
    if not ok:
        raise _bad(k)
    if k in RANGES and not RANGES[k][0] <= v <= RANGES[k][1]:
        raise _bad(k)
    if k in choices and v not in choices[k]:
        if k == "gen":
            raise TemplateError("uses a pattern this Inkline doesn't have ({pattern}). Update Inkline to import it",
                                pattern=v)
        raise _bad(k)
    return float(v) if kind is float else v


def _page(p, types, choices, where="page_list"):
    if not isinstance(p, dict):
        raise _bad(where)
    out = {}
    for k, v in p.items():
        if k in PAGE_KEYS and k not in PERSONAL_KEYS:
            out[k] = _value(k, v, types, choices)
        elif k in PAGE_ONLY:
            if not isinstance(v, bool):
                raise _bad(where)
            out[k] = v
        elif k == "layout" and where == "page_list":
            out[k] = _layout(v, types, choices)
    return out


def _real(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _layout(v, types, choices):
    """A page arranged by hand, every item exactly as it may be (arrange.clean_item's rules); else TemplateError."""
    if not isinstance(v, list) or len(v) > MAX_ITEMS:
        raise _bad("layout")
    out = []
    for it in v:
        if not isinstance(it, dict) or it.get("kind") not in ITEM_KINDS or it.get("kind") == "image":
            raise _bad("layout")   # (a template never holds the teacher's own pictures)
        box = it.get("box")
        if not isinstance(box, list) or len(box) != 4 or not all(_real(n) for n in box):
            raise _bad("layout")
        x, y, w, h = box
        if not (MIN_SIZE - 1e-9 <= w <= 1 and MIN_SIZE - 1e-9 <= h <= 1 and 0 <= x <= 1 - w + 1e-6 and 0 <= y <= 1 - h + 1e-6):
            raise _bad("layout")
        item = {"kind": it["kind"], "box": [float(n) for n in box]}
        if it["kind"] == "design":
            item.update(_page({k: val for k, val in it.items() if k not in ("kind", "box", "n")}, types, choices, "layout"))
            n = it.get("n", 0)
            if isinstance(n, bool) or not isinstance(n, int) or not 0 <= n <= MAX_SLOT:
                raise _bad("layout")
            item["n"] = n
        elif it["kind"] == "text":
            text, size, align, bold = it.get("text", ""), it.get("size", 16), it.get("align", "start"), it.get("bold", False)
            if not isinstance(text, str) or len(text) > MAX_TEXT or isinstance(size, bool) or not isinstance(size, int) \
                    or not TEXT_SIZES[0] <= size <= TEXT_SIZES[1] or align not in ALIGNS or not isinstance(bold, bool):
                raise _bad("layout")
            item.update(text=text, size=size, align=align, bold=bold)
        elif it["kind"] == "picture":
            if it.get("picture") not in PICTURES:
                raise _bad("layout")
            item["picture"] = it["picture"]
        out.append(item)
    return out


def check_settings(d):
    """A template's settings, each checked: {setting: value}. Unknown keys are skipped; what a template never holds
    (paper, names, the test page) is skipped too, even if a file has it."""
    if not isinstance(d, dict) or len(d) > 1000:
        raise TemplateError(DAMAGED)
    types, choices = _types(), _choices()
    out = {}
    for k, v in d.items():
        if not isinstance(k, str) or k in LEFT_OUT:
            continue
        if k == "layout":
            out[k] = _layout(v, types, choices)
        elif k == "page_list":
            if not isinstance(v, list) or len(v) > MAX_PAGES:
                raise _bad(k)
            out[k] = [_page(p, types, choices) for p in v]
        elif k == "page_seeds":
            if not isinstance(v, dict) or len(v) > MAX_PAGES + 1:
                raise _bad(k)
            seeds = {}
            for pk, seed in v.items():
                if not (pk == "cover" or (pk.isdigit() and len(pk) <= 3)) or isinstance(seed, bool) \
                        or not isinstance(seed, int) or not RANGES["seed"][0] <= seed <= RANGES["seed"][1]:
                    raise _bad(k)
                seeds[pk] = seed
            out[k] = seeds
        elif k == "engine":   # a newer engine than this Inkline's: its newest (see above)
            if isinstance(v, bool) or not isinstance(v, int) or v < 1:
                raise _bad(k)
            out[k] = min(v, engine.CURRENT)
        elif k in types:
            out[k] = _value(k, v, types, choices)
    return out


def from_json(data, fallback_name=""):
    try:
        return _from_json(data, fallback_name)
    except TemplateError:
        raise
    except Exception:   # anything else odd: it's damaged
        raise TemplateError(DAMAGED) from None


def _from_json(data, fallback_name):
    if not isinstance(data, dict) or data.get("app") != "Inkline":
        raise TemplateError("isn't an Inkline template")
    if data.get("kind") != "template":
        if "kind" not in data and "settings" in data:
            raise TemplateError("is a project, not a template. Open it with File → Open project")
        raise TemplateError("isn't an Inkline template")
    fmt = data.get("format")
    if isinstance(fmt, bool) or not isinstance(fmt, int) or fmt < 1:
        raise TemplateError(DAMAGED)
    if fmt > FORMAT:
        version = data.get("version")
        version = clean_text(version, 20) if isinstance(version, str) else ""
        if version:
            raise TemplateError("was made by a newer Inkline ({version}). Update Inkline to import it", version=version)
        raise TemplateError("was made by a newer Inkline. Update Inkline to import it")
    name, description = data.get("name", ""), data.get("description", "")
    if not isinstance(name, str) or not isinstance(description, str):
        raise TemplateError(DAMAGED)
    if "settings" not in data:
        raise TemplateError(DAMAGED)
    settings = check_settings(data["settings"])
    settings.setdefault("engine", engine.LEGACY)   # saved before Inkline 7.0: its puzzles as they were then
    name = clean_text(name, MAX_NAME) or clean_text(fallback_name, MAX_NAME)
    return Template(name, clean_text(description, MAX_DESCRIPTION), settings)


def load(path):
    """The template in a file. Raises TemplateError with a reason fit to show (OSError if it can't be opened)."""
    with open(path, "rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise TemplateError("is too big to be a template")
    return loads(raw, title(path))


def _no_constant(name):
    raise ValueError(name)   # NaN and Infinity aren't JSON


def loads(raw, fallback_name=""):
    if len(raw) > MAX_BYTES:
        raise TemplateError("is too big to be a template")
    try:
        data = json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw, parse_constant=_no_constant)
    except (ValueError, RecursionError, UnicodeDecodeError):
        raise TemplateError(DAMAGED) from None
    return from_json(data, fallback_name)


def title(path):
    name = os.path.basename(path)
    return name[:-len(EXT) - 1] if name.lower().endswith("." + EXT) else name


def apply(current, t):
    """The settings with a template's on top: the paper, the names typed and anything the template doesn't hold
    stay as they were; a booklet's own pages are the template's (none for a single design)."""
    merged = {**current.to_dict(), "page_list": [], "layout": [], **t.settings, "testpage": False}
    return Settings.from_dict(merged)
