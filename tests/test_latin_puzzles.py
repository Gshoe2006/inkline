"""Futoshiki and Skyscrapers: Latin-square puzzles with exactly one solution."""

from types import SimpleNamespace as NS

import pytest

from inkengine.box import Box
from inkengine.canvas import RecordingCanvas
from inkengine.patterns import GENERATORS, HAS_ANSWER, futoshiki, latin, skyscrapers
from inkengine.rng import mulberry32

PAGE = Box(75, 75, 2400, 3150)


def _draw(mod, c, seed=3, solve=False):
    ctx = RecordingCanvas(em_per_char=0.5)
    return ctx, mod.draw(ctx, PAGE, mulberry32(seed), c, NS(title=""), lw=2.0, dpi=300, solve=solve)


def _is_latin(n, sol):
    return all(sorted(sol[r * n:(r + 1) * n]) == list(range(1, n + 1)) and sorted(sol[r::n]) == list(range(1, n + 1))
               for r in range(n))


def test_the_squares_are_latin_and_not_all_alike():
    squares = [latin.square(mulberry32(s), 6) for s in range(6)]
    assert all(_is_latin(6, sq) for sq in squares)
    shifted = sum(all(sq[r * 6:(r + 1) * 6] == sq[:6][-r:] + sq[:6][:-r] for r in range(1, 6)) for sq in squares)
    assert shifted < len(squares) and len({tuple(sq) for sq in squares}) == len(squares)


def test_thin_out_keeps_only_what_is_needed():
    left = latin.thin_out(mulberry32(1), list(range(10)), lambda xs: 3 in xs and 7 in xs, 0)
    assert sorted(left) == [3, 7]
    assert len(latin.thin_out(mulberry32(1), list(range(10)), lambda xs: True, 4)) == 4


# --- Futoshiki ------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("c", range(1, 11))
def test_every_futoshiki_has_one_solution_its_signs_and_numbers_agree_with(c):
    for seed in range(3):
        n, sol, givens, signs = futoshiki.make(mulberry32(seed * 101 + c), c)
        assert n == futoshiki.size(c) and _is_latin(n, sol)
        assert all(sol[a] > sol[b] for a, b in signs) and all(sol[x] == v for x, v in givens.items())
        assert all(tuple(sorted(s)) in futoshiki.pairs(n) for s in signs)    # signs only between neighbours
        assert futoshiki.solve(n, signs, givens, limit=3) == 1


def test_futoshiki_gets_harder():
    def help_given(c):
        return sum(len(futoshiki.make(mulberry32(s), c)[2]) for s in range(4))
    assert help_given(1) > help_given(3) and help_given(4) > help_given(7) and help_given(8) > help_given(10)


def test_the_futoshiki_solver_finds_more_than_one_when_the_clues_allow_it():
    assert futoshiki.solve(2, [], {}, limit=3) == 2              # 12/21 or 21/12
    assert futoshiki.solve(2, [(0, 1)], {}, limit=3) == 1        # the top left bigger than the top right: 21/12
    assert futoshiki.solve(2, [(0, 1)], {0: 1}, limit=3) == 0


def test_futoshiki_draws_its_numbers_signs_and_answer():
    ctx, out = _draw(futoshiki, 5)
    texts = [op[1] for op in ctx.ops if op[0] == "text"]
    assert sorted(str(v) for v in out["givens"].values()) == sorted(t for t in texts if t.isdigit())
    ctx, out = _draw(futoshiki, 5, solve=True)
    texts = [op[1] for op in ctx.ops if op[0] == "text"]
    assert sum(t.isdigit() for t in texts) == out["n"] ** 2
    assert "futoshiki" in HAS_ANSWER


# --- Skyscrapers ----------------------------------------------------------------------------------------------------
def test_buildings_seen():
    assert skyscrapers.seen([1, 2, 3, 4]) == 4 and skyscrapers.seen([4, 1, 2, 3]) == 1 and skyscrapers.seen([2, 1, 4, 3]) == 2
    assert skyscrapers.line(3, "bottom", 1) == [7, 4, 1] and skyscrapers.line(3, "right", 0) == [2, 1, 0]


@pytest.mark.parametrize("c", range(1, 11))
def test_every_skyscrapers_has_one_solution_its_clues_agree_with(c):
    for seed in range(3):
        n, sol, givens, clues = skyscrapers.make(mulberry32(seed * 101 + c), c)
        assert n == skyscrapers.size(c) and _is_latin(n, sol)
        assert all(skyscrapers.seen([sol[x] for x in skyscrapers.line(n, side, i)]) == m for (side, i), m in clues.items())
        assert all(sol[x] == v for x, v in givens.items())
        assert skyscrapers.solve(n, clues, givens, limit=3) == 1


def test_the_skyscrapers_solver_finds_more_than_one_when_the_clues_allow_it():
    assert skyscrapers.solve(3, {}, {}, limit=20) == 12          # every 3 x 3 Latin square
    assert skyscrapers.solve(3, {("left", 0): 3}, {}, limit=20) == 2   # the top row is 1 2 3: two ways below it


def test_skyscrapers_draws_its_clues_round_the_edge_and_the_answer():
    ctx, out = _draw(skyscrapers, 8)
    texts = [op[1] for op in ctx.ops if op[0] == "text"]
    assert sum(t.isdigit() for t in texts) == len(out["clues"]) + len(out["givens"])
    ctx, out = _draw(skyscrapers, 8, solve=True)
    texts = [op[1] for op in ctx.ops if op[0] == "text"]
    assert sum(t.isdigit() for t in texts) == len(out["clues"]) + out["n"] ** 2
    assert "skyscrapers" in HAS_ANSWER


@pytest.mark.parametrize("gen", ["futoshiki", "skyscrapers"])
def test_they_save_as_pdf_and_svg(gen, tmp_path):
    import xml.etree.ElementTree as ET
    from inkengine import output
    from inkengine.page import Settings
    assert gen in GENERATORS
    s = Settings(gen=gen, dpi=100)
    output.write_pdf(tmp_path / "p.pdf", s)
    assert (tmp_path / "p.pdf").stat().st_size > 1000
    ET.fromstring(output.svg_text(s))
