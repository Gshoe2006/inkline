"""The optional Rust module (rust/inkline_fast), or None.

The engine runs the same without it: the Python code gives the same pages and the same puzzles, only slower (see
docs/performance.md). INKLINE_NO_FAST=1 in the environment leaves it out even when it's installed, to time or test
the Python code. A module built before a function was added doesn't have it, so callers ask with fn(name).
"""

import os

inkline_fast = None
if os.environ.get("INKLINE_NO_FAST", "") in ("", "0"):
    try:
        import inkline_fast
    except ImportError:   # not installed
        inkline_fast = None


def fn(name):
    """inkline_fast's function called name, or None (no module, or one built before it had that function)."""
    return getattr(inkline_fast, name, None)
