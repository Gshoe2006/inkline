"""Starter templates: ready-made .inklinetemplate files that ship with Inkline (File → Starter templates…).

Each is an ordinary template in inkapp/templates/, made by packaging/make_starter_templates.py with the real export
code, and read with template.load as any other template is. Its file keeps the English name and description; the
window shows them through tr(), from STARTER_NAMES and STARTER_DESCRIPTIONS below (so they're in every catalog).
Word lists come from the language's own themes, never typed words, so a starter suits whichever language is chosen.
"""

import os

from inkengine.i18n import tr

from . import template

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")

# in the order the dialog shows them: the file's name (without .inklinetemplate), then its name and description
ORDER = ["spelling-week", "puzzle-booklet", "maths-practice", "sticker-charts", "calendar-to-colour", "handwriting",
         "reading-pack", "colouring-booklet", "logic-and-codes", "early-maths", "number-puzzles"]
STARTER_NAMES = {
    "spelling-week": "Spelling week",
    "puzzle-booklet": "Puzzle booklet",
    "maths-practice": "Maths practice pack",
    "sticker-charts": "Sticker charts for a class",
    "calendar-to-colour": "Calendar to colour",
    "handwriting": "Handwriting practice",
    "reading-pack": "Reading comprehension pack",
    "colouring-booklet": "Rainy-day colouring booklet",
    "logic-and-codes": "Logic and code-breaking",
    "early-maths": "Early maths with pictures",
    "number-puzzles": "Number puzzles",
}
STARTER_DESCRIPTIONS = {
    "spelling-week": "Five days of sight-word practice, ending with a spelling test.",
    "puzzle-booklet": "Mazes, sudoku, word searches and more, with answer pages.",
    "maths-practice": "Sums, times tables, clocks and fractions, with answers.",
    "sticker-charts": "A sticker chart for each child: add their names in Copies and names.",
    "calendar-to-colour": "A year of months from next month, each with a mandala to colour.",
    "handwriting": "Capital and small letters, numbers, words and joined-up writing.",
    "reading-pack": "Short stories with questions, then pictures to draw.",
    "colouring-booklet": "Mandalas, woven tiles, flow lines and colour by number.",
    "logic-and-codes": "Logic grids, secret codes and word ladders, with answers.",
    "early-maths": "Ten frames, number bonds, counting and dot-to-dot.",
    "number-puzzles": "Sudoku, calcudoku, futoshiki, skyscrapers, killer sudoku and number paths, getting harder, with answers at the back.",
}


class Starter:
    def __init__(self, key, t):
        self.key, self.template = key, t

    @property
    def name(self):
        return tr(STARTER_NAMES[self.key])

    @property
    def description(self):
        return tr(STARTER_DESCRIPTIONS[self.key])

    def shown(self):
        """The template with its name in this language: what Edit → Undo and the message under the preview say."""
        return template.Template(self.name, self.description, self.template.settings)


def path(key):
    return os.path.join(FOLDER, f"{key}.{template.EXT}")


def load_all():
    """Every starter template there is, in ORDER: a damaged or missing file is left out, never a crash."""
    out = []
    for key in ORDER:
        try:
            out.append(Starter(key, template.load(path(key))))
        except (OSError, template.TemplateError):
            continue
    return out


def first_page(settings):
    """(settings, page) of what a starter makes, its first page: a booklet's first page after the cover (every
    cover is a title over a mandala, so the covers would all look alike), or the one design."""
    from inkengine import book
    from inkengine.page import single_page
    if settings.booklet and not settings.poster and settings.mode == "make":
        pages = book.book_pages(settings)
        return settings, next((p for p in pages if p.kind == "design"), pages[0])
    return settings, single_page(settings)
