"""Killer sudoku: a sudoku with no numbers (or few) given, its squares in cages instead. Every row, column and box
has each number once, and the numbers in a cage add up to the small number in its corner, none of them twice.
Every puzzle has exactly one solution (checked by solving it); the answer page fills it in.

Complexity sets the grid and the help: 6 x 6 (boxes of 2 x 3) at 1-5 and 9 x 9 at 6-10, with fewer numbers given
as it goes up, and none at 5, 9 and 10.
"""

from itertools import combinations

from ..i18n import tr
from . import latin
from .calcudoku import _shuffle
from ..rng import pick

MANY = 20   # guesses past which a puzzle is a level harder than its complexity says
GIVEN = {1: 8, 2: 6, 3: 4, 4: 2, 5: 0, 6: 12, 7: 8, 8: 4, 9: 0, 10: 0}


def shape(c):
    """(n, box rows, box columns)."""
    return (6, 2, 3) if c <= 5 else (9, 3, 3)


def units(n, br, bc):
    """Every row, column and box, as lists of cells."""
    rows = [[r * n + k for k in range(n)] for r in range(n)]
    cols = [[r * n + k for r in range(n)] for k in range(n)]
    boxes = [[(R + r) * n + K + k for r in range(br) for k in range(bc)] for R in range(0, n, br) for K in range(0, n, bc)]
    return rows + cols + boxes


def solution(rnd, n, br, bc):
    """A full grid filled in at random: each number once in every row, column and box."""
    box = [(x // n) // br * (n // bc) + (x % n) // bc for x in range(n * n)]
    grid = [0] * (n * n)
    rows, cols, boxes = [set() for _ in range(n)], [set() for _ in range(n)], [set() for _ in range(n)]

    def go(x):
        if x == n * n:
            return True
        r, k, b = x // n, x % n, box[x]
        for v in _shuffle(rnd, range(1, n + 1)):
            if v not in rows[r] and v not in cols[k] and v not in boxes[b]:
                grid[x] = v
                rows[r].add(v), cols[k].add(v), boxes[b].add(v)
                if go(x + 1):
                    return True
                rows[r].discard(v), cols[k].discard(v), boxes[b].discard(v)
        grid[x] = 0
        return False
    go(0)
    return grid


def cages(rnd, n, sol, most):
    """The grid split into cages of joined squares, up to most squares each and no number twice in one, few of
    them a single square: a list of sorted cell lists."""
    owner = [-1] * (n * n)
    out = []
    for seed in _shuffle(rnd, range(n * n)):
        if owner[seed] >= 0:
            continue
        want = 2 + pick(rnd, most - 1)
        cage, used = [seed], {sol[seed]}
        owner[seed] = len(out)
        while len(cage) < want:
            edge = sorted({r * n + k for cell in cage for r, k in ((cell // n + dr, cell % n + dk)
                           for dr, dk in ((1, 0), (-1, 0), (0, 1), (0, -1))) if 0 <= r < n and 0 <= k < n
                           and owner[r * n + k] < 0 and sol[r * n + k] not in used})
            if not edge:
                break
            nxt = edge[pick(rnd, len(edge))]
            owner[nxt] = len(out)
            cage.append(nxt)
            used.add(sol[nxt])
        out.append(sorted(cage))
    return out


def _sums(n):
    """{(size, total): [bit masks of the numbers that can make it, no number twice]}."""
    out = {}
    for k in range(1, n + 1):
        for combo in combinations(range(1, n + 1), k):
            out.setdefault((k, sum(combo)), []).append(sum(1 << v for v in combo))
    return out


def solve(n, br, bc, cage_list, totals, givens, limit=2, stats=None):
    """How many ways (stopping at limit) the grid can be filled: each number once a row, column and box, and each
    cage's numbers different and adding up to its total. Each square keeps the numbers it can still have; a number
    filled in is taken from its row, column, box and cage, a number with one place left in a unit goes there, and a
    cage keeps only the numbers of the sets that make its total from what its squares still allow. Then the square
    with fewest numbers left is guessed at. stats, a dict, counts the guesses made ("guesses")."""
    cells = n * n
    unit_list = units(n, br, bc) + [list(c) for c in cage_list]
    peers = [set() for _ in range(cells)]
    for u in unit_list:
        for x in u:
            peers[x].update(u)
    for x in range(cells):
        peers[x].discard(x)
    peers = [sorted(p) for p in peers]
    sets = _sums(n)
    cage_sets = [sets.get((len(cg), t), []) for cg, t in zip(cage_list, totals)]
    house = units(n, br, bc)
    found = [0]

    def tidy(dom):
        changed = True
        while changed:
            changed = False
            for x in range(cells):
                d = dom[x]
                if d & (d - 1) == 0:
                    for p in peers[x]:
                        if dom[p] & d:
                            dom[p] &= ~d
                            if not dom[p]:
                                return False
                            changed = True
            for u in house:   # a number with one place left in a row, column or box
                for v in range(1, n + 1):
                    bit = 1 << v
                    where = [x for x in u if dom[x] & bit]
                    if not where:
                        return False
                    if len(where) == 1 and dom[where[0]] != bit:
                        dom[where[0]] = bit
                        changed = True
            for cg, options in zip(cage_list, cage_sets):
                have = 0
                fixed = 0
                for x in cg:
                    have |= dom[x]
                    if dom[x] & (dom[x] - 1) == 0:
                        fixed |= dom[x]
                ok = 0
                for m in options:
                    if m & fixed == fixed and m & ~have == 0:
                        ok |= m
                if not ok:
                    return False
                for x in cg:
                    if dom[x] & ~ok:
                        dom[x] &= ok
                        if not dom[x]:
                            return False
                        changed = True
        return True

    def go(dom):
        if not tidy(dom):
            return False
        best, few = -1, 99
        for x in range(cells):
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
            if go(trial):
                return True
        return False

    full = sum(1 << v for v in range(1, n + 1))
    dom = [full] * cells
    for x, v in givens.items():
        dom[x] = 1 << v
    go(dom)
    return found[0]


def make(rnd, c):
    """(n, box rows, box columns, solution, cages, totals, givens {cell: value}): exactly one solution."""
    n, br, bc = shape(c)
    sol = solution(rnd, n, br, bc)
    cl = cages(rnd, n, sol, 4 if n == 6 else 5)
    totals = [sum(sol[x] for x in cg) for cg in cl]
    cells = _shuffle(rnd, range(n * n))
    givens = {x: sol[x] for x in cells[:GIVEN[c]]}
    while solve(n, br, bc, cl, totals, givens) != 1:   # the cages aren't always enough: numbers given, one at a time
        x = cells[len(givens)]
        givens[x] = sol[x]
    first, added = cells[:GIVEN[c]], [x for x in cells[GIVEN[c]:] if x in givens]
    added = latin.thin_out(rnd, added, lambda xs: solve(n, br, bc, cl, totals, {x: sol[x] for x in first + xs}) == 1, 0)
    givens = {x: sol[x] for x in first + added}
    return n, br, bc, sol, cl, totals, givens


def _cage_lines(ctx, n, cs, x0, y0, of, d):
    """Each cage's outline, dashed, d inside its squares' edges, turning in its corners."""
    def same(r, k, r2, k2):
        return 0 <= r2 < n and 0 <= k2 < n and of[r * n + k] == of[r2 * n + k2]
    ctx.begin_path()
    for r in range(n):
        for k in range(n):
            left, top = x0 + k * cs, y0 + r * cs
            for dr, dk in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                if same(r, k, r + dr, k + dk):
                    continue
                # the side runs along (sr, sk), left to right or top to bottom: its two ends reach into the
                # neighbours either way, or stop short
                sr, sk = (0, 1) if dr else (1, 0)
                ends = []
                for s in (-1, 1):
                    if not same(r, k, r + s * sr, k + s * sk):
                        ends.append(-d)    # the cage turns here: stop d short of the corner (a convex corner)
                    elif same(r, k, r + s * sr + dr, k + s * sk + dk):
                        ends.append(d)     # the cage goes round the corner: go d beyond it (a concave corner)
                    else:
                        ends.append(0)     # the side goes on into the next square
                if dr:   # a top or bottom side
                    y = top + (d if dr < 0 else cs - d)
                    ctx.move_to(left - ends[0], y)
                    ctx.line_to(left + cs + ends[1], y)
                else:    # a left or right side
                    x = left + (d if dk < 0 else cs - d)
                    ctx.move_to(x, top - ends[0])
                    ctx.line_to(x, top + cs + ends[1])
    ctx.stroke()


def draw(ctx, box, rnd, c, settings=None, lw=1.0, dpi=300, solve=False, **_opts):
    solve_ = globals()["solve"]   # (the solver: solve here says whether to draw the answer)
    n, br, bc, sol, cl, totals, givens = make(rnd, c)
    rule_h = 0 if solve else min(box.h * 0.1, dpi * 0.5)
    side = min(box.w, box.h - rule_h) * 0.94
    cs = side / n
    x0, y0 = box.x + (box.w - side) / 2, box.y + rule_h + (box.h - rule_h - side) / 2
    of = [0] * (n * n)
    for i, cg in enumerate(cl):
        for x in cg:
            of[x] = i
    ctx.save()
    ctx.stroke_style, ctx.line_cap = "#000", "square"
    for k in range(n + 1):   # thin lines, thicker between boxes and round the grid
        for vertical, step in ((True, bc), (False, br)):
            ctx.line_width = max(2.5, lw * 2.0) if k in (0, n) else max(2.0, lw * 1.4) if k % step == 0 else max(1.0, lw * 0.35)
            ctx.begin_path()
            if vertical:
                ctx.move_to(x0 + k * cs, y0)
                ctx.line_to(x0 + k * cs, y0 + side)
            else:
                ctx.move_to(x0, y0 + k * cs)
                ctx.line_to(x0 + side, y0 + k * cs)
            ctx.stroke()
    ctx.save()
    ctx.line_width, ctx.line_cap = max(1.0, lw * 0.6), "butt"
    ctx.stroke_style = "#444"
    ctx.line_dash = (cs * 0.06, cs * 0.05)
    _cage_lines(ctx, n, cs, x0, y0, of, cs * 0.08)
    ctx.restore()
    ctx.fill_style = "#000"
    ctx.text_align, ctx.text_baseline = "left", "top"
    ctx.set_font(cs * 0.2, 700)
    for cg, t in zip(cl, totals):   # each total in its cage's first square, inside the dashed line
        ctx.fill_text(str(t), x0 + (cg[0] % n) * cs + cs * 0.12, y0 + (cg[0] // n) * cs + cs * 0.11)
    ctx.text_align, ctx.text_baseline = "center", "middle"
    ctx.set_font(cs * 0.5, 700)
    for x, v in givens.items():
        ctx.fill_text(str(v), x0 + (x % n + 0.5) * cs, y0 + (x // n + 0.56) * cs)
    if solve:
        ctx.fill_style = "#555"
        ctx.set_font(cs * 0.48, 400)
        for x, v in enumerate(sol):
            if x not in givens:
                ctx.fill_text(str(v), x0 + (x % n + 0.5) * cs, y0 + (x // n + 0.56) * cs)
    else:
        ctx.fill_style = "#333"
        ctx.set_font(min(dpi * 0.16, rule_h * 0.34), 400)
        text = tr("Write 1 to {n} once in every row, column and box. The numbers in a dashed cage add up to its "
                  "small number, none of them twice.").format(n=n)
        ctx.fill_text(latin.rule(text, settings, c, lambda: latin.guesses(solve_, n, br, bc, cl, totals, givens), MANY),
                      box.x + box.w / 2, box.y + rule_h * 0.4, box.w)
    ctx.restore()
    return {"n": n, "solution": sol, "cages": cl, "totals": totals, "givens": givens}
