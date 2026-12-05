"""Number path: a square grid to fill with the numbers from 1 to the number of squares, so that each number touches
the next one, side by side or corner to corner. Some numbers are given, always the first and the last. Every
puzzle has exactly one solution (checked by solving it); the answer page fills it in and draws the path.

Complexity sets the grid and the help: 4 x 4 at 1-2, 5 x 5 at 3-4, 6 x 6 at 5-7 and 7 x 7 at 8-10, with fewer numbers
given as it goes up.
"""

from ..i18n import tr
from ..rng import pick
from . import latin
from .calcudoku import _shuffle

MANY = 1500   # guesses past which a puzzle is a level harder than its complexity says
KEEP = {1: 0.55, 2: 0.45, 3: 0.5, 4: 0.4, 5: 0.45, 6: 0.38, 7: 0.32, 8: 0.4, 9: 0.36, 10: 0.32}   # share given, at least


def size(c):
    return 4 if c <= 2 else 5 if c <= 4 else 6 if c <= 7 else 7


def neighbours(n):
    """Each square's neighbours, side by side or corner to corner."""
    return [[(r + dr) * n + k + dk for dr in (-1, 0, 1) for dk in (-1, 0, 1)
             if (dr or dk) and 0 <= r + dr < n and 0 <= k + dk < n] for r, k in (divmod(x, n) for x in range(n * n))]


def path(rnd, n):
    """A path through every square once, each step to a neighbour: the squares in order. Each step goes where fewest
    ways on are left (ties at random), and steps back when it's stuck."""
    near = neighbours(n)
    seen = [False] * (n * n)
    out = []

    def onward(x):
        return sum(not seen[y] for y in near[x])

    def go(x):
        seen[x] = True
        out.append(x)
        if len(out) == n * n:
            return True
        nxt = _shuffle(rnd, [y for y in near[x] if not seen[y]])
        nxt.sort(key=onward)
        for y in nxt:
            if go(y):
                return True
        seen[x] = False
        out.pop()
        return False
    go(pick(rnd, n * n))
    return out


def solve(n, givens, limit=2, stats=None, budget=None):
    """How many ways (stopping at limit) the numbers 1 to n * n can be placed, each touching the next, with givens
    ({number: square}) where they are. It follows the path from 1, never more steps from a given number than the
    numbers between allow. stats, a dict, counts the squares where it had more than one way on ("guesses"). With a
    budget, a search taking more steps than that stops and answers limit, as if it had found that many."""
    total = n * n
    near = neighbours(n)
    where = dict(givens)
    taken = set(where.values())
    upcoming = sorted(where)
    found = [0]
    used = [False] * total
    steps = [0]

    def far(a, b):
        ra, ka = divmod(a, n)
        rb, kb = divmod(b, n)
        return max(abs(ra - rb), abs(ka - kb))

    def go(num, x):
        if num == total:
            found[0] += 1
            return found[0] >= limit
        nxt = num + 1
        if nxt in where:
            y = where[nxt]
            return y in near[x] and not used[y] and step(nxt, y)
        later = next((g for g in upcoming if g > nxt), None)
        options = [y for y in near[x] if not used[y] and y not in taken
                   and (later is None or far(y, where[later]) <= later - nxt)]
        if len(options) > 1 and stats is not None:
            stats["guesses"] = stats.get("guesses", 0) + 1
        for y in options:
            if step(nxt, y):
                return True
        return False

    def open_to(z, head):
        """Squares next to z the path can still come in or go out by: empty ones, given ones not yet reached,
        and the path's head."""
        return sum(1 for w in near[z] if w == head or not used[w])

    def step(num, y):
        steps[0] += 1
        if budget is not None and steps[0] > budget:
            found[0] = limit
            return True
        used[y] = True
        # a square still to fill sits in the middle of the path (the last number is given), so it needs two ways in
        # or out: if a neighbour of the new head now has fewer, this way is a dead end
        done = all(open_to(z, y) >= 2 for z in near[y] if not used[z] and z not in taken) and go(num, y)
        used[y] = False
        return done

    if 1 in where:
        step(1, where[1])
    else:
        for x in range(total):
            if x not in taken and step(1, x):
                break
    return found[0]


def make(rnd, c):
    """(n, the squares in order, givens {number: square}): a puzzle with exactly one solution."""
    n = size(c)
    order = path(rnd, n)
    every = {k + 1: x for k, x in enumerate(order)}
    keep = max(2, int(KEEP[c] * n * n + 0.5))
    middle = list(range(2, n * n))   # 1 and the last are always given

    def unique(nums):   # (a check too long to finish keeps the number: the puzzle stays one a child can do)
        return solve(n, {k: every[k] for k in [1, n * n] + nums}, budget=20000) == 1
    left = latin.thin_out(rnd, middle, unique, keep - 2)
    return n, order, {k: every[k] for k in sorted([1, n * n] + left)}


def draw(ctx, box, rnd, c, settings=None, lw=1.0, dpi=300, solve=False, **_opts):
    solve_ = globals()["solve"]   # (the solver: solve here says whether to draw the answer)
    n, order, givens = make(rnd, c)
    rule_h = 0 if solve else min(box.h * 0.1, dpi * 0.5)
    side = min(box.w, box.h - rule_h) * 0.94
    cs = side / n
    x0, y0 = box.x + (box.w - side) / 2, box.y + rule_h + (box.h - rule_h - side) / 2

    def centre(x):
        return x0 + (x % n + 0.5) * cs, y0 + (x // n + 0.5) * cs
    ctx.save()
    ctx.stroke_style = "#000"
    ctx.line_width = max(1.0, lw * 0.6)
    ctx.begin_path()
    for k in range(1, n):
        ctx.move_to(x0 + k * cs, y0)
        ctx.line_to(x0 + k * cs, y0 + side)
        ctx.move_to(x0, y0 + k * cs)
        ctx.line_to(x0 + side, y0 + k * cs)
    ctx.stroke()
    ctx.line_width = max(2.5, lw * 2.0)
    ctx.stroke_rect(x0, y0, side, side)
    if solve:   # the path, faint, under the numbers
        ctx.save()
        ctx.stroke_style, ctx.line_width = "#ccc", max(2.0, cs * 0.06)
        ctx.line_cap, ctx.line_join = "round", "round"
        ctx.begin_path()
        ctx.move_to(*centre(order[0]))
        for x in order[1:]:
            ctx.line_to(*centre(x))
        ctx.stroke()
        ctx.restore()
    ctx.text_align, ctx.text_baseline = "center", "middle"
    fs = cs * (0.45 if n * n < 100 else 0.38)
    ctx.set_font(fs, 700)
    ctx.fill_style = "#000"
    for num, x in givens.items():
        ctx.fill_text(str(num), *centre(x))
    if solve:
        ctx.fill_style = "#555"
        ctx.set_font(fs * 0.95, 400)
        shown = set(givens)
        for k, x in enumerate(order):
            if k + 1 not in shown:
                ctx.fill_text(str(k + 1), *centre(x))
    else:
        ctx.fill_style = "#333"
        ctx.set_font(min(dpi * 0.16, rule_h * 0.34), 400)
        text = tr("Write the numbers from 1 to {n} so that each one touches the next, side by side or corner to "
                  "corner.").format(n=n * n)
        ctx.fill_text(latin.rule(text, settings, c, lambda: latin.guesses(solve_, n, givens), MANY),
                      box.x + box.w / 2, box.y + rule_h * 0.4, box.w)
    ctx.restore()
    return {"n": n, "order": order, "givens": givens}
