"""Skyscrapers: a square grid of buildings seen from above. Every row and column has a building of each height from 1
to n once, and a number outside the grid says how many buildings can be seen from there, looking along its row or
column: a taller building hides every shorter one behind it. Some heights are given at the youngest levels. Every
puzzle has exactly one solution (checked by solving it); the answer page fills it in.

Complexity sets the grid and the help: 4 x 4 at 1-4, 5 x 5 at 5-7 and 6 x 6 at 8-10, with fewer heights given and
fewer numbers round the edge as it goes up.
"""

from itertools import permutations

from ..i18n import tr
from . import latin

GIVEN = {1: 4, 2: 2, 3: 0, 4: 0, 5: 3, 6: 1, 7: 0, 8: 2, 9: 0, 10: 0}   # heights given
EXTRA = {1: 6, 2: 4, 3: 3, 4: 0, 5: 5, 6: 3, 7: 0, 8: 4, 9: 2, 10: 0}   # edge numbers kept besides the fewest that work
SIDES = ("top", "bottom", "left", "right")


def size(c):
    return 4 if c <= 4 else 5 if c <= 7 else 6


def line(n, side, i):
    """The cells seen from a number on a side, nearest first: column i from the top or bottom, row i from the left
    or right."""
    if side == "top":
        return [r * n + i for r in range(n)]
    if side == "bottom":
        return [r * n + i for r in range(n - 1, -1, -1)]
    if side == "left":
        return [i * n + k for k in range(n)]
    return [i * n + k for k in range(n - 1, -1, -1)]


def seen(heights):
    """How many buildings can be seen along heights, nearest first."""
    count, tallest = 0, 0
    for h in heights:
        if h > tallest:
            count, tallest = count + 1, h
    return count


def solve(n, clues, givens, limit=2, stats=None):
    """How many ways (stopping at limit) the grid can be filled: each height once a row and column, the givens
    ({cell: height}) where they are, and each number in clues ({(side, i): number}) seeing that many buildings. Each
    row and column keeps the orders of 1 to n that its numbers allow, each square the heights still possible for it;
    each trims the other until nothing changes, and the square with fewest heights left is guessed at next. stats, a dict,
    counts the guesses made ("guesses")."""
    orders = list(permutations(range(1, n + 1)))
    lines = []   # (cells, the orders its numbers allow)
    for i in range(n):
        for a, b, cells in (("left", "right", line(n, "left", i)), ("top", "bottom", line(n, "top", i))):
            want_a, want_b = clues.get((a, i)), clues.get((b, i))
            lines.append((cells, [o for o in orders if (want_a is None or seen(o) == want_a)
                                  and (want_b is None or seen(o[::-1]) == want_b)]))
    full = sum(1 << v for v in range(1, n + 1))
    found = [0]

    def go(dom, cands):
        changed = True
        while changed:
            changed = False
            for j, (cells, _all) in enumerate(lines):
                keep = [o for o in cands[j] if all(dom[x] >> o[p] & 1 for p, x in enumerate(cells))]
                if not keep:
                    return False
                if len(keep) != len(cands[j]):
                    cands[j] = keep
                for p, x in enumerate(cells):
                    can = 0
                    for o in keep:
                        can |= 1 << o[p]
                    if dom[x] & ~can:
                        dom[x] &= can
                        changed = True
        best, few = -1, 99
        for x in range(n * n):
            k = bin(dom[x]).count("1")
            if 1 < k < few:
                best, few = x, k
        if best < 0:
            found[0] += 1
            return found[0] >= limit
        if stats is not None:
            stats["guesses"] = stats.get("guesses", 0) + 1
        d = dom[best]
        while d:
            bit = d & -d
            d &= ~bit
            trial = list(dom)
            trial[best] = bit
            if go(trial, list(cands)):
                return True
        return False

    dom = [full] * (n * n)
    for x, v in givens.items():
        dom[x] = 1 << v
    go(dom, [c for _cells, c in lines])
    return found[0]


def make(rnd, c):
    """(n, solution, givens {cell: height}, clues {(side, i): number}): a puzzle with exactly one solution."""
    n = size(c)
    sol = latin.square(rnd, n)
    cells = latin._shuffle(rnd, range(n * n))
    givens = {x: sol[x] for x in cells[:GIVEN[c]]}
    every = {(side, i): seen([sol[x] for x in line(n, side, i)]) for side in SIDES for i in range(n)}
    while solve(n, every, givens) != 1:   # every number isn't always enough: more heights given, one at a time
        x = cells[len(givens)]
        givens[x] = sol[x]
    first, added = cells[:GIVEN[c]], [x for x in cells[GIVEN[c]:] if x in givens]
    added = latin.thin_out(rnd, added, lambda xs: solve(n, every, {x: sol[x] for x in first + xs}) == 1, 0)
    givens = {x: sol[x] for x in first + added}
    keys = list(every)
    fewest = latin.thin_out(rnd, keys, lambda ks: solve(n, {k: every[k] for k in ks}, givens) == 1, 0)
    extra = [k for k in latin._shuffle(rnd, keys) if k not in fewest][:EXTRA[c]]
    return n, sol, givens, {k: every[k] for k in keys if k in fewest or k in extra}


MANY = 2   # guesses past which a puzzle is a level harder than its complexity says


def draw(ctx, box, rnd, c, settings=None, lw=1.0, dpi=300, solve=False, **_opts):
    solve_ = globals()["solve"]   # (the solver: solve here says whether to draw the answer)
    n, sol, givens, clues = make(rnd, c)
    rule_h = 0 if solve else min(box.h * 0.1, dpi * 0.5)
    side = min(box.w, box.h - rule_h) * 0.94
    cs = side / (n + 2)   # the grid, with a square's room on each side for the numbers
    x0 = box.x + (box.w - side) / 2 + cs
    y0 = box.y + rule_h + (box.h - rule_h - side) / 2 + cs
    ctx.save()
    ctx.stroke_style = "#000"
    ctx.line_width = max(1.0, lw * 0.6)
    ctx.begin_path()
    for k in range(1, n):
        ctx.move_to(x0 + k * cs, y0)
        ctx.line_to(x0 + k * cs, y0 + n * cs)
        ctx.move_to(x0, y0 + k * cs)
        ctx.line_to(x0 + n * cs, y0 + k * cs)
    ctx.stroke()
    ctx.line_width = max(2.5, lw * 2.0)
    ctx.stroke_rect(x0, y0, n * cs, n * cs)
    ctx.text_align, ctx.text_baseline = "center", "middle"
    ctx.fill_style = "#000"
    ctx.set_font(cs * 0.5, 700)
    for (where, i), m in clues.items():
        x, y = {"top": (x0 + (i + 0.5) * cs, y0 - cs * 0.5), "bottom": (x0 + (i + 0.5) * cs, y0 + (n + 0.5) * cs),
                "left": (x0 - cs * 0.5, y0 + (i + 0.5) * cs), "right": (x0 + (n + 0.5) * cs, y0 + (i + 0.5) * cs)}[where]
        ctx.fill_text(str(m), x, y)
    ctx.set_font(cs * 0.55, 700)
    for cell, v in givens.items():
        ctx.fill_text(str(v), x0 + (cell % n + 0.5) * cs, y0 + (cell // n + 0.5) * cs)
    if solve:
        ctx.fill_style = "#555"
        ctx.set_font(cs * 0.5, 400)
        for cell, v in enumerate(sol):
            if cell not in givens:
                ctx.fill_text(str(v), x0 + (cell % n + 0.5) * cs, y0 + (cell // n + 0.5) * cs)
    else:
        ctx.fill_style = "#333"
        ctx.set_font(min(dpi * 0.16, rule_h * 0.34), 400)
        text = tr("Write 1 to {n} once in every row and column: the heights of buildings. A number outside "
                  "says how many buildings can be seen from there.").format(n=n)
        ctx.fill_text(latin.rule(text, settings, c, lambda: latin.guesses(solve_, n, clues, givens), MANY),
                      box.x + box.w / 2, box.y + rule_h * 0.4, box.w)
    ctx.restore()
    return {"n": n, "solution": sol, "givens": givens, "clues": {f"{s}{i}": m for (s, i), m in clues.items()}}
