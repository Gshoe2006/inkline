"""Class sets: several copies of a page or a booklet, each with its own designs and, if names are given, a
name on each. Print and Save PDF (jobs.py) and the preview (render.py) build each copy the same way here.
"""

import re
from dataclasses import dataclass, field, replace

from inkengine import ages
from inkengine.i18n import tr
from inkengine.listsep import COMMAS, SEMICOLONS
from inkengine.page import has_answer
from inkengine.patterns import WRITES_NAME

MAX_COPIES = 100


def copy_seed(seed, i):
    """The design of copy i (0 is the design shown): a fixed step from it, so the same set prints again alike."""
    return seed if i == 0 else (seed + i * 104729) & 0xFFFFFFFF


LEVELS = ("4-6", "7-9", "10+")   # a child's own level (ages.AGES, without "any"): "" is the page's own


def level_settings(s, level):
    """The settings a child's copy at an age level draws with: each pattern's complexity for that age (ages.COMPLEXITY:
    the page's, and every page of a booklet built page by page), and nothing else, so a copy at another level is the
    same page made easier or harder, never another kind of page. "" (or a pattern with no complexity for ages): s."""
    if level not in LEVELS:
        return s
    c = ages.COMPLEXITY.get(s.gen, {}).get(level, s.complexity)
    pages = [{**p, "complexity": ages.COMPLEXITY[p["gen"]][level]} if p.get("gen") in ages.COMPLEXITY else p
             for p in (s.page_list or [])]
    if c == s.complexity and pages == list(s.page_list or []):
        return s
    return replace(s, complexity=c, page_list=pages)


def copy_settings(s, i, vary, level=""):
    """The settings copy i draws with: with vary, every seed (the page's, a booklet's own pages', its swapped
    pages') stepped to copy i's; copy 0, or alike copies, as shown. level: the child's own age level, if any
    (level_settings)."""
    s = level_settings(s, level)
    if not vary or i == 0:
        return s
    pages = [{**p, "seed": copy_seed(int(p.get("seed", s.seed)) & 0xFFFFFFFF, i)} for p in (s.page_list or [])]
    swapped = {k: copy_seed(int(v) & 0xFFFFFFFF, i) for k, v in (s.page_seeds or {}).items()}
    return replace(s, seed=copy_seed(s.seed, i), page_list=pages, page_seeds=swapped)


def copies_vary(s):
    """(whether copies of this single page can each have their own design, a note when some of them repeat or
    none can differ, or "")."""
    if s.mode != "make":
        return False, ""
    if s.gen == "name" and s.name_bg == "none":
        return False, "A name page with nothing underneath has no design to change, so its copies are alike."
    if s.gen == "dots":
        return True, "Dot-to-dot has only a handful of pictures, so some copies repeat."
    if s.gen == "nonogram" and s.complexity <= 1:
        return True, "The smallest nonograms sometimes repeat: raise Complexity for more variety."
    return True, ""


DIFFERENT_EVERY_COPY = {"bingo"}   # patterns whose copies are no use alike: bingo cards


def always_vary(s):
    """Whether copies get their own designs whatever "each its own design" says: bingo, where alike cards would
    all win at once."""
    if s.mode != "make":
        return False
    gens = {s.gen} | {p.get("gen") for p in (s.page_list or [])} if s.booklet else {s.gen}
    from inkengine.page import sheet_gens
    return bool((gens | set(sheet_gens(s))) & DIFFERENT_EVERY_COPY)


def copies_have_answers(s):
    """Whether copies of this single page can have answer pages: a puzzle (or colour by number) made up, or a
    sheet of several designs with one among them."""
    from inkengine.page import sheet_gens
    return s.mode == "make" and any(has_answer(gen, s) for gen in sheet_gens(s))


def writes_names(s):
    """Whether a single page's design writes each child's name itself, on its own line (a sticker chart, a
    certificate), so a class set's names reach it without the page's Name line. A booklet's other pages still need
    the Name line, so a booklet always does."""
    return s.mode == "make" and not s.booklet and not s.poster and not s.testpage and s.gen in WRITES_NAME


def takes_names(s):
    """Whether a class set's names go on the copies: on the Name line, or on the design's own name line."""
    return bool(s.name_line) or writes_names(s)


# a level typed after a name, in brackets: "Ava (4-6)", "Ben (7–9)", "Cara [10+]"
_LEVEL = re.compile(r"^(.*?)\s*[(\[]\s*(4\s*[-–]\s*6|7\s*[-–]\s*9|10\s*\+)\s*[)\]]$")


def split_level(entry):
    """(the name, its level or "") for one name as typed: "Ava (4-6)" is ("Ava", "4-6")."""
    m = _LEVEL.match(entry.strip())
    if not m or not m.group(1).strip():
        return entry.strip(), ""
    return m.group(1).strip(), re.sub(r"\s+", "", m.group(2)).replace("–", "-")


def parse_class(text, limit=MAX_COPIES):
    """The children typed for a class set (separated by commas, semicolons or new lines, of
    any width: 小明，小红、小华), each with the level after
    their name if one is given ("Ava (4-6), Ben, Cara (10+)"): [(name, level or "")], at most limit."""
    rows = [split_level(n) for n in re.split(rf"[{COMMAS}{SEMICOLONS}\n]", text or "") if n.strip()]
    rows = [(n, lv) for n, lv in rows if n]
    return rows[:limit] if limit else rows


def parse_names(text, limit=MAX_COPIES):
    """The names typed for a class set (separated by commas, semicolons or new lines), at most limit; a level after a
    name isn't part of it."""
    return [n for n, _lv in parse_class(text, limit)]


def class_text(rows):
    """The Names field's text for [(name, level)]: "Ava (4-6), Ben, Cara (10+)"."""
    return ", ".join(f"{n} ({lv})" if lv in LEVELS else n for n, lv in rows if n.strip())


def level_name(level):
    """A level as the copy pager and answer pages call it: "Ages 4–6"; "" for none."""
    return tr(ages.AGES[level]) if level in LEVELS else ""


def copy_labels(names):
    """What each named copy's answer is called: its name, or with the copy's number when a name repeats."""
    return [n if names.count(n) == 1 else f"{n} (copy {i + 1})" for i, n in enumerate(names)]


def named_pages(pages, name):
    """A booklet's pages for one child: the name on the cover and on every page's Name line, and the answer
    pages headed with it."""
    if not name:
        return pages
    out = []
    for p in pages:
        if p.kind == "answers":
            out.append(replace(p, title=f"{p.title} · {name}"))
        elif p.kind in ("cover", "design"):
            out.append(replace(p, filled_name=name))
        else:
            out.append(p)
    return out


@dataclass
class ClassSet:
    """Copies as the Paper section sets them up: how many, a new design on each, answer pages (single pages;
    a booklet has its own), and names (one copy each, written on the Name line)."""
    count: int = 1
    vary: bool = True
    answers: bool = False
    names: list = field(default_factory=list)
    answer_book: bool = False   # booklets: their answers in one teacher's book, after them all
    levels: list = field(default_factory=list)   # each name's own age level (LEVELS), or "" for the page's

    @property
    def active(self):
        return self.count > 1 or bool(self.names)

    def level(self, i):
        """Copy i's own age level, or "" for the page's."""
        return self.levels[i] if i < len(self.levels) and self.levels[i] in LEVELS else ""

    def label(self, i):
        """What the preview's copy pager says: "Copy 2 of 25 · Ana", with the child's own level if it has one
        ("Copy 1 of 25 · Ava · Ages 4–6")."""
        text = tr("Copy {i} of {n}").format(i=i + 1, n=self.count)
        if self.names and i < len(self.names):
            text = f"{text} · {self.names[i]}"
        return f"{text} · {level_name(self.level(i))}" if self.level(i) else text


# --- saved class lists (class-lists.json in the settings folder) ---------------------------------------------------
# Version 1 was {"lists": {name: "Ana, Ben, Cara"}}. Version 2 keeps that as it was, names only, so an older Inkline
# still reads every list, and adds each list's levels beside it: {"version": 2, "lists": {...}, "levels": {name:
# ["4-6", "", "10+"]}} (only lists with a level). An older Inkline that saves writes {"lists": ...} alone, so the
# levels never outlive the names they belong to.
CLASS_LISTS_VERSION = 2
MAX_CLASS_LISTS = 200


def read_class_lists(data):
    """{list name: the Names field's text, levels and all} from class-lists.json's object (either version); anything
    out of place is left out."""
    lists = data.get("lists") if isinstance(data, dict) else None
    levels = data.get("levels") if isinstance(data, dict) and isinstance(data.get("levels"), dict) else {}
    out = {}
    for name, text in (lists.items() if isinstance(lists, dict) else []):
        if not isinstance(name, str) or not isinstance(text, str) or len(out) >= MAX_CLASS_LISTS:
            continue
        rows = parse_class(text[:4000], None)
        kept = levels.get(name)
        if isinstance(kept, list) and len(kept) == len(rows):   # levels for other names than these aren't theirs
            rows = [(n, lv if lv in LEVELS else "") for (n, _old), lv in zip(rows, kept)]
        out[name] = class_text(rows) if any(lv for _n, lv in rows) else text[:4000]
    return out


def class_lists_json(lists):
    """class-lists.json's object for {list name: the Names field's text}."""
    plain, levels = {}, {}
    for name, text in lists.items():
        rows = parse_class(text, None)
        if any(lv for _n, lv in rows):
            plain[name] = ", ".join(n for n, _lv in rows)
            levels[name] = [lv for _n, lv in rows]
        else:
            plain[name] = text
    return {"version": CLASS_LISTS_VERSION, "lists": plain, **({"levels": levels} if levels else {})}


def has_levels(text):
    """Whether any name in a class set's text has its own level."""
    return any(lv for _n, lv in parse_class(text, None))
