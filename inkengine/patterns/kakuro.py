"""Kakuro (cross sums): fill the white squares with 1 to 9 so each run adds up to its clue, with no
number repeated in a run. A few squares come filled in as starters.

A layout of white and black squares is laid out with 180-degree symmetry (no run of one square, all
white squares joined up) and filled with digits that don't repeat in any run; the runs' sums become
the clues. Sums alone almost never pin down one filling: any 2 x 2 block of white squares can trade
+1/-1 round its corners without changing a sum. So where the solver still finds two fillings, a
square they disagree on is printed as a starter, until only one filling fits; then each starter is
taken back if the puzzle still comes out one way without it. Easier settings keep a few more.
Complexity sets the grid: 4 x 4 white squares at 1 up to 8 x 8 at 10.

Two puzzle engines (engine.py) make kakuros: engine 1 as Inkline 6.6 did (projects saved before 7.0), whose search
breaks ties in the order a Python set happens to hold the squares; and engine 2 (7.0 on), the same in every other step,
with ties going to the first square in reading order, so it depends on nothing about Python's sets and the Rust module
(kakuro.rs) makes exactly the same puzzle, about 20 times faster.

Cells are (row, col) on the whole grid, clue row and column included; masks are digit sets over bits
1..9, as in sudoku.py.
"""

from functools import lru_cache
from itertools import combinations

from .. import engine, rng
from ..fast import fn as _fast
from ..rng import pick, remembered
from ..i18n import tr

_fast_make = _fast("kakuro_make")   # engine 2's maker in Rust (rust/inkline_fast, kakuro.rs), or None

INSTRUCTIONS = "Fill each white square with 1 to 9 so every run adds up to its clue. No number repeats in a run."


def size(c):
    """White-square grid side: 4 at complexity 1, 8 at 10."""
    return 4 + round((max(1, min(10, c)) - 1) * 4 / 9)


def _combo_masks():
    masks = {}
    for k in range(1, 10):
        for combo in combinations(range(1, 10), k):
            masks.setdefault((k, sum(combo)), []).append(sum(1 << d for d in combo))
    return masks


_COMBOS = _combo_masks()
_BITS = [bin(m).count("1") for m in range(1024)]                          # how many digits a mask holds
_DIGITS = [[d for d in range(1, 10) if m & (1 << d)] for m in range(1024)]   # and which, smallest first


@lru_cache(maxsize=None)
def _allowed(k, rest, used):
    """Digits that can still go in a run with k squares left to fill, adding up to rest, given the
    digits already in it (used)."""
    out = 0
    for m in _COMBOS.get((k, rest), ()):
        if not m & used:
            out |= m
    return out


@lru_cache(maxsize=None)
def _open(k, rest, used):
    """The digits a run can still take: _allowed less those already in it."""
    return _allowed(k, rest, used) & ~used


def _runs(white, N):
    """The across and down runs: lists of [(r, c), ...] of two squares or more, with the clue square
    just before each run."""
    runs = []
    for across in (True, False):
        for a in range(N):
            run = []
            for b in range(N + 1):
                r, c = (a, b) if across else (b, a)
                if b < N and white[r][c]:
                    run.append((r, c))
                else:
                    if len(run) >= 2:
                        runs.append((across, run))
                    run = []
    return runs


def _tidy(white, n, least=0.45):
    """Make a layout valid in place: no lone squares (every white square sits in an across and a down
    run of 2 or more), keeping the 180-degree symmetry. True if what's left is joined up, big enough
    and has no run longer than 9 squares."""
    N = n + 1
    changed = True
    while changed:
        changed = False
        for r in range(1, N):
            for c in range(1, N):
                if not white[r][c]:
                    continue
                h = (c > 1 and white[r][c - 1]) or (c < n and white[r][c + 1])
                v = (r > 1 and white[r - 1][c]) or (r < n and white[r + 1][c])
                if not (h and v):
                    white[r][c] = white[N - r][N - c] = False
                    changed = True
    cells = [(r, c) for r in range(N) for c in range(N) if white[r][c]]
    if len(cells) < n * n * least:
        return False
    seen, todo = {cells[0]}, [cells[0]]   # all joined up
    while todo:
        r, c = todo.pop()
        for q in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if q not in seen and 0 <= q[0] < N and 0 <= q[1] < N and white[q[0]][q[1]]:
                seen.add(q)
                todo.append(q)
    return len(seen) == len(cells) and all(len(run) <= 9 for _a, run in _runs(white, N))


def _layout(rnd, n):
    """A symmetric layout on an (n+1) x (n+1) grid whose first row and column are clue squares."""
    N = n + 1
    for _attempt in range(200):
        white = [[r > 0 and c > 0 for c in range(N)] for r in range(N)]
        for r in range(1, N):
            for c in range(1, N):
                rr, cc = N - r, N - c   # the 180-degree twin, in the white area
                if (r, c) <= (rr, cc) and rnd() < 0.22:
                    white[r][c] = white[rr][cc] = False
        if _tidy(white, n) and sum(map(sum, white)) >= n * n * 0.6:
            return white
    raise RuntimeError("no kakuro layout")   # not reached in practice: 200 tries is plenty


class _Puzzle:
    def __init__(self, white, N):
        self.N, self.white = N, white
        self.runs = _runs(white, N)
        self.cells = [(r, c) for r in range(N) for c in range(N) if white[r][c]]
        self.of = {q: [] for q in self.cells}   # each square's two runs
        for k, (_across, run) in enumerate(self.runs):
            for q in run:
                self.of[q].append(k)
        if any(len(ks) != 2 for ks in self.of.values()):   # _tidy sees to it; count_from relies on it
            raise ValueError("every white square needs an across run and a down run")
        self.pair = {q: tuple(ks) for q, ks in self.of.items()}

    def fill(self, rnd):
        """Digits with no repeat in any run, chosen at random (backtracking)."""
        val = {}
        used = [0] * len(self.runs)

        def go(i):
            if i == len(self.cells):
                return True
            q = self.cells[i]
            free = [d for d in range(1, 10) if not any(used[k] & (1 << d) for k in self.of[q])]
            for j in range(len(free) - 1, 0, -1):   # shuffle
                s = pick(rnd, j + 1)
                free[j], free[s] = free[s], free[j]
            for d in free:
                val[q] = d
                for k in self.of[q]:
                    used[k] |= 1 << d
                if go(i + 1):
                    return True
                for k in self.of[q]:
                    used[k] &= ~(1 << d)
            val.pop(q, None)
            return False

        go(0)
        return val

    def count(self, sums, limit=2, givens=None):
        """How many fillings fit the run sums (stops at limit), with any given squares filled in."""
        left = [len(run) for _a, run in self.runs]
        rest = list(sums)
        used = [0] * len(self.runs)
        for q, d in (givens or {}).items():
            for k in self.of[q]:
                left[k] -= 1
                rest[k] -= d
                used[k] |= 1 << d
        return self.count_from(left, rest, used, set(self.cells) - set(givens or {}), limit)

    def count_from(self, left, rest, used, open_, limit=2, budget=20000):
        """Counts as count() does. Gives up after budget guesses and says limit (not one way): the
        same answer every time, so a seed still gives the same puzzle.

        The search goes square by square exactly as it always has (the same squares in the same order, so the
        same fillings found and the same guesses counted), but each run's digits still possible are kept up to
        date as squares are filled, rather than worked out again for every open square at every step: a
        square's digits are then its two runs' masks ANDed (about 3 times faster). Which square comes first on
        a tie is the set's order, which is why engine 1 stays in Python; engine 2 (_Puzzle2) fixes that order
        (docs/performance.md, "Puzzle engine 2")."""
        of = self.of
        found = 0
        steps = budget
        val = {}
        solutions = self.solutions = []
        # each run's digits still possible: what its sum and squares left allow, less the digits it has
        avail = [_open(left[k], rest[k], used[k]) for k in range(len(self.runs))]
        pair = self.pair

        def go():
            nonlocal found, steps
            if not open_:
                found += 1
                solutions.append(dict(val))
                return found >= limit
            best, bm, bn = None, 0, 10
            for q in open_:   # the square with the fewest digits left (the first in the set's order on ties)
                a, b = pair[q]
                m = avail[a] & avail[b]
                n = _BITS[m]
                if n < bn:
                    best, bm, bn = q, m, n
                    if n <= 1:
                        break
            if bn == 0:
                return False
            steps -= 1
            if steps < 0:
                found = limit
                return True
            open_.discard(best)
            a, b = pair[best]
            la, lb, ra, rb, ua, ub, sa, sb = left[a] - 1, left[b] - 1, rest[a], rest[b], used[a], used[b], avail[a], avail[b]
            left[a], left[b] = la, lb
            stop = False
            for d in _DIGITS[bm]:
                bit = 1 << d
                rest[a], rest[b] = ra - d, rb - d
                used[a], used[b] = ua | bit, ub | bit
                avail[a] = _open(la, ra - d, ua | bit)
                avail[b] = _open(lb, rb - d, ub | bit)
                val[best] = d   # (left behind when the search backs up: a filling found overwrites it first)
                stop = go()
                if stop:
                    break
            left[a], left[b], rest[a], rest[b], used[a], used[b], avail[a], avail[b] = la + 1, lb + 1, ra, rb, ua, ub, sa, sb
            open_.add(best)
            return stop

        go()
        return found


@remembered()   # its answer page, and the preview drawn again, make the same puzzle
def make_kakuro(rnd, c, eng=engine.CURRENT):
    """(white, runs as [(across, cells, sum)], solution {(r, c): digit}, starters {(r, c): digit}, N), made by puzzle
    engine eng (engine.py): 1 as Inkline 6.6 made it, 2 from 7.0 (the search's order fixed: see _Puzzle2)."""
    if eng == engine.LEGACY:
        return _make1(rnd, c)
    return _make2(rnd, c)


def _make1(rnd, c):
    """Engine 1 (Inkline 6.6 and before), kept as it was: a square's tie in the search goes to the first in the
    order Python's set holds them (_Puzzle.count_from)."""
    n = size(c)
    N = n + 1
    while True:
        p = _Puzzle(_layout(rnd, n), N)
        val = p.fill(rnd)
        if not val:
            continue
        sums = [sum(val[q] for q in run) for _a, run in p.runs]
        given = {}
        while p.count(sums, givens=given) != 1:
            open_ = [q for q in p.cells if q not in given]
            if len(p.solutions) >= 2:   # a square the two fillings disagree on
                a, b = p.solutions
                open_ = [q for q in open_ if a[q] != b[q]]
            q = open_[pick(rnd, len(open_))]
            given[q] = val[q]
        for q in sorted(given, key=lambda q: (rnd(), q)):   # take back the ones it doesn't need
            d = given.pop(q)
            if p.count(sums, givens=given) != 1:
                given[q] = d
        extra = round(len(p.cells) * 0.12 * (10 - c) / 9)   # easier settings get a little more help
        spare = [q for q in p.cells if q not in given]
        for _k in range(min(extra, len(spare))):
            q = spare.pop(pick(rnd, len(spare)))
            given[q] = val[q]
        return p.white, [(a, run, s) for (a, run), s in zip(p.runs, sums)], val, given, N

# --- engine 2 (Inkline 7.0) ----------------------------------------------------------------------------------------
# The same layout, the same filling and the same way of choosing starters as engine 1, with the search's order fixed:
# squares are numbered in reading order (row by row, left to right), and of the open squares with the fewest digits
# left the search takes the first in that order. Nothing depends on how Python's sets or dicts order things, and the
# Rust module (rust/inkline_fast, kakuro.rs) does the same steps in the same order with the same random numbers, so
# both make the same puzzle. tests/test_puzzle_engine.py checks the two against each other and against digests.

class _Puzzle2:
    """A layout for engine 2: squares numbered in reading order, each with its across run (a) and down run (b)."""

    def __init__(self, white, N):
        self.N, self.white = N, white
        self.runs = _runs(white, N)   # across runs first, top to bottom; then down runs, left to right
        self.cells = [(r, c) for r in range(N) for c in range(N) if white[r][c]]
        index = {q: i for i, q in enumerate(self.cells)}
        of = [[] for _q in self.cells]
        for k, (_across, run) in enumerate(self.runs):
            for q in run:
                of[index[q]].append(k)
        if any(len(ks) != 2 for ks in of):
            raise ValueError("every white square needs an across run and a down run")
        self.a = [ks[0] for ks in of]
        self.b = [ks[1] for ks in of]
        self.len = [len(run) for _across, run in self.runs]

    def fill(self, rnd):
        """Each square's digit (reading order), none repeated in a run, chosen at random; None if there's none."""
        a_of, b_of, m = self.a, self.b, len(self.cells)
        val = [0] * m
        used = [0] * len(self.runs)

        def go(i):
            if i == m:
                return True
            a, b = a_of[i], b_of[i]
            u = used[a] | used[b]
            free = [d for d in range(1, 10) if not u & (1 << d)]
            for j in range(len(free) - 1, 0, -1):   # shuffle
                s = pick(rnd, j + 1)
                free[j], free[s] = free[s], free[j]
            for d in free:
                bit = 1 << d
                val[i] = d
                used[a] |= bit
                used[b] |= bit
                if go(i + 1):
                    return True
                used[a] &= ~bit
                used[b] &= ~bit
            val[i] = 0
            return False

        return val if go(0) else None

    def count(self, sums, given, val, limit=2, budget=20000):
        """How many fillings fit the run sums (no further than limit), with the squares given (a list of True/False,
        reading order) filled in from val; self.solutions holds the first two found (each a digit per square, 0 for
        the given ones). Gives up after budget guesses and says limit (not one way), the same way every time.

        The open square with the fewest digits left is filled first, the first in reading order on a tie, its
        digits smallest first; each run's digits still possible are kept up to date as squares are filled."""
        a_of, b_of = self.a, self.b
        left, rest, used = list(self.len), list(sums), [0] * len(self.runs)
        for q, g in enumerate(given):
            if g:
                d = val[q]
                for k in (a_of[q], b_of[q]):
                    left[k] -= 1
                    rest[k] -= d
                    used[k] |= 1 << d
        avail = [_open(left[k], rest[k], used[k]) for k in range(len(self.runs))]
        open_ = [q for q, g in enumerate(given) if not g]   # in reading order, always
        cur = [0] * len(given)
        solutions = self.solutions = []
        found = 0
        steps = budget

        def go():
            nonlocal found, steps
            if not open_:
                found += 1
                solutions.append(list(cur))
                return found >= limit
            best, at, bm, bn = 0, 0, 0, 10
            for pos, q in enumerate(open_):
                m = avail[a_of[q]] & avail[b_of[q]]
                n = _BITS[m]
                if n < bn:
                    best, at, bm, bn = q, pos, m, n
                    if n <= 1:
                        break
            if bn == 0:
                return False
            steps -= 1
            if steps < 0:
                found = limit
                return True
            del open_[at]
            a, b = a_of[best], b_of[best]
            la, lb, ra, rb, ua, ub, sa, sb = left[a] - 1, left[b] - 1, rest[a], rest[b], used[a], used[b], avail[a], avail[b]
            left[a], left[b] = la, lb
            stop = False
            for d in _DIGITS[bm]:
                bit = 1 << d
                rest[a], rest[b] = ra - d, rb - d
                used[a], used[b] = ua | bit, ub | bit
                avail[a] = _open(la, ra - d, ua | bit)
                avail[b] = _open(lb, rb - d, ub | bit)
                cur[best] = d
                stop = go()
                if stop:
                    break
            left[a], left[b], rest[a], rest[b], used[a], used[b], avail[a], avail[b] = la + 1, lb + 1, ra, rb, ua, ub, sa, sb
            open_.insert(at, best)
            return stop

        go()
        return found


def _make2_py(rnd, c):
    """Engine 2 in Python: (N, white, each run's sum, each square's digit, the starters in the order chosen), every
    step as kakuro.rs's make."""
    n = size(c)
    N = n + 1
    while True:
        p = _Puzzle2(_layout(rnd, n), N)
        val = p.fill(rnd)
        if val is None:
            continue
        index = {q: i for i, q in enumerate(p.cells)}
        sums = [sum(val[index[q]] for q in run) for _a, run in p.runs]
        m = len(p.cells)
        given, is_given = [], [False] * m
        while p.count(sums, is_given, val) != 1:
            open_ = [q for q in range(m) if not is_given[q]]
            if len(p.solutions) >= 2:   # a square the two fillings disagree on
                x, y = p.solutions
                open_ = [q for q in open_ if x[q] != y[q]]
            q = open_[pick(rnd, len(open_))]
            given.append(q)
            is_given[q] = True
        for _k, q in sorted([(rnd(), q) for q in given]):   # take back the ones it doesn't need
            given.remove(q)
            is_given[q] = False
            if p.count(sums, is_given, val) != 1:
                given.append(q)
                is_given[q] = True
        extra = round(m * 0.12 * (10 - c) / 9)   # easier settings get a little more help
        spare = [q for q in range(m) if not is_given[q]]
        for _k in range(min(extra, len(spare))):
            q = spare.pop(pick(rnd, len(spare)))
            given.append(q)
            is_given[q] = True
        return N, _white_flat(p.white), sums, val, given


def _white_flat(white):
    return [w for row in white for w in row]


def _make2(rnd, c):
    """Engine 2: in Rust when the module has it (and rnd is a mulberry32 function), else in Python; the same puzzle
    either way."""
    c = int(c)
    st = rng.state(rnd)
    if _fast_make is not None and st is not None:
        st, N, flat, sums, val, given = _fast_make(st, c)
        rng.set_state(rnd, st)
    else:
        N, flat, sums, val, given = _make2_py(rnd, c)
    white = [list(flat[r * N:(r + 1) * N]) for r in range(N)]
    runs = _runs(white, N)
    cells = [(r, q) for r in range(N) for q in range(N) if white[r][q]]
    solution = {q: d for q, d in zip(cells, val)}
    return white, [(a, run, s) for (a, run), s in zip(runs, sums)], solution, {cells[q]: val[q] for q in given}, N


def draw(ctx, box, rnd, c, settings=None, lw=1.0, dpi=300, solve=False, **_opts):
    """The puzzle (or, with solve=True, every square filled in)."""
    white, runs, solution, given, N = make_kakuro(rnd, c, engine.of(settings))
    # draw only the puzzle: from the clue row and column just before the first white squares to the
    # last white squares, so no rows or columns of empty grey are printed
    rows = [r for r, _c in solution]
    cols = [c2 for _r, c2 in solution]
    r0, r1, c0, c1 = min(rows) - 1, max(rows), min(cols) - 1, max(cols)
    nr, nc = r1 - r0 + 1, c1 - c0 + 1
    cap = 0 if solve else min(box.h * 0.08, dpi * 0.35)
    cs = min(box.w / nc, (box.h - cap) / nr) * 0.94
    gw, gh = nc * cs, nr * cs
    x0 = box.x + (box.w - gw) / 2 - c0 * cs   # so square (r, c) sits at x0 + c * cs, y0 + r * cs
    y0 = box.y + (box.h - cap - gh) / 2 - r0 * cs
    left, top = x0 + c0 * cs, y0 + r0 * cs
    ctx.save()
    ctx.fill_style = "#d4d4d4"   # clue squares: light grey, so a page doesn't drink the ink
    for r in range(r0, r1 + 1):
        for c2 in range(c0, c1 + 1):
            if not white[r][c2]:
                ctx.fill_rect(x0 + c2 * cs, y0 + r * cs, cs, cs)
    ctx.stroke_style, ctx.line_cap = "#000", "square"
    ctx.line_width = lw * 0.6
    ctx.begin_path()
    for k in range(nc + 1):
        ctx.move_to(left + k * cs, top)
        ctx.line_to(left + k * cs, top + gh)
    for k in range(nr + 1):
        ctx.move_to(left, top + k * cs)
        ctx.line_to(left + gw, top + k * cs)
    ctx.stroke()
    clue = {}
    for across, run, s in runs:
        r, c2 = run[0]
        key = (r, c2 - 1) if across else (r - 1, c2)
        clue.setdefault(key, {})["across" if across else "down"] = s
    ctx.line_width = lw * 0.5
    ctx.begin_path()
    for r, c2 in clue:   # the diagonal that splits a clue square
        ctx.move_to(x0 + c2 * cs, y0 + r * cs)
        ctx.line_to(x0 + (c2 + 1) * cs, y0 + (r + 1) * cs)
    ctx.stroke()
    ctx.line_width = lw * 1.3
    ctx.stroke_rect(left, top, gw, gh)
    fs = cs * 0.3
    ctx.set_font(fs, 700)
    ctx.fill_style, ctx.text_baseline = "#000", "alphabetic"
    for (r, c2), sums in clue.items():
        x, y = x0 + c2 * cs, y0 + r * cs
        if "across" in sums:   # top right: the run to the right
            ctx.text_align = "right"
            ctx.fill_text(str(sums["across"]), x + cs * 0.92, y + cs * 0.38)
        if "down" in sums:     # bottom left: the run below
            ctx.text_align = "left"
            ctx.fill_text(str(sums["down"]), x + cs * 0.08, y + cs * 0.9)
    ctx.text_align = "center"
    for (r, c2), d in solution.items():   # starters in bold; the answer fills in the rest in grey
        if (r, c2) in given or solve:
            ctx.set_font(cs * 0.6, 700 if (r, c2) in given else 400)
            ctx.fill_style = "#000" if (r, c2) in given else "#777"
            ctx.fill_text(str(d), x0 + (c2 + 0.5) * cs, y0 + (r + 0.5) * cs + cs * 0.21)
    if not solve:
        ctx.set_font(min(dpi * 0.13, cap * 0.5), 400)
        ctx.text_align, ctx.fill_style = "center", "#555"
        ctx.fill_text(tr(INSTRUCTIONS), box.x + box.w / 2, top + gh + cap * 0.7, box.w)
    ctx.restore()
    return {"white": white, "runs": runs, "solution": solution, "starters": given}
