"""Who made Inkline, and the work by others it ships: Help → About Inkline lists both.

CONTRIBUTORS: everyone who has added to Inkline, by the name they're known by on GitHub, with what they did. Add
yourself in the pull request that brings your first change. CREDITS: the fonts, data and software inside Inkline, with
their authors and licences (README's Licence section says the same at length; tests/test_about.py checks every font
and licence file in inkengine/fonts is named here). Names, copyrights and licence names stay in English, as their
licences give them; the headings are translated.
"""

from inkengine.i18n import tr


CONTRIBUTORS = [   # (name, what they did: translated when shown; packaging/i18n_strings.py finds these)
    ("Gshoe2006", "Creator and maintainer"),
    ("Claude (Anthropic)", "Code and translations"),
]

FONTS = [
    "Playwrite GB J, US Trad, US Modern, AU NSW, NZ, IE, CA, ES, MX, FR Trad, BR, PT, DE VA, IT Moderna, NL and PL: "
    "copyright 2023 The Playwrite Project Authors, SIL Open Font License 1.1",
    "Atkinson Hyperlegible Next: copyright 2020-2024 The Atkinson Hyperlegible Next Project Authors, SIL Open Font "
    "License 1.1",
    "Noto Sans JP, Noto Sans SC and Noto Sans KR: copyright 2014-2021 Adobe, SIL Open Font License 1.1",
    "Klee One: copyright 2020 The Klee Project Authors, SIL Open Font License 1.1",
    "Inkline Kai (LXGW WenKai, renamed): copyright 2021-2026 LXGW, SIL Open Font License 1.1",
    "Noto Naskh Arabic and Noto Sans Hebrew: copyright 2022 The Noto Project Authors, SIL Open Font License 1.1",
    "Playpen Sans Arabic and Hebrew: copyright 2023 The Playpen Sans Project Authors, SIL Open Font License 1.1",
    "Inkline Symbols (DejaVu Sans, renamed): copyright 2003 Bitstream, Inc., DejaVu changes in the public domain, "
    "Bitstream Vera licence",
]

STROKES = [
    "Kanji: KanjiVG, copyright Ulrich Apel and contributors, CC BY-SA 3.0",
    "Hanzi: Make Me a Hanzi (by way of hanzi-writer-data), from Arphic Technology's fonts, Arphic Public License",
]

SOFTWARE = [
    "Python (Python Software Foundation License)",
    "Qt and Qt for Python (PySide6), The Qt Company, LGPL-3.0",
    "NumPy, BSD 3-Clause",
    "Rust, PyO3 and rust-numpy (Apache-2.0 or MIT), for the faster photo styles and puzzles",
]

LICENCE_URL = "https://www.gnu.org/licenses/gpl-3.0.html"


def markdown(version, engine):
    """The About box's text: the versions, what Inkline is, its contributors, credits and licence."""
    def items(rows):
        return "\n".join(f"- {r}" for r in rows)
    people = "\n".join(f"- **{name}**: {tr(role)}" for name, role in CONTRIBUTORS)
    return f"""# Inkline {version}

Inkengine {engine}

{tr("Black &amp; white images for printing: colouring pages, puzzles, booklets, posters and photo conversions.").replace("&amp;", "&")}

## {tr("Contributors")}

{people}

## {tr("Credits")}

### {tr("Fonts")}

{items(FONTS)}

### {tr("Stroke order data")}

{items(STROKES)}

### {tr("Built with")}

{items(SOFTWARE)}

## {tr("Licence")}

[{tr("Inkline is free software under the GNU General Public License, version 3 or later.")}]({LICENCE_URL})
"""
