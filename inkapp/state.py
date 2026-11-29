"""What's being made: the settings, the photos, which page is shown, and the built-in presets."""

import random
from dataclasses import dataclass, field, replace

from inkengine.page import PAGE_KEYS, Settings

# 2.x's built-in presets, in its order and words (its keys; Settings.from_dict reads them).
BUILTIN_PRESETS = {
    "Colouring page, bold lines": {"mode": "make", "gen": "mandala", "complexity": 5, "weight": 7, "frame": False, "cbn": False, "booklet": False, "poster": False},
    "Classroom maze worksheet": {"mode": "make", "gen": "maze", "mazeShape": "rect", "complexity": 4, "weight": 4, "title": "Maze time", "nameLine": True, "booklet": False, "poster": False},
    "Maze booklet with answers": {"mode": "make", "gen": "maze", "mazeShape": "rect", "booklet": True, "pages": 10, "ramp": True, "mix": False, "cover": True, "pageNums": True, "key": True, "poster": False},
    "Name colouring page": {"mode": "make", "gen": "name", "nameBg": "flow", "complexity": 3, "weight": 5, "frame": False, "cbn": False, "booklet": False, "poster": False},
    "Word search booklet with answers": {"mode": "make", "gen": "words", "wsTheme": "animals", "booklet": True, "pages": 8, "ramp": True, "mix": False, "cover": True, "pageNums": True, "key": True, "poster": False, "weight": 3},
    "Sudoku booklet with answers": {"mode": "make", "gen": "sudoku", "booklet": True, "pages": 10, "ramp": True, "mix": False, "cover": True, "pageNums": True, "key": True, "poster": False},
    "Name maze": {"mode": "make", "gen": "maze", "mazeShape": "word", "mazeWord": "Maya", "complexity": 4, "weight": 4, "booklet": False, "poster": False},
    "Nonogram booklet with answers": {"mode": "make", "gen": "nonogram", "booklet": True, "pages": 8, "ramp": True, "mix": False, "cover": True, "pageNums": True, "key": True, "poster": False},
    "Dot-to-dot booklet with answers": {"mode": "make", "gen": "dots", "booklet": True, "pages": 8, "ramp": True, "mix": False, "cover": True, "pageNums": True, "key": True, "poster": False, "weight": 4},
    "Spot the difference booklet with answers": {"mode": "make", "gen": "spot", "spotBase": "mandala", "booklet": True, "pages": 8, "ramp": True, "mix": False, "cover": True, "pageNums": True, "key": True, "poster": False},
    "Logic puzzle booklet with answers": {"mode": "make", "gen": "logic", "booklet": True, "pages": 8, "ramp": True, "mix": False, "cover": True, "pageNums": True, "key": True, "poster": False},
    "Times-table speed test with a progress chart": {"mode": "make", "gen": "speed", "speedCount": 50, "speedTables": "", "speedOrder": "mixed", "speedOp": "times", "speedChart": True, "booklet": False, "poster": False, "sheet": "one"},
    "Memory cards with card backs": {"mode": "make", "gen": "memory", "memoryKind": "pictures", "memoryBacks": True, "complexity": 5, "weight": 4, "frame": False, "booklet": False, "poster": False, "sheet": "one"},
    "Battleships for two players": {"mode": "make", "gen": "coords", "coordKind": "battle", "complexity": 5, "weight": 4, "frame": False, "booklet": False, "poster": False, "sheet": "one"},
    "Kakuro booklet with answers": {"mode": "make", "gen": "kakuro", "booklet": True, "pages": 8, "ramp": True, "mix": False, "cover": True, "pageNums": True, "key": True, "poster": False},
    # a week of worksheets for the age chosen (pack.week builds its pages when it's applied)
    "Worksheet pack: a week, with answers": {"pack": True},
    "Newspaper halftone photo": {"mode": "convert", "style": "halftone", "dot": 3, "contrast": 120, "brightness": 0, "invert": False},
    "Engraved photo": {"mode": "convert", "style": "engrave", "dot": 2, "contrast": 110, "brightness": 0, "invert": False},
    "Colour-by-number mandala": {"mode": "make", "gen": "mandala", "cbn": True, "cbnColours": 6, "complexity": 3, "weight": 5, "frame": False, "booklet": False, "poster": False},
    "Colour-by-number photo": {"mode": "convert", "style": "cbn", "pcbnColours": 8, "threshold": 128, "contrast": 110, "brightness": 0},
    "Calendar for next month": {"mode": "make", "gen": "calendar", "calKind": "month", "calMonth": 0, "calArt": "mandala", "complexity": 4, "weight": 4, "booklet": False, "poster": False, "sheet": "one"},
    "Photo dot-to-dot": {"mode": "convert", "style": "dots", "pdotsN": 60, "pdotsAnswer": False, "threshold": 128, "contrast": 110, "brightness": 0, "invert": False},
    "Photo nonogram": {"mode": "convert", "style": "nono", "pnonoSize": 15, "pnonoAnswer": False, "threshold": 128, "contrast": 110, "brightness": 0, "invert": False},
    "Stippled photo": {"mode": "convert", "style": "stipple", "dot": 2, "contrast": 110, "brightness": 0, "invert": False},
    "Photo colouring page": {"mode": "convert", "style": "line", "threshold": 128, "dot": 2, "invert": False},
    "Wall poster 3 × 3": {"poster": True, "booklet": False, "grid": "3x3", "overlap": "0.25"},
    "Start fresh (defaults)": {},   # every setting back to its default (filled in below)
}
FIRST_PATTERN = "mandala"   # 2.x opened on the first pattern in its list (the engine's own default is maze)

# Settings that belong to the photo being cropped or the page being viewed, not to a preset. The puzzle engine goes with
# the design number (inkengine/engine.py): a preset holds neither, so applying one keeps the puzzles' engine.
NOT_IN_PRESETS = {"seed", "page_seeds", "testpage", "engine"}
BUILTIN_PRESETS["Start fresh (defaults)"] = {k: v for k, v in Settings(gen=FIRST_PATTERN).to_dict().items()
                                            if k not in NOT_IN_PRESETS}


def new_seed():
    return random.randrange(10 ** 9)


@dataclass
class State:
    settings: Settings = field(default_factory=lambda: Settings(seed=new_seed(), gen=FIRST_PATTERN))
    photos: list = field(default_factory=list)   # photo.Photo, each with its own crop
    sel: int = 0                                  # the photo being cropped
    page: int = 0                                 # the booklet / photo book page (or folded side) shown
    book_sel: int = 0                             # the booklet page being edited, when it's built page by page
    copy: int = 0                                 # a class set: the copy the preview shows
    layout_sel: int = -1                          # a page arranged by hand: the box selected on the preview
    design_sel: int = 0                           # ... and the design Create's controls change (the last one selected)
    class_set: object = None                      # the Paper section's class set (classset.ClassSet), for the preview

    @property
    def photo(self):
        return self.photos[self.sel] if 0 <= self.sel < len(self.photos) else None

    def apply_preset(self, preset):
        """The settings with a preset's values on top (2.x's keys or 3.0's)."""
        merged = {**self.settings.to_dict(), **{k: v for k, v in Settings.from_dict(preset).to_dict().items()
                                                 if _named(preset, k)}}
        if not _named(preset, "page_list"):   # a preset starts a quick booklet: pages, ramp and mix apply again
            merged["page_list"] = []
        self.settings = Settings.from_dict(merged)
        self.page = 0
        self.book_sel = 0

    def preset_values(self):
        return {k: v for k, v in self.settings.to_dict().items() if k not in NOT_IN_PRESETS}

    def update(self, **changes):
        self.settings = replace(self.settings, **changes)

    # --- a booklet built page by page --------------------------------------------------------------------
    # The Design section edits the selected page: its settings are copied into the top-level ones (the
    # controls show those), and a change to one is written back into that page. The list itself is never
    # changed in place, so an undo step's settings keep the list as it was.
    @property
    def listing(self):
        """Whether the booklet built page by page is what's being made (it's kept, unused, while it isn't)."""
        s = self.settings
        return bool(s.page_list) and s.booklet and s.mode == "make" and not s.poster

    def mirror(self):
        """Show the selected page's settings in the top-level ones (its seed stays its own: the cover art uses
        the booklet's); on a page arranged by hand, the settings of the design being changed."""
        pl = self.settings.page_list
        if self.listing:
            self.book_sel = max(0, min(self.book_sel, len(pl) - 1))
            p = pl[self.book_sel]
            self.update(**{k: p[k] for k in PAGE_KEYS if k in p and k != "seed"})
        item = self.design_item
        if item is not None:
            self.update(**{k: item[k] for k in PAGE_KEYS if k in item and k != "seed"})

    # --- a page arranged by hand (inkengine.arrange) -----------------------------------------------------
    # Its boxes are the single page's layout, or the booklet page being edited's. Create's controls change one design
    # on it (design_sel), copied into the top-level settings as a booklet page's are.
    @property
    def arranging(self):
        return arranging(self.settings, self.book_sel)

    @property
    def layout(self):
        """The boxes of the page being arranged ([] when none is)."""
        return page_layout(self.settings, self.book_sel)

    def set_layout(self, items):
        """Change the page being arranged (a new list, never changed in place)."""
        items = list(items)
        if self.listing:
            self.write_page(layout=items)
        else:
            self.update(layout=items)
        self.layout_sel = min(self.layout_sel, len(items) - 1)

    @property
    def design_item(self):
        """The design Create's controls change on the page being arranged, or None."""
        items = self.layout
        designs = [k for k, it in enumerate(items) if it.get("kind") == "design"]
        if not designs:
            return None
        if self.design_sel not in designs:
            self.design_sel = designs[0]
        return items[self.design_sel]

    def write_item(self, k, **changes):
        items = list(self.layout)
        items[k] = {**items[k], **changes}
        self.set_layout(items)

    def write_page(self, **changes):
        """Change the selected page (a new list with a new copy of that page)."""
        pl = list(self.settings.page_list)
        pl[self.book_sel] = {**pl[self.book_sel], **changes}
        self.update(page_list=pl)

    @property
    def book_page(self):
        pl = self.settings.page_list
        return pl[self.book_sel] if self.listing and 0 <= self.book_sel < len(pl) else None


def _named(preset, key):
    """Whether a preset (2.x's camelCase or 3.0's snake_case keys) sets this setting."""
    import re
    return any(re.sub(r"(?<!^)([A-Z])", r"_\1", k).lower() == key for k in preset)


def page_layout(s, book_sel=0):
    """The boxes of the page arranged by hand that Create shows: the single page's, or with a booklet built page by
    page, the page being edited's; [] when it isn't arranged by hand."""
    if s.mode != "make" or s.poster:
        return []
    if s.booklet:
        pl = s.page_list
        if pl and 0 <= book_sel < len(pl):
            return pl[book_sel].get("layout") or []
        return []
    return s.layout if s.sheet == "free" else []


def arranging(s, book_sel=0):
    return bool(page_layout(s, book_sel))
