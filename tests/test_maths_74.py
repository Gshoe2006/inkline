"""7.4's maths: Calcudoku, Written methods, Charts and data, and Loop cards."""

import re
from types import SimpleNamespace as NS

import pytest

from inkengine import pictures
from inkengine.box import Box
from inkengine.canvas import RecordingCanvas
from inkengine.patterns import GENERATORS, HAS_ANSWER, calcudoku, charts, column, loopcards
from inkengine.rng import mulberry32

PAGE = Box(75, 75, 2400, 3150)


def _draw(mod, c, seed=3, solve=False, **opts):
    ctx = RecordingCanvas(em_per_char=0.5)
    return ctx, mod.draw(ctx, PAGE, mulberry32(seed), c, NS(title="", **opts), lw=2.0, dpi=300, solve=solve)


# --- Calcudoku ------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("c", range(1, 11))
def test_every_calcudoku_has_one_solution_and_it_meets_every_cage(c):
    for seed in range(4):
        n, sol, cl, rules = calcudoku.make(mulberry32(seed * 101 + c), c)
        assert (n, set(calcudoku.size_ops(c)[1]) >= {r[0] for r in rules if r[0]}) == (calcudoku.size_ops(c)[0], True)
        for r in range(n):   # a Latin square
            assert sorted(sol[r * n:(r + 1) * n]) == list(range(1, n + 1))
            assert sorted(sol[r::n]) == list(range(1, n + 1))
        assert sorted(x for cage in cl for x in cage) == list(range(n * n))   # the cages cover the grid once
        for cage, (sign, target) in zip(cl, rules):
            assert calcudoku._fits([sol[x] for x in cage], sign, target, 0)
            assert sign not in (calcudoku.SUB, calcudoku.DIV) or len(cage) == 2
        assert calcudoku.count_solutions(n, cl, rules, limit=3) == 1


def test_the_solver_finds_more_than_one_when_the_cages_allow_it():
    cl = [[0, 1, 2, 3]]   # one cage over a 2 x 2 grid: two ways to fill it
    assert calcudoku.count_solutions(2, cl, [(calcudoku.ADD, 6)], limit=3) == 2


def test_calcudoku_draws_each_cage_label_and_the_answer():
    ctx, out = _draw(calcudoku, 5)
    texts = [op[1] for op in ctx.ops if op[0] == "text"]
    labels = [f"{t}{s}" for s, t in out["rules"]]
    assert all(lab in texts for lab in labels)
    ctx, out = _draw(calcudoku, 5, solve=True)
    assert sum(t in "12345" for t in (op[1] for op in ctx.ops if op[0] == "text")) >= 25
    assert "calcudoku" in HAS_ANSWER


# --- Written methods ------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("c", range(1, 11))
def test_the_sums_have_the_digits_and_rules_for_their_complexity(c):
    rnd = mulberry32(c)
    for _ in range(40):
        a, b = column.make_add(rnd, c)
        assert len(str(a)) == column.digits_for(c)
        if c <= 2:
            assert not column.carries(a, b, "+")   # no carrying for the youngest
        a, b = column.make_sub(rnd, c)
        assert a > b > 0
        if c <= 2:
            assert all((a // 10 ** i) % 10 >= (b // 10 ** i) % 10 for i in range(len(str(a))))
        a, b = column.make_div(rnd, c)
        assert 2 <= b <= 9 and (a % b == 0) == (c <= 6)   # exact up to 6, a remainder from 7
        a, b = column.make_mul(rnd, c)
        assert (b >= 10) == (c >= 7)                       # long multiplication from 7


def test_carries_are_the_digits_carried_into_each_column():
    assert column.carries(478, 365, "+") == {1: 1, 2: 1}    # 8+5=13, 7+6+1=14, 4+3+1=8
    assert column.carries(245, 3, "×") == {1: 1, 2: 1}      # 15, 12+1=13, 6+1=7
    assert column.carries(12, 3, "+") == {}


def test_the_answer_page_writes_each_answer_and_long_multiplications_two_rows():
    for kind, c in (("add", 5), ("sub", 5), ("mul", 4), ("mul", 8), ("div", 8)):
        ctx, out = _draw(column, c, solve=True, column_kind=kind)
        _p, puzzle = _draw(column, c, column_kind=kind)
        grey = [op[1] for op in ctx.ops if op[0] == "text" and op[4] == "#666"]   # the answers' digits, one a square
        want = "".join(str({"add": a + b, "sub": a - b, "mul": a * b, "div": a // b}[kind]) for a, b in out["sums"])
        assert out["sums"] == puzzle["sums"] and len(grey) >= len(want)
        drawn = sorted("".join(grey))
        for ch in set(want):   # every digit of every answer is among the answer page's grey digits
            assert drawn.count(ch) >= want.count(ch), (kind, ch)
    _ctx, puzzle = _draw(column, 8, column_kind="mul")
    assert all(b >= 10 for _a, b in puzzle["sums"])


# --- Charts and data ------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("kind", list(charts.KINDS))
@pytest.mark.parametrize("c", [1, 4, 7, 10])
def test_the_data_has_one_most_and_one_fewest_and_whole_pictures(kind, c):
    data = charts.make_data(mulberry32(c * 13), kind, c)
    counts = [v for _n, v in data]
    assert len(set(counts)) == len(counts) == charts.how_many_things(c)
    unit = charts.scale_for(kind, c)
    if kind == "picto":
        half = unit // 2 if c >= 5 and unit % 2 == 0 else unit
        assert all(v % half == 0 and v >= unit for v in counts)
    assert all(n in pictures.PICTURES for n, _v in data)


def test_the_questions_answers_come_from_the_data():
    data = [("house", 7), ("star", 3), ("heart", 9), ("fish", 5)]
    qs = dict(charts.questions(mulberry32(1), data, 7))
    assert qs["Which has the most?"] == "heart" and qs["Which has the fewest?"] == "star"
    assert qs["How many altogether?"] == "24"
    diff = [a for q, a in qs.items() if "difference" in q]
    assert diff and int(diff[0]) in {abs(x - y) for _a, x in data for _b, y in data}


@pytest.mark.parametrize("kind", list(charts.KINDS))
def test_each_chart_draws_with_its_answers(kind):
    ctx, out = _draw(charts, 7, solve=True, chart_kind=kind)
    texts = [op[1] for op in ctx.ops if op[0] == "text"]
    for _q, a in out["questions"]:
        assert a in texts
    assert "charts" in HAS_ANSWER


# --- Loop cards -----------------------------------------------------------------------------------------------------
def _value(q):
    a, op, b = re.match(r"(\d+) (.) (\d+)", q).groups()
    a, b = int(a), int(b)
    return {"+": a + b, "−": a - b, "×": a * b, "÷": a // b}[op]


@pytest.mark.parametrize("c", range(1, 11))
def test_the_cards_make_one_loop_with_one_card_for_each_question(c):
    cards = loopcards.make(mulberry32(c * 7), c)
    assert len(cards) == loopcards.how_many(c)
    haves = [h for h, _q in cards]
    assert len(set(haves)) == len(haves)                       # every answer different
    for i, (_h, q) in enumerate(cards):
        assert _value(q) == haves[(i + 1) % len(cards)]          # each question is the next card's answer
    seen, i = set(), 0                                          # following the questions visits every card once
    while i not in seen:
        seen.add(i)
        i = haves.index(_value(cards[i][1]))
    assert len(seen) == len(cards) and i == 0


def test_the_cards_say_i_have_and_who_has():
    ctx, out = _draw(loopcards, 5)
    texts = [op[1] for op in ctx.ops if op[0] == "text"]
    assert "Start here" in texts and sum(t.startswith("I have ") for t in texts) == len(out["cards"])


# --- all four through the page --------------------------------------------------------------------------------------
@pytest.mark.parametrize("gen, opts", [("calcudoku", {}), ("column", {"column_kind": "div"}), ("charts", {"chart_kind": "bar"}),
                                       ("loopcards", {})])
def test_they_save_as_pdf_and_svg(gen, opts, tmp_path):
    import xml.etree.ElementTree as ET
    from inkengine import output
    from inkengine.page import Settings
    assert gen in GENERATORS
    s = Settings(gen=gen, dpi=100, **opts)
    output.write_pdf(tmp_path / "p.pdf", s)
    assert (tmp_path / "p.pdf").stat().st_size > 1000
    ET.fromstring(output.svg_text(s))
