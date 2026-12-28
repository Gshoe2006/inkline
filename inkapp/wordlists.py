"""My word lists: named lists of words, saved once and put into any pattern that takes words (a word search's own
words, a spelling list, bingo words, a crossword's words and clues...). A list is words, each with a clue if it has
one (a crossword's clue, or a memory card's pair).

They're kept in the settings folder as word-lists.json, as saved class lists and presets are:

    {"version": 1, "lists": {"Week 3 spelling": [{"word": "because"}, {"word": "cat", "clue": "Says miaow"}]}}

and a list can go to another teacher as a small file (.inklinewords), JSON too:

    {"app": "Inkline", "kind": "words", "format": 1, "version": "7.0.0", "name": "Week 3 spelling",
     "words": [{"word": "because"}, {"word": "cat", "clue": "Says miaow"}]}

Both are read as untrusted input: at most MAX_BYTES, JSON only, every word and clue cleaned as the text fields clean
what's typed (no control or direction-changing characters, spaces as one) and cut to the fields' lengths; a file
that isn't a word list is refused with a reason. Nothing is ever sent anywhere.
"""

import json
import os
import re
from dataclasses import dataclass, field

from inkengine.listsep import COLONS, COMMAS, SEMICOLON_TO_COMMA, SEMICOLONS, partition_colon

from .template import clean_text

EXT = "inklinewords"
FILTER = "Inkline word lists (*.inklinewords)"
FILE = "word-lists.json"
VERSION = 1              # word-lists.json's
FORMAT = 1               # an .inklinewords file's: bumped only if an older Inkline would read a newer file wrongly
MAX_BYTES = 256 * 1024   # a full list with long clues is about 40 KB
MAX_NAME = 40            # as a saved class list's name
MAX_WORD = 40            # a word (or a short phrase: "ice cream")
MAX_CLUE = 120           # a crossword clue, or a memory card's pair
MAX_WORDS = 200          # more than any pattern uses
MAX_LISTS = 200

# the settings that take words, and how each writes a list: "words" (separated by commas), "lines" (separated by
# semicolons, so a sentence with commas stays whole) or "clues" (word: clue; word: clue)
FIELDS = {"ws_words": "words", "pack_words": "words", "bingo_words": "words", "trace_text": "words",
          "blanks_text": "lines", "cross_words": "clues", "vocab_words": "clues", "memory_words": "clues"}
# how each setting's own text splits into words, as its pattern reads it
# (commas and semicolons of any width: ，、، and ；؛ too)
_WORDS, _LINES = rf"[\s{COMMAS}{SEMICOLONS}]+", rf"[{SEMICOLONS}\n]+"
_SPLIT = {"ws_words": _WORDS, "pack_words": _WORDS, "bingo_words": rf"[\n{COMMAS}{SEMICOLONS}]+",
          "trace_text": rf"[{COMMAS}{SEMICOLONS}\n]+", "blanks_text": _LINES, "cross_words": _LINES, "vocab_words": _LINES,
          "memory_words": _LINES}


class WordListError(Exception):
    """A word list file that can't be imported: the message (in English, for tr) says why, after "it"."""

    def __init__(self, message, **values):
        super().__init__(message)
        self.values = values

    def text(self):
        from inkengine.i18n import tr
        return tr(str(self)).format(**self.values)


@dataclass
class WordList:
    name: str
    words: list = field(default_factory=list)   # [(word, clue)], clue "" when it has none

    @property
    def has_clues(self):
        return any(c for _w, c in self.words)


def clean_word(text):
    """A word as a list keeps it: one line, no separators a field would split it at (, ; : of any width), at most
    MAX_WORD."""
    return clean_text(re.sub(rf"[{COMMAS}{SEMICOLONS}{COLONS}]", " ", text or ""), MAX_WORD)


def clean_clue(text):
    """A clue as a list keeps it: one line, no ; of any width (it would end the entry in a field: it's a comma), at most
    MAX_CLUE."""
    return clean_text((text or "").translate(SEMICOLON_TO_COMMA), MAX_CLUE)


def clean_name(text):
    return clean_text(text or "", MAX_NAME)


def clean_words(pairs):
    """[(word, clue)] cleaned, without empty words or repeats (the first kept), at most MAX_WORDS."""
    out, seen = [], set()
    for w, c in pairs:
        w = clean_word(w)
        if w and w.lower() not in seen:
            seen.add(w.lower())
            out.append((w, clean_clue(c)))
    return out[:MAX_WORDS]


# --- between a list and a field's text ------------------------------------------------------------------------
def words_from_text(text, key=None):
    """A list's words from text: a field's (as key's pattern splits it), or from the manager's box (one on each line,
    or separated by ; or commas, each with its clue after a colon; of any width: 猫：喵喵叫；狗：汪汪叫)."""
    if key in _SPLIT and FIELDS[key] != "clues":
        return clean_words((w, "") for w in re.split(_SPLIT[key], text or ""))
    parts = re.split(_LINES, text or "") if key else re.split(rf"\n+|[{SEMICOLONS}]", text or "")
    out = []
    for part in parts:
        word, colon, clue = partition_colon(part)
        if not colon and not key:   # the manager's box: "cat, dog, sun" on a line is three words
            out += [(w, "") for w in re.split(f"[{COMMAS}]", word)]
        else:
            out.append((word, clue))
    return clean_words(out)


def text_for(words, key, most=None):
    """(the text for key's field, how many words were left out to fit most characters): words separated as its
    pattern reads them, each with its clue where the field takes clues."""
    style = FIELDS.get(key, "words")
    sep = ", " if style == "words" else "; "
    pieces = [f"{w}: {c}" if style == "clues" and c else w for w, c in words]
    out, used = "", 0
    for p in pieces:
        nxt = p if not out else out + sep + p
        if most is not None and len(nxt) > most:
            break
        out, used = nxt, used + 1
    return out, len(pieces) - used


def box_text(words):
    """The manager's box for a list: one word on each line, with its clue after a colon."""
    return "\n".join(f"{w}: {c}" if c else w for w, c in words)


# --- word-lists.json --------------------------------------------------------------------------------------------
def _entries(v):
    if not isinstance(v, list):
        return None
    pairs = []
    for e in v[:MAX_WORDS * 2]:
        if isinstance(e, str):
            pairs.append((e, ""))
        elif isinstance(e, dict) and isinstance(e.get("word"), str):
            clue = e.get("clue", "")
            pairs.append((e["word"], clue if isinstance(clue, str) else ""))
    return clean_words(pairs)


def read_store(data):
    """{name: [(word, clue)]} from word-lists.json's object; anything out of place is left out."""
    lists = data.get("lists") if isinstance(data, dict) else None
    out = {}
    for name, v in (lists.items() if isinstance(lists, dict) else []):
        name = clean_name(name) if isinstance(name, str) else ""
        words = _entries(v)
        if name and words and name not in out and len(out) < MAX_LISTS:
            out[name] = words
    return out


def _json_words(words):
    return [{"word": w, **({"clue": c} if c else {})} for w, c in words]


def store_json(lists):
    """word-lists.json's object for {name: [(word, clue)]}."""
    return {"version": VERSION, "lists": {n: _json_words(ws) for n, ws in lists.items()}}


# --- .inklinewords files ---------------------------------------------------------------------------------------
def to_json(wl, version="dev"):
    return {"app": "Inkline", "kind": "words", "format": FORMAT, "version": version, "name": clean_name(wl.name),
            "words": _json_words(clean_words(wl.words))}


def save(path, wl, version="dev"):
    """Write a word list file (atomically). Raises OSError."""
    data = json.dumps(to_json(wl, version), ensure_ascii=False, indent=1)
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(data)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


MESSAGES = {"damaged": "isn't an Inkline word list, or it's damaged"}
DAMAGED = MESSAGES["damaged"]


def _no_constant(name):
    raise ValueError(name)   # NaN and Infinity aren't JSON


def loads(raw, fallback_name=""):
    if len(raw) > MAX_BYTES:
        raise WordListError("is too big to be a word list")
    try:
        data = json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw, parse_constant=_no_constant)
    except (ValueError, RecursionError, UnicodeDecodeError):
        raise WordListError(DAMAGED) from None
    try:
        return _from_json(data, fallback_name)
    except WordListError:
        raise
    except Exception:   # anything else odd: it's damaged
        raise WordListError(DAMAGED) from None


def _from_json(data, fallback_name):
    if not isinstance(data, dict) or data.get("app") != "Inkline" or data.get("kind") != "words":
        raise WordListError("isn't an Inkline word list")
    fmt = data.get("format")
    if isinstance(fmt, bool) or not isinstance(fmt, int) or fmt < 1:
        raise WordListError(DAMAGED)
    if fmt > FORMAT:
        raise WordListError("was made by a newer Inkline. Update Inkline to import it")
    name = data.get("name", "")
    words = _entries(data.get("words"))
    if not isinstance(name, str) or words is None:
        raise WordListError(DAMAGED)
    if not words:
        raise WordListError("has no words in it")
    return WordList(clean_name(name) or clean_name(fallback_name), words)


def load(path):
    """The word list in a file. Raises WordListError with a reason fit to show (OSError if it can't be opened)."""
    with open(path, "rb") as f:
        raw = f.read(MAX_BYTES + 1)
    return loads(raw, title(path))


def title(path):
    name = os.path.basename(path)
    return name[:-len(EXT) - 1] if name.lower().endswith("." + EXT) else name


def free_name(name, taken):
    """name, or "name (2)", "name (3)"... when a list is already called that."""
    if name not in taken:
        return name
    n = 2
    while f"{name[:MAX_NAME - 5]} ({n})" in taken:
        n += 1
    return f"{name[:MAX_NAME - 5]} ({n})"
