#!/usr/bin/env python3
"""Makes the starter templates (inkapp/templates/*.inklinetemplate) with Inkline's own export code, then reads each
back with template.load, as importing one would.

    python3 packaging/make_starter_templates.py          write them all
    python3 packaging/make_starter_templates.py --check  only say whether the files are up to date (exit 1 if not)

Each starter is the defaults (Presets → Start fresh) with a fixed design number, and its own settings on top. They
use the language's own word lists (themes, sight words, sayings, sentences, stories), never typed words, and no title
(a booklet's cover then names itself in the language chosen), so every starter suits every language. Their names and
descriptions are inkapp/starters.py's, in English in the file and translated in the window.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from inkapp import starters, template  # noqa: E402
from inkapp.state import BUILTIN_PRESETS  # noqa: E402
from inkengine.engine import CURRENT as ENGINE  # noqa: E402
from inkengine.page import Settings  # noqa: E402

SEED = 20261201


def _book(pages, **extra):
    """A booklet built page by page: a cover with a name line, page numbers and answer pages."""
    return {"booklet": True, "cover": True, "name_line": True, "page_nums": True, "key": True, "ramp": False,
            "mix": False, "pages": len(pages), "gen": pages[0]["gen"],
            "page_list": [{"seed": SEED + 101 * (i + 1), **p} for i, p in enumerate(pages)], **extra}


SETTINGS = {
    "spelling-week": _book([
        {"gen": "lscwc", "complexity": 4, "ws_theme": "sight1"},
        {"gen": "words", "complexity": 3, "ws_theme": "sight1"},
        {"gen": "scramble", "complexity": 4, "ws_theme": "sight1", "scramble_kind": "missing"},
        {"gen": "trace", "complexity": 4, "trace_source": "words"},
        {"gen": "spelltest", "complexity": 4, "ws_theme": "sight1"}], age="7-9"),
    "puzzle-booklet": _book([
        {"gen": "maze", "complexity": 4},
        {"gen": "dots", "complexity": 4},
        {"gen": "words", "complexity": 4, "ws_theme": "animals"},
        {"gen": "sudoku", "complexity": 3},
        {"gen": "spot", "complexity": 4, "spot_base": "mandala"},
        {"gen": "crossword", "complexity": 4, "cross_theme": "food"},
        {"gen": "nonogram", "complexity": 4},
        {"gen": "maze", "complexity": 6, "maze_shape": "heart"}]),
    "maths-practice": _book([
        {"gen": "maths", "complexity": 4, "maths_kind": "addsub"},
        {"gen": "maths", "complexity": 4, "maths_kind": "times"},
        {"gen": "speed", "complexity": 5, "speed_count": 50},
        {"gen": "clock", "complexity": 4, "clock_task": "mixed"},
        {"gen": "fractions", "complexity": 4, "frac_kind": "fractions"},
        {"gen": "maths", "complexity": 5, "maths_kind": "missing"}], age="7-9"),
    "sticker-charts": {"gen": "reward", "reward_kind": "chart", "complexity": 5, "weight": 4},
    "calendar-to-colour": {"gen": "calendar", "cal_kind": "month", "cal_month": 0, "cal_year": 0, "cal_art": "mandala",
                           "complexity": 4, "booklet": True, "pages": 12, "ramp": False, "mix": False, "cover": True,
                           "page_nums": False, "key": False},
    "handwriting": _book([
        {"gen": "trace", "complexity": 3, "trace_source": "upper"},
        {"gen": "trace", "complexity": 3, "trace_source": "lower"},
        {"gen": "trace", "complexity": 3, "trace_source": "numbers"},
        {"gen": "trace", "complexity": 4, "trace_source": "words"},
        {"gen": "trace", "complexity": 4, "trace_source": "name"},
        {"gen": "trace", "complexity": 4, "trace_source": "lower", "trace_style": "joined"}], key=False),
    "reading-pack": _book([
        {"gen": "reading", "complexity": 2},
        {"gen": "drawread", "complexity": 3},
        {"gen": "reading", "complexity": 4},
        {"gen": "drawread", "complexity": 5},
        {"gen": "reading", "complexity": 6}]),
    "colouring-booklet": _book([
        {"gen": "mandala", "complexity": 3},
        {"gen": "truchet", "complexity": 4},
        {"gen": "flow", "complexity": 4},
        {"gen": "contour", "complexity": 4},
        {"gen": "mandala", "complexity": 6},
        {"gen": "truchet", "complexity": 3, "cbn": True, "cbn_colours": 6},
        {"gen": "symmetry", "complexity": 3},
        {"gen": "mandala", "complexity": 3, "cbn": True, "cbn_colours": 6}], name_line=False, key=False, weight=5),
    "logic-and-codes": _book([
        {"gen": "logic", "complexity": 3},
        {"gen": "cryptogram", "complexity": 3, "crypto_code": "numbers", "crypto_source": "sayings"},
        {"gen": "ladder", "complexity": 3, "ladder_kind": "marked"},
        {"gen": "logic", "complexity": 6},
        {"gen": "cryptogram", "complexity": 5, "crypto_code": "symbols", "crypto_source": "sayings"},
        {"gen": "ladder", "complexity": 6, "ladder_kind": "plain"}], age="10+"),
    "early-maths": _book([
        {"gen": "early", "complexity": 3, "early_kind": "tenframe"},
        {"gen": "early", "complexity": 3, "early_kind": "counting"},
        {"gen": "early", "complexity": 3, "early_kind": "bonds"},
        {"gen": "dots", "complexity": 2},
        {"gen": "maths", "complexity": 2, "maths_kind": "add"},
        {"gen": "early", "complexity": 4, "early_kind": "placevalue"}], age="4-6", weight=5),
    "number-puzzles": _book([   # easiest first, each kind coming back harder; the answers together at the back
        {"gen": "sudoku", "complexity": 1},
        {"gen": "futoshiki", "complexity": 1},
        {"gen": "skyscrapers", "complexity": 1},
        {"gen": "numberpath", "complexity": 2},
        {"gen": "calcudoku", "complexity": 2},
        {"gen": "killer", "complexity": 2},
        {"gen": "sudoku", "complexity": 4},
        {"gen": "futoshiki", "complexity": 5},
        {"gen": "skyscrapers", "complexity": 5},
        {"gen": "numberpath", "complexity": 6},
        {"gen": "calcudoku", "complexity": 6},
        {"gen": "killer", "complexity": 7}], age="10+"),
}


def settings(key):
    """A starter's settings: the defaults, a fixed design number (made by today's puzzle engine), and its own."""
    return Settings.from_dict({**BUILTIN_PRESETS["Start fresh (defaults)"], "seed": SEED, "engine": ENGINE, **SETTINGS[key]})


def version():
    with open(os.path.join(ROOT, "VERSION"), encoding="utf-8") as f:
        return f.read().strip()


def made(key):
    """The template file's data for one starter, as Export template writes it."""
    return template.to_json(settings(key), starters.STARTER_NAMES[key], starters.STARTER_DESCRIPTIONS[key], version())


def _same(a, b):
    """Whether two template files hold the same (the Inkline version that wrote them aside)."""
    return {k: v for k, v in a.items() if k != "version"} == {k: v for k, v in b.items() if k != "version"}


def stale():
    """The starters whose file is missing or differs from what this script makes (and files it doesn't make)."""
    out = []
    for key in starters.ORDER:
        try:
            with open(starters.path(key), encoding="utf-8") as f:
                on_disk = json.load(f)
        except (OSError, ValueError):
            out.append(key)
            continue
        if not _same(on_disk, json.loads(json.dumps(made(key)))):
            out.append(key)
    extra = sorted(f for f in os.listdir(starters.FOLDER) if f.endswith("." + template.EXT)
                   and f[:-len(template.EXT) - 1] not in starters.ORDER) if os.path.isdir(starters.FOLDER) else []
    return out + extra


def main(argv):
    assert sorted(SETTINGS) == sorted(starters.ORDER) == sorted(starters.STARTER_NAMES), "a starter is missing"
    if "--check" in argv:
        bad = stale()
        print("Starter templates up to date." if not bad else "Out of date: " + ", ".join(bad))
        return 1 if bad else 0
    os.makedirs(starters.FOLDER, exist_ok=True)
    for key in starters.ORDER:
        p = starters.path(key)
        template.save(p, settings(key), starters.STARTER_NAMES[key], starters.STARTER_DESCRIPTIONS[key], version())
        t = template.load(p)   # read back as an import reads it: it must pass every check
        assert t.settings == json.loads(json.dumps(template.settings_of(settings(key)))), key
        print(f"{os.path.relpath(p, ROOT)}  {t.what}, {len(t.settings.get('page_list') or [])} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
