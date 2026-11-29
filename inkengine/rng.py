"""Seeded random numbers that match index.html exactly.

index.html uses mulberry32 with JavaScript's 32-bit integer maths. Doing the same sums modulo 2**32
here gives the same numbers, so a seed saved by Inkline 2.x draws the same design in 3.0. The Rust module has the
same generator (state, set_state below), so a puzzle made in Rust draws the same numbers as the Python.
"""

_M = 0xFFFFFFFF


def _imul(a, b):
    """Math.imul: the low 32 bits of the product (signedness doesn't matter for the bits)."""
    return (a * b) & _M


def mulberry32(seed):
    """A function returning floats in [0, 1), like the JS mulberry32(seed)."""
    state = int(seed) & _M

    def rnd():
        nonlocal state
        state = (state + 0x6D2B79F5) & _M
        a = state
        t = _imul(a ^ (a >> 15), 1 | a)
        t = ((t + _imul(t ^ (t >> 7), 61 | t)) & _M) ^ t
        return ((t ^ (t >> 14)) & _M) / 4294967296

    return rnd


def pick(rnd, n):
    """JavaScript's (rnd() * n) | 0 for positive n: an index in range(n)."""
    return int(rnd() * n)


_RND_CODE = mulberry32(0).__code__


def _state_cell(rnd):
    """The cell holding a mulberry32 function's state, or None for any other random function."""
    if getattr(rnd, "__code__", None) is not _RND_CODE:
        return None
    return rnd.__closure__[_RND_CODE.co_freevars.index("state")]


def state(rnd):
    """A mulberry32 function's state (a 32-bit number), or None for any other random function.

    The Rust module (rust/inkline_fast) has the same generator: a puzzle maker in Rust is given this state, draws
    exactly the numbers the Python would (the same 32-bit sums; a draw is the 32-bit result over 2**32, exact in a
    double; pick is the same multiply and truncation), and hands back the state it ended on, which set_state puts
    back so that the numbers drawn after the puzzle are the same as well."""
    cell = _state_cell(rnd)
    return None if cell is None else cell.cell_contents


def set_state(rnd, s):
    """Move a mulberry32 function to state s (as returned by state(), or by the Rust module)."""
    _state_cell(rnd).cell_contents = int(s) & _M


def remembered(maxsize=64, more=lambda: ()):
    """A decorator for a puzzle maker fn(rnd, *args) whose result depends only on the random numbers it draws and
    its arguments (and on more(), e.g. the language): the last maxsize results are kept, each under the random
    function's state when it was called, so making the same puzzle again (its answer page, the preview drawn again)
    gives a copy of the one made before and leaves rnd where making it would have: the same result, the same
    numbers drawn after it. Random functions other than mulberry32's always make the puzzle afresh."""
    import copy
    import functools
    import threading
    from collections import OrderedDict

    def wrap(fn):
        kept, lock = OrderedDict(), threading.Lock()   # the preview is drawn on a worker thread, Print on another

        @functools.wraps(fn)
        def maker(rnd, *args):
            cell = _state_cell(rnd)
            if cell is None:
                return fn(rnd, *args)
            key = (cell.cell_contents, args, more())
            with lock:
                hit = kept.get(key)
                if hit is not None:
                    kept.move_to_end(key)
            if hit is not None:
                result, cell.cell_contents = hit[0], hit[1]
                return copy.deepcopy(result)
            result = fn(rnd, *args)
            with lock:
                kept[key] = (copy.deepcopy(result), cell.cell_contents)
                while len(kept) > maxsize:
                    kept.popitem(last=False)
            return result
        maker.forget = kept.clear
        _REMEMBERING.append(kept)
        return maker
    return wrap


_REMEMBERING = []


def forget_remembered():
    """Drop every puzzle remembered() keeps (the benchmark times making them, not finding them again)."""
    for kept in _REMEMBERING:
        kept.clear()
