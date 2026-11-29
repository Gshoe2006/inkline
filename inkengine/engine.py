"""Puzzle engine versions: which way a seed is turned into a puzzle.

A design's puzzles come from its seed, and a saved project only keeps the seed, so the code that turns a seed into a
puzzle must keep giving the same puzzle. Engine 1 is how Inkline 6.6 and before made them; engine 2 (Inkline 7.0)
changes kakuro only, so that every search runs in a fixed, documented order that doesn't depend on Python's sets or
dicts, and gives the same puzzle in Python and in the Rust module (rust/inkline_fast). Every other puzzle is the same
in both engines: their searches already had a fixed order (docs/performance.md, "Puzzle engine 2").

Settings.engine says which one a design uses. New designs (Settings(), New design, More designs) use CURRENT; a
project, template or remembered settings saved before 7.0 has no engine and reads as 1, so its puzzles stay exactly
as they were. Engine 1's code is kept, in Python only.
"""

LEGACY = 1    # Inkline 6.6 and before
CURRENT = 2   # Inkline 7.0
ENGINES = (LEGACY, CURRENT)


def of(settings):
    """The engine a design is drawn with: its settings' (CURRENT when there are none, or for a number this Inkline
    doesn't know)."""
    e = getattr(settings, "engine", CURRENT)
    return e if e in ENGINES else CURRENT
