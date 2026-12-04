"""Killer sudoku and Number path: puzzles with exactly one solution."""

from types import SimpleNamespace as NS

import pytest

from inkengine.box import Box
from inkengine.canvas import RecordingCanvas
from inkengine.patterns import GENERATORS, HAS_ANSWER, killer, numberpath
from inkengine.rng import mulberry32

PAGE = Box(75, 75, 2400, 3150)


def _draw(mod, c, seed=3, solve=False):
    ctx = RecordingCanvas(em_per_char=0.5)
    return ctx, mod.draw(ctx, PAGE, mulberry32(seed), c, NS(title=""), lw=2.0, dpi=300, solve=solve)


def _digits(ctx):
    return [op[1] for op in ctx.ops if op[0] == "text" and op[1].isdigit()]


# --- Killer sudoku --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("c", range(1, 11))
def test_every_killer_sudoku_has_one_solution_its_cages_agree_with(c):
    for seed in range(2):
        n, br, bc, sol, cl, totals, givens = killer.make(mulberry32(seed * 101 + c), c)
        assert (n, br, bc) == killer.shape(c)
        for u in killer.units(n, br, bc):
            assert sorted(sol[x] for x in u) == list(range(1, n + 1))
        assert sorted(x for cg in cl for x in cg) == list(range(n * n))           # every square in one cage
        for cg, t in zip(cl, totals):
            assert sum(sol[x] for x in cg) == t and len({sol[x] for x in cg}) == len(cg) and len(cg) >= 1
            if len(cg) > 1:                                                        # joined, side by side
                seen, todo = {cg[0]}, [cg[0]]
                while todo:
                    x = todo.pop()
                    for y in cg:
                        if y not in seen and abs(x // n - y // n) + abs(x % n - y % n) == 1:
                            seen.add(y), todo.append(y)
                assert seen == set(cg)
        assert all(sol[x] == v for x, v in givens.items())
        assert killer.solve(n, br, bc, cl, totals, givens, limit=3) == 1


def test_killer_sudoku_gives_fewer_numbers_as_it_goes_up():
    def given(c):
        return sum(len(killer.make(mulberry32(s), c)[6]) for s in range(3))
    assert given(1) > given(4) and given(6) > given(9)


def test_the_killer_solver_finds_more_than_one_when_the_cages_allow_it():
    # a 4 x 4 sudoku (boxes of 2 x 2) with every square its own cage but no totals that pin it down
    n, br, bc = 4, 2, 2
    sol = [1, 2, 3, 4, 3, 4, 1, 2, 2, 1, 4, 3, 4, 3, 2, 1]
    singles = [[x] for x in range(16)]
    assert killer.solve(n, br, bc, singles, sol, {}, limit=3) == 1
    rows = [[r * 4 + k for k in range(4)] for r in range(4)]
    assert killer.solve(n, br, bc, rows, [10] * 4, {}, limit=3) == 3


def test_killer_draws_its_totals_givens_and_answer():
    ctx, out = _draw(killer, 4)
    assert len(_digits(ctx)) == len(out["cages"]) + len(out["givens"])
    ctx, out = _draw(killer, 4, solve=True)
    assert len(_digits(ctx)) == len(out["cages"]) + out["n"] ** 2
    assert "killer" in HAS_ANSWER


# --- Number path ----------------------------------------------------------------------------------------------------
def test_a_path_touches_every_square_once_each_step_to_a_neighbour():
    for n in (4, 5, 7):
        order = numberpath.path(mulberry32(n), n)
        near = numberpath.neighbours(n)
        assert sorted(order) == list(range(n * n))
        assert all(b in near[a] for a, b in zip(order, order[1:]))


@pytest.mark.parametrize("c", range(1, 11))
def test_every_number_path_has_one_solution_with_its_first_and_last_given(c):
    for seed in range(2):
        n, order, givens = numberpath.make(mulberry32(seed * 101 + c), c)
        assert n == numberpath.size(c) and 1 in givens and n * n in givens
        assert all(order[k - 1] == x for k, x in givens.items())
        assert numberpath.solve(n, givens, limit=3) == 1


def test_the_path_solver_finds_more_than_one_when_the_numbers_allow_it():
    # 2 x 2: 1 in a corner and 4 opposite it: 2 and 3 can go either way round
    assert numberpath.solve(2, {1: 0, 4: 3}, limit=3) == 2
    assert numberpath.solve(2, {1: 0, 2: 1, 4: 3}, limit=3) == 1
    assert numberpath.solve(3, {1: 0, 2: 8, 9: 4}, limit=3) == 0   # 2 in the far corner doesn't touch 1


def test_number_path_draws_its_givens_and_the_answer():
    ctx, out = _draw(numberpath, 6)
    assert sorted(_digits(ctx), key=int) == [str(k) for k in sorted(out["givens"])]
    ctx, out = _draw(numberpath, 6, solve=True)
    assert len(_digits(ctx)) == out["n"] ** 2
    assert "numberpath" in HAS_ANSWER


@pytest.mark.parametrize("gen", ["killer", "numberpath"])
def test_they_save_as_pdf_and_svg(gen, tmp_path):
    import xml.etree.ElementTree as ET
    from inkengine import output
    from inkengine.page import Settings
    assert gen in GENERATORS
    s = Settings(gen=gen, dpi=100)
    output.write_pdf(tmp_path / "p.pdf", s)
    assert (tmp_path / "p.pdf").stat().st_size > 1000
    ET.fromstring(output.svg_text(s))


# --- Page text → Say how hard each number puzzle is ------------------------------------------------------------------
def test_the_level_follows_complexity_and_one_step_more_for_a_lot_of_guessing():
    from inkengine.patterns import latin
    assert [latin.level(c) for c in (1, 3, 4, 6, 7, 8, 9, 10)] == ["Easy"] * 2 + ["Medium"] * 2 + ["Hard"] * 2 + ["Expert"] * 2
    assert latin.level(2, guesses=21, many=20) == "Medium" and latin.level(2, guesses=20, many=20) == "Easy"
    assert latin.level(10, guesses=999, many=20) == "Expert"


@pytest.mark.parametrize("gen", ["calcudoku", "futoshiki", "skyscrapers", "killer", "numberpath"])
def test_the_level_goes_before_the_rule_only_when_asked_and_the_page_is_otherwise_the_same(gen):
    import importlib
    mod = importlib.import_module(f"inkengine.patterns.{gen}")

    def ops(on, solve=False):
        ctx = RecordingCanvas(em_per_char=0.5)
        mod.draw(ctx, PAGE, mulberry32(5), 7, NS(title="", show_level=on), lw=2.0, dpi=300, solve=solve)
        return ctx.ops
    off, on = ops(False), ops(True)
    changed = [(a, b) for a, b in zip(off, on) if a != b]
    assert len(off) == len(on) and len(changed) == 1                     # only the rule's text
    assert changed[0][1][1] == f"{changed[0][1][1].split(' · ')[0]} · {changed[0][0][1]}"
    assert changed[0][1][1].split(" · ")[0] in ("Hard", "Expert")         # complexity 7: Hard, or Expert with guessing
    assert ops(True, solve=True) == ops(False, solve=True)              # the answer page has no rule, and no level
