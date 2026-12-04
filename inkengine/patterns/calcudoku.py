"""Calcudoku: a square grid of cages. Every row and column has each number from 1 to n once, and the numbers in each
cage make the number in its corner with its sign: 7+ adds up to 7, 2− is one number take away the other, 12× multiplies
to 12, 3÷ is one divided by the other. A cage of one square gives its number away. Every puzzle has exactly one
solution (checked by solving it); the answer page fills it in.

Complexity sets the grid and the signs: 3 x 3 with adding only at 1-2, 4 x 4 adding and taking away at 3-4, 5 x 5
with times at 5-7, and 6 x 6 with all four at 8-10.
"""

from ..i18n import tr
from ..rng import pick

ADD, SUB, MUL, DIV = "+", "−", "×", "÷"


def size_ops(c):
    """(n, signs) at complexity c."""
    if c <= 2:
        return 3, (ADD,)
    if c <= 4:
        return 4, (ADD, SUB)
    if c <= 7:
        return 5, (ADD, SUB, MUL)
    return 6, (ADD, SUB, MUL, DIV)


def _shuffle(rnd, items):
    items = list(items)
    for i in range(len(items) - 1, 0, -1):
        j = pick(rnd, i + 1)
        items[i], items[j] = items[j], items[i]
    return items


def latin(rnd, n):
    """A random n x n Latin square of 1..n, as a flat list."""
    rows, cols, syms = _shuffle(rnd, range(n)), _shuffle(rnd, range(n)), _shuffle(rnd, range(1, n + 1))
    return [syms[(rows[r] + cols[k]) % n] for r in range(n) for k in range(n)]


def cages(rnd, n, most):
    """The grid split into cages of joined squares, up to most squares each: a list of sorted cell lists."""
    owner = [-1] * (n * n)
    out = []
    for seed in _shuffle(rnd, range(n * n)):
        if owner[seed] >= 0:
            continue
        want = 1 + pick(rnd, most) if most > 1 else 1
        if want == 1 and pick(rnd, 3):   # few cages of one square: they give a number away
            want = 2
        cage = [seed]
        owner[seed] = len(out)
        while len(cage) < want:
            edge = [(r * n + k) for cell in cage for r, k in ((cell // n + dr, cell % n + dk)
                    for dr, dk in ((1, 0), (-1, 0), (0, 1), (0, -1))) if 0 <= r < n and 0 <= k < n
                    and owner[r * n + k] < 0]
            if not edge:
                break
            nxt = edge[pick(rnd, len(edge))]
            owner[nxt] = len(out)
            cage.append(nxt)
        out.append(sorted(cage))
    return out


def sign_for(rnd, vals, signs):
    """(sign, target) for a cage holding vals: one square has no sign; take away and divide only for two squares,
    and divide only when it comes out whole."""
    if len(vals) == 1:
        return "", vals[0]
    a, b = max(vals), min(vals)
    can = [s for s in signs if s in (ADD, MUL) or (len(vals) == 2 and (s == SUB or (s == DIV and a % b == 0)))]
    s = can[pick(rnd, len(can))]
    if s == ADD:
        return s, sum(vals)
    if s == SUB:
        return s, a - b
    if s == DIV:
        return s, a // b
    p = 1
    for v in vals:
        p *= v
    return s, p


def _fits(vals, sign, target, left):
    """Whether a cage's values so far can still make its target, with left squares still empty."""
    if left:
        if sign == ADD:
            return sum(vals) + left <= target   # each empty square adds at least 1
        if sign == MUL:
            p = 1
            for v in vals:
                p *= v
            return target % p == 0
        return True
    if sign == "":
        return vals[0] == target
    if sign == ADD:
        return sum(vals) == target
    if sign == SUB:
        return abs(vals[0] - vals[1]) == target
    if sign == DIV:
        a, b = max(vals), min(vals)
        return a == b * target
    p = 1
    for v in vals:
        p *= v
    return p == target


def count_solutions(n, cage_list, rules, limit=2):
    """How many ways the grid can be filled (stopping at limit): rules[i] is cage i's (sign, target)."""
    of = [0] * (n * n)
    for i, cage in enumerate(cage_list):
        for cell in cage:
            of[cell] = i
    grid = [0] * (n * n)
    rows = [set() for _ in range(n)]
    cols = [set() for _ in range(n)]
    found = [0]

    def ok(cell):
        i = of[cell]
        cage = cage_list[i]
        vals = [grid[x] for x in cage if grid[x]]
        return _fits(vals, rules[i][0], rules[i][1], len(cage) - len(vals))

    def go(cell):
        if cell == n * n:
            found[0] += 1
            return found[0] >= limit
        r, k = divmod(cell, n)
        for v in range(1, n + 1):
            if v in rows[r] or v in cols[k]:
                continue
            grid[cell] = v
            rows[r].add(v)
            cols[k].add(v)
            if ok(cell) and go(cell + 1):
                return True
            grid[cell] = 0
            rows[r].discard(v)
            cols[k].discard(v)
        return False
    go(0)
    return found[0]


def make(rnd, c):
    """(n, solution, cage list, rules): a puzzle with exactly one solution."""
    n, signs = size_ops(c)
    sol = latin(rnd, n)
    most = 2 if n == 3 else 3 if n <= 5 else 4
    for attempt in range(400):
        cl = cages(rnd, n, most if attempt < 200 else max(2, most - 1))
        rules = [sign_for(rnd, [sol[x] for x in cage], signs) for cage in cl]
        if count_solutions(n, cl, rules) == 1:
            return n, sol, cl, rules
        if attempt % 50 == 49:
            sol = latin(rnd, n)
    # (never reached in practice: cages of one square each always have one solution)
    cl = [[i] for i in range(n * n)]
    return n, sol, cl, [("", v) for v in sol]


def draw(ctx, box, rnd, c, settings=None, lw=1.0, dpi=300, solve=False, **_opts):
    n, sol, cl, rules = make(rnd, c)
    rule_h = 0 if solve else min(box.h * 0.1, dpi * 0.5)
    side = min(box.w, box.h - rule_h) * 0.94
    cs = side / n
    x0, y0 = box.x + (box.w - side) / 2, box.y + rule_h + (box.h - rule_h - side) / 2
    of = [0] * (n * n)
    for i, cage in enumerate(cl):
        for cell in cage:
            of[cell] = i
    ctx.save()
    ctx.stroke_style, ctx.line_cap = "#000", "square"
    ctx.line_width = max(1.0, lw * 0.35)   # thin lines inside cages
    ctx.begin_path()
    for k in range(1, n):
        ctx.move_to(x0 + k * cs, y0)
        ctx.line_to(x0 + k * cs, y0 + side)
        ctx.move_to(x0, y0 + k * cs)
        ctx.line_to(x0 + side, y0 + k * cs)
    ctx.stroke()
    ctx.line_width = max(2.0, lw * 1.6)    # thick lines between cages, and round the grid
    ctx.begin_path()
    for r in range(n):
        for k in range(n):
            cell = r * n + k
            if k < n - 1 and of[cell] != of[cell + 1]:
                ctx.move_to(x0 + (k + 1) * cs, y0 + r * cs)
                ctx.line_to(x0 + (k + 1) * cs, y0 + (r + 1) * cs)
            if r < n - 1 and of[cell] != of[cell + n]:
                ctx.move_to(x0 + k * cs, y0 + (r + 1) * cs)
                ctx.line_to(x0 + (k + 1) * cs, y0 + (r + 1) * cs)
    ctx.stroke()
    ctx.line_width = max(2.5, lw * 2.0)
    ctx.stroke_rect(x0, y0, side, side)
    ctx.fill_style = "#000"
    ctx.text_align, ctx.text_baseline = "left", "top"
    ctx.set_font(cs * 0.2, 700)
    for cage, (sign, target) in zip(cl, rules):   # each cage's number and sign in its first square's corner
        first = cage[0]
        ctx.fill_text(f"{target}{sign}", x0 + (first % n) * cs + cs * 0.07, y0 + (first // n) * cs + cs * 0.06)
    if solve:
        ctx.fill_style = "#555"
        ctx.text_align, ctx.text_baseline = "center", "alphabetic"
        ctx.set_font(cs * 0.5, 400)
        for cell, v in enumerate(sol):
            ctx.fill_text(str(v), x0 + (cell % n + 0.5) * cs, y0 + (cell // n + 0.62) * cs + cs * 0.12)
    else:
        ctx.fill_style = "#333"
        ctx.text_align, ctx.text_baseline = "center", "middle"
        ctx.set_font(min(dpi * 0.16, rule_h * 0.34), 400)
        text = tr("Write 1 to {n} once in every row and column. Each cage makes its number with its sign.").format(n=n)
        from . import latin   # (latin takes calcudoku's shuffle: imported here, not at the top)
        ctx.fill_text(latin.rule(text, settings, c), box.x + box.w / 2, box.y + rule_h * 0.4, box.w)
    ctx.restore()
    return {"n": n, "solution": sol, "cages": cl, "rules": rules}
