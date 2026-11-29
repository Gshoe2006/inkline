"""The faster kakuro, sudoku and logic puzzle makers (docs/performance.md, "Bulk work") make exactly the puzzles they
made before: every seed the same puzzle, and the same random numbers drawn after it.

The digests were taken with Inkline 6.5.0's code, before the changes: each is a SHA-256 over the puzzles of a run of
seeds at one complexity (everything the maker returns, then the next random number), cut to 16 hex digits. Kakuro's are
puzzle engine 1's (engine.py), which keeps 6.6's code; sudoku and logic are the same in both engines, made in Python
or in Rust (tests/test_puzzle_engine.py has engine 2's digests).
"""

import hashlib

import pytest

from inkengine import rng
from inkengine.patterns import kakuro, logic, nonogram, sudoku
from inkengine.rng import mulberry32

KAKURO_6_5 = {1: "2e110c99f7f91533", 2: "9c3ba8c5fa90b89d", 3: "7b716d67c4fda7e0", 4: "8d4ae20c0bfb2d95",
              5: "ffca6259aaf95c89", 6: "b028cc2e3de341a6", 7: "9ca122c5da283b15", 8: "48d594c928778ea1",
              9: "4ddb01cade296a9e", 10: "771680ef406496f5"}   # 12 seeds each
SUDOKU_6_5 = {1: "681f5a166823a0ba", 2: "8f39bbb21c8e12ad", 3: "032cc81c7ad4b38c", 4: "967b130a4b818ee1",
              5: "719f845f0bd1ed6c", 6: "e731a3490a211ab2", 7: "edb08092252dd5fa", 8: "a793da0878cd489d",
              9: "a9108362d9f7bce8", 10: "f9477840a7b6783c"}   # 20 seeds each
LOGIC_6_5 = {1: "ccfc4f5745ca1334", 2: "c11c9e3ebb8c462a", 3: "ccd080036b9e80ec", 4: "c681e0717e9d6e40",
             5: "2ea15b083258c1e7", 6: "19ef78e8dd07881e", 7: "575e743072a35f3a", 8: "8e3e85c747bbb717",
             9: "ee0c6913ce72467f", 10: "04db493ac96b682d"}    # 16 seeds each, with deduce() on many clue lists


def _seed(i, c):
    return (i * 2654435761 + c) & 0xFFFFFFFF


def _kakuro(seed, c):
    rnd = mulberry32(seed)
    white, runs, val, given, N = kakuro.make_kakuro(rnd, c, 1)   # engine 1
    return repr((white, runs, sorted(val.items()), sorted(given.items()), N, rnd()))


def _sudoku(seed, c):
    rnd = mulberry32(seed)
    return repr(sudoku.make_sudoku(rnd, c)) + repr(rnd())


def _logic(seed, c):
    rnd = mulberry32(seed)
    p = logic.make_puzzle(rnd, c)
    n = logic.size_for(c)
    out = [repr(p), repr(rnd())]
    cl = p["clues"]
    for k in range(len(cl) + 1):   # every run of the first clues, of the last, and with one said the wrong way round
        for clues in (cl[:k], cl[::-1][:k], cl[:k] + [(not y, x, i, yy, j) for y, x, i, yy, j in cl[k:k + 1]]):
            g = logic.deduce(n, clues)
            out.append(repr(None if g is None else g.cells))
    return "".join(out)


def _digest(make, c, seeds):
    rng.forget_remembered()   # made afresh, not found again
    h = hashlib.sha256()
    for i in range(seeds):
        h.update(make(_seed(i, c), c).encode())
    return h.hexdigest()[:16]


@pytest.mark.parametrize("c", range(1, 11))
def test_kakuro_same_puzzles_as_6_5(c):
    assert _digest(_kakuro, c, 12) == KAKURO_6_5[c]


@pytest.mark.parametrize("fast", ["python", "count", "make"])
@pytest.mark.parametrize("c", range(1, 11))
def test_sudoku_same_puzzles_as_6_5(monkeypatch, c, fast):
    """In Python; with the Rust module's counter; and made wholly in Rust."""
    if fast == "count" and sudoku._fast_count is None or fast == "make" and sudoku._fast_make is None:
        pytest.skip("inkline_fast isn't installed (or is an older build)")
    if fast != "make":
        monkeypatch.setattr(sudoku, "_fast_make", None)
    if fast == "python":
        monkeypatch.setattr(sudoku, "_fast_count", None)
    assert _digest(_sudoku, c, 20) == SUDOKU_6_5[c]


@pytest.mark.parametrize("fast", [False, True])
@pytest.mark.parametrize("c", range(1, 11))
def test_logic_same_puzzles_and_deductions_as_6_5(monkeypatch, c, fast):
    """In Python, and with the clue search in Rust (deduce on the clue lists is always the Python's here)."""
    if fast and logic._fast_search is None:
        pytest.skip("inkline_fast isn't installed (or is an older build)")
    if not fast:
        monkeypatch.setattr(logic, "_fast_search", None)
    assert _digest(_logic, c, 16) == LOGIC_6_5[c]


def test_sudoku_counts_with_clashing_givens_and_limits(monkeypatch):
    monkeypatch.setattr(sudoku, "_fast_count", None)
    monkeypatch.setattr(sudoku, "_fast_make", None)
    full = sudoku.make_sudoku(mulberry32(3), 1)[1]
    assert sudoku.count_solutions(full) == 1 and sudoku.count_solutions(full, 0) == 1
    assert sudoku.count_solutions([0] * 81, 0) == 0 and sudoku.count_solutions([0] * 81, 7) == 7
    clash = list(full)
    clash[1] = clash[0]   # a full grid whose givens clash still counts as one, as it always has
    assert sudoku.count_solutions(clash) == 1
    clash[40] = clash[41] = 0   # (and the clash rules nothing out of the empty cells but its own digit)
    assert sudoku.count_solutions(clash) == sudoku.count_solutions(clash, 1) == 1
    one_short = list(full)
    one_short[40] = 0
    assert sudoku.count_solutions(one_short, 5) == 1


@pytest.mark.parametrize("make", [kakuro.make_kakuro, sudoku.make_sudoku, logic.make_puzzle, nonogram.make_nonogram])
def test_a_puzzle_made_again_is_found_again(make):
    rng.forget_remembered()
    r1 = mulberry32(99)
    r1()   # from any point in the numbers, not only the start
    first, after = make(r1, 7), r1()
    r2 = mulberry32(99)
    r2()
    again = make(r2, 7)
    assert again == first and again is not first and r2() == after   # a copy, and the numbers go on as before
    r3 = mulberry32(99)
    assert make(r3, 7) != first   # a different place in the numbers: a different puzzle


def test_only_mulberry32_is_remembered():
    calls = []

    @rng.remembered(maxsize=2)
    def make(rnd, c):
        calls.append(c)
        return [rnd(), c]
    make(mulberry32(1), 1)
    make(mulberry32(1), 1)
    assert calls == [1]
    make(lambda: 0.5, 1)
    make(lambda: 0.5, 1)
    assert calls == [1, 1, 1]
    make(mulberry32(2), 1)
    make(mulberry32(3), 1)   # only the last two are kept
    make(mulberry32(1), 1)
    assert calls == [1, 1, 1, 1, 1, 1]
    rng.forget_remembered()
    make(mulberry32(3), 1)
    assert len(calls) == 7


def test_logic_remembers_each_language_apart(monkeypatch):
    from inkengine import i18n
    rng.forget_remembered()
    en = logic.make_puzzle(mulberry32(5), 6)
    monkeypatch.setattr(i18n, "LANG", "es")
    es = logic.make_puzzle(mulberry32(5), 6)
    assert es["clues"] == en["clues"] and es["items"] != en["items"]


@pytest.mark.parametrize("puzzle", [kakuro._Puzzle, kakuro._Puzzle2])
def test_kakuro_needs_two_runs_for_every_white_square(puzzle):
    white = [[False, False, False], [False, True, True], [False, True, False]]
    with pytest.raises(ValueError):
        puzzle(white, 3)
