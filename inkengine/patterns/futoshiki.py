"""Futoshiki: a square grid with signs between some of its squares. Every row and column has each number from 1 to n
once, and each sign's point is towards the smaller number: in 3 > 1 and 2 < 4 the point is at 1 and at 2. Some
numbers are given. Every puzzle has exactly one solution (checked by solving it); the answer page fills it in.

Complexity sets the grid and the help: 4 x 4 at 1-3, 5 x 5 at 4-7 and 6 x 6 at 8-10, with fewer numbers given and
fewer signs as it goes up.
"""

from ..i18n import tr
from . import latin

GIVEN = {1: 5, 2: 4, 3: 3, 4: 5, 5: 4, 6: 3, 7: 2, 8: 3, 9: 2, 10: 1}     # numbers given
EXTRA = {1: 6, 2: 4, 3: 2, 4: 6, 5: 4, 6: 2, 7: 0, 8: 4, 9: 2, 10: 0}     # signs kept besides the fewest that work


def size(c):
    return 4 if c <= 3 else 5 if c <= 7 else 6


def pairs(n):
    """Every two squares side by side or one above the other: (a, b) with b to the right of a or under it."""
    out = []
    for r in range(n):
        for k in range(n):
            if k < n - 1:
                out.append((r * n + k, r * n + k + 1))
            if r < n - 1:
                out.append((r * n + k, (r + 1) * n + k))
    return out


def solve(n, signs, givens, limit=2, stats=None):
    """How many ways (stopping at limit) the grid can be filled: each number once a row and column, the givens
    ({cell: value}) where they are, and for each (a, b) in signs a bigger number in a than in b. Each square keeps
    the numbers it can still have; filling one takes its number from its row and column, each sign trims both its
    squares, and the square with fewest numbers left is guessed at next. stats, a dict,
    counts the guesses made ("guesses")."""
    cells = n * n
    full = sum(1 << v for v in range(1, n + 1))
    peers = [[r * n + j for j in range(n) if j != k] + [i * n + k for i in range(n) if i != r]
             for r, k in (divmod(x, n) for x in range(cells))]

    def tidy(dom):
        changed = True
        while changed:
            changed = False
            for x in range(cells):
                d = dom[x]
                if d & (d - 1) == 0:   # one number left: not in its row or column
                    for p in peers[x]:
                        if dom[p] & d:
                            dom[p] &= ~d
                            if not dom[p]:
                                return False
                            changed = True
            for a, b in signs:
                lo = dom[b] & -dom[b]                   # b's smallest: a is bigger than it
                hi = 1 << (dom[a].bit_length() - 1)     # a's biggest: b is smaller than it
                na, nb = dom[a] & ~(lo * 2 - 1), dom[b] & (hi - 1)
                if not na or not nb:
                    return False
                if na != dom[a] or nb != dom[b]:
                    dom[a], dom[b] = na, nb
                    changed = True
        return True

    found = [0]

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

    dom = [full] * cells
    for x, v in givens.items():
        dom[x] = 1 << v
    go(dom)
    return found[0]


def make(rnd, c):
    """(n, solution, givens {cell: value}, signs [(bigger, smaller)]): a puzzle with exactly one solution."""
    n = size(c)
    sol = latin.square(rnd, n)
    cells = latin._shuffle(rnd, range(n * n))
    givens = {x: sol[x] for x in cells[:GIVEN[c]]}
    every = [(a, b) if sol[a] > sol[b] else (b, a) for a, b in pairs(n)]
    while solve(n, every, givens) != 1:   # every sign isn't always enough: more numbers given, one at a time
        x = cells[len(givens)]
        givens[x] = sol[x]
    first, added = cells[:GIVEN[c]], [x for x in cells[GIVEN[c]:] if x in givens]
    added = latin.thin_out(rnd, added, lambda xs: solve(n, every, {x: sol[x] for x in first + xs}) == 1, 0)
    givens = {x: sol[x] for x in first + added}   # and those no longer needed taken away again
    fewest = latin.thin_out(rnd, every, lambda signs: solve(n, signs, givens) == 1, 0)
    extra = [s for s in latin._shuffle(rnd, every) if s not in fewest][:EXTRA[c]]
    signs = [s for s in every if s in fewest or s in extra]
    return n, sol, givens, signs


MANY = 20   # guesses past which a puzzle is a level harder than its complexity says


def draw(ctx, box, rnd, c, settings=None, lw=1.0, dpi=300, solve=False, **_opts):
    solve_ = globals()["solve"]   # (the solver: solve here says whether to draw the answer)
    n, sol, givens, signs = make(rnd, c)
    rule_h = 0 if solve else min(box.h * 0.1, dpi * 0.5)
    side = min(box.w, box.h - rule_h) * 0.94
    cs = side / (n + (n - 1) * 0.5)   # squares, with half a square between them for the signs
    gap = cs * 0.5
    x0, y0 = box.x + (box.w - side) / 2, box.y + rule_h + (box.h - rule_h - side) / 2

    def corner(cell):
        r, k = divmod(cell, n)
        return x0 + k * (cs + gap), y0 + r * (cs + gap)
    ctx.save()
    ctx.stroke_style, ctx.line_width = "#000", max(1.5, lw * 1.2)
    for cell in range(n * n):
        x, y = corner(cell)
        ctx.stroke_rect(x, y, cs, cs)
    ctx.line_width, ctx.line_cap, ctx.line_join = max(2.0, lw * 1.4), "round", "round"
    h = gap * 0.32   # half the sign's height
    ctx.begin_path()
    for big, small in signs:   # each sign as two strokes, its point towards the smaller number
        a, b = min(big, small), max(big, small)
        xa, ya = corner(a)
        point = 1 if small == b else -1   # +1: points right (or down), towards b
        if b == a + 1:         # side by side
            cx, cy = xa + cs + gap / 2, ya + cs / 2
            ctx.move_to(cx - point * h * 0.7, cy - h)
            ctx.line_to(cx + point * h * 0.7, cy)
            ctx.line_to(cx - point * h * 0.7, cy + h)
        else:                  # one above the other
            cx, cy = xa + cs / 2, ya + cs + gap / 2
            ctx.move_to(cx - h, cy - point * h * 0.7)
            ctx.line_to(cx, cy + point * h * 0.7)
            ctx.line_to(cx + h, cy - point * h * 0.7)
    ctx.stroke()
    ctx.text_align, ctx.text_baseline = "center", "middle"
    ctx.set_font(cs * 0.55, 700)
    ctx.fill_style = "#000"
    for cell, v in givens.items():
        x, y = corner(cell)
        ctx.fill_text(str(v), x + cs / 2, y + cs / 2)
    if solve:
        ctx.fill_style = "#555"
        ctx.set_font(cs * 0.5, 400)
        for cell, v in enumerate(sol):
            if cell not in givens:
                x, y = corner(cell)
                ctx.fill_text(str(v), x + cs / 2, y + cs / 2)
    else:
        ctx.fill_style = "#333"
        ctx.set_font(min(dpi * 0.16, rule_h * 0.34), 400)
        text = tr("Write 1 to {n} once in every row and column. Each sign points to the smaller number.").format(n=n)
        ctx.fill_text(latin.rule(text, settings, c, lambda: latin.guesses(solve_, n, signs, givens), MANY),
                      box.x + box.w / 2, box.y + rule_h * 0.4, box.w)
    ctx.restore()
    return {"n": n, "solution": sol, "givens": givens, "signs": signs}
