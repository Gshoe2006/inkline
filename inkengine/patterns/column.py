"""Written methods: sums set out in squared columns, a digit to a square, as children learn to work them on paper.
Method (column_kind) chooses column adding, column taking away, multiplication or short division. The answer page
fills in each answer with its working: the carried digits for adding and short multiplication, the two rows of a long
multiplication, and the remainders carried from digit to digit in a short division.

Complexity sets the numbers:
- Adding and taking away: two digits without carrying or exchanging at 1-2, three digits at 3-5, four at 6-8, five
  at 9-10. The number taken away is always the smaller.
- Multiplication: two digits times one at 1-3, three digits times one at 4-6, two digits times two (long
  multiplication) at 7-8 and three digits times two at 9-10.
- Short division: two digits by 2-5 at 1-3, three digits by 2-9 at 4-6, both exact; three or four digits by 2-9 with a
  remainder ("r") at 7-10.
"""

from ..rng import pick

KINDS = {"add": "Column adding", "sub": "Column taking away", "mul": "Multiplication", "div": "Short division"}


def kind_of(settings):
    k = getattr(settings, "column_kind", "add")
    return k if k in KINDS else "add"


def _num(rnd, digits):
    return 10 ** (digits - 1) + pick(rnd, 9 * 10 ** (digits - 1))


def digits_for(c):
    return 2 if c <= 2 else 3 if c <= 5 else 4 if c <= 8 else 5


def make_add(rnd, c):
    d = digits_for(c)
    while True:
        a, b = _num(rnd, d), _num(rnd, d - (1 if c >= 6 and pick(rnd, 2) else 0))
        if c <= 2 and any((a // 10 ** i) % 10 + (b // 10 ** i) % 10 > 9 for i in range(d)):
            continue   # no carrying for the youngest
        return a, b


def make_sub(rnd, c):
    d = digits_for(c)
    while True:
        a, b = _num(rnd, d), _num(rnd, d - (1 if c >= 6 and pick(rnd, 2) else 0))
        a, b = max(a, b), min(a, b)
        if a == b:
            continue
        if c <= 2 and any((a // 10 ** i) % 10 < (b // 10 ** i) % 10 for i in range(d)):
            continue   # no exchanging for the youngest
        return a, b


def make_mul(rnd, c):
    if c <= 3:
        return _num(rnd, 2), 2 + pick(rnd, 8)
    if c <= 6:
        return _num(rnd, 3), 2 + pick(rnd, 8)
    if c <= 8:
        return _num(rnd, 2), 11 + pick(rnd, 89)
    return _num(rnd, 3), 11 + pick(rnd, 89)


def make_div(rnd, c):
    if c <= 3:
        d = 2 + pick(rnd, 4)
        q = max(2, 10 // d + 1) + pick(rnd, 99 // d - max(2, 10 // d + 1))
        return q * d, d
    d = 2 + pick(rnd, 8)
    if c <= 6:
        lo, hi = -(-100 // d), 999 // d
        return (lo + pick(rnd, hi - lo + 1)) * d, d
    n = _num(rnd, 3 if c <= 8 else 4)
    if n % d == 0:
        n += 1 + pick(rnd, d - 1)
        if len(str(n)) > (3 if c <= 8 else 4):
            n -= d
    return n, d


MAKERS = {"add": make_add, "sub": make_sub, "mul": make_mul, "div": make_div}


def how_many(kind, c):
    """How many sums a page has."""
    if kind == "mul":
        return 9 if c <= 6 else 6
    if kind == "div":
        return 9
    return 12 if digits_for(c) <= 3 else 9


def carries(a, b, op):
    """The carried digit over each column (from the right) of a + b or a × b (b one digit): {column: digit}."""
    out, carry, i = {}, 0, 0
    while a or carry:
        if op == "+":
            s = a % 10 + b % 10 + carry
            b //= 10
        else:
            s = (a % 10) * b + carry
        carry = s // 10
        a //= 10
        i += 1
        if carry and (a or (op == "+" and b)):
            out[i] = carry
    return out


def _digits(ctx, text, right, y, cs, colour="#000", weight=400, size=0.62):
    """text right-aligned in squares of size cs ending at x = right, its squares' tops at y."""
    ctx.save()
    ctx.fill_style = colour
    ctx.set_font(cs * size, weight)
    ctx.text_align, ctx.text_baseline = "center", "alphabetic"
    for i, ch in enumerate(reversed(text)):
        ctx.fill_text(ch, right - (i + 0.5) * cs, y + cs * 0.5 + cs * size * 0.36)
    ctx.restore()


def _squares(ctx, x, y, cols, rows, cs, lw):
    ctx.save()
    ctx.stroke_style, ctx.line_width = "#bbb", max(1.0, lw * 0.35)
    ctx.begin_path()
    for i in range(cols + 1):
        ctx.move_to(x + i * cs, y)
        ctx.line_to(x + i * cs, y + rows * cs)
    for j in range(rows + 1):
        ctx.move_to(x, y + j * cs)
        ctx.line_to(x + cols * cs, y + j * cs)
    ctx.stroke()
    ctx.restore()


def _rule(ctx, x0, x1, y, lw):
    ctx.save()
    ctx.stroke_style, ctx.line_width = "#000", max(1.5, lw * 1.2)
    ctx.begin_path()
    ctx.move_to(x0, y)
    ctx.line_to(x1, y)
    ctx.stroke()
    ctx.restore()


def size_in_squares(kind, a, b):
    """(columns, rows) a sum takes."""
    if kind == "div":
        q = a // b
        return len(str(b)) + 1 + len(str(a)) + 2, 3   # divisor, bracket, dividend, room for "r n"; quotient above
    if kind == "mul" and b >= 10:
        w = len(str(a * b)) + 1
        return w, 7   # carries, a, × b, two rows, total, and a spare
    w = max(len(str(a)), len(str(b)), len(str(a + b if kind == "add" else a * b if kind == "mul" else a))) + 1
    return w, 5       # carries, a, op b, answer, spare


def draw_one(ctx, kind, a, b, x, y, cs, lw, solve, num):
    """One sum, its top left corner at (x, y), in squares of size cs; num is its number on the page."""
    cols, rows = size_in_squares(kind, a, b)
    ctx.save()
    ctx.fill_style = "#555"
    ctx.set_font(cs * 0.42, 600)
    ctx.text_align, ctx.text_baseline = "right", "middle"
    ctx.fill_text(f"{num}.", x - cs * 0.25, y + cs * 1.5)
    ctx.restore()
    right = x + cols * cs
    grey = "#666"
    if kind == "div":
        q, r = divmod(a, b)
        ds, ns = str(b), str(a)
        div_right = x + len(ds) * cs
        _digits(ctx, ds, div_right, y + cs, cs)
        start = div_right + cs
        _squares(ctx, start, y, len(ns), 2, cs, lw)   # the answer's squares over the number's
        _digits(ctx, ns, start + len(ns) * cs, y + cs, cs)
        ctx.save()   # the bus stop: a line over the number, and its bracket
        ctx.stroke_style, ctx.line_width = "#000", max(1.5, lw * 1.2)
        ctx.begin_path()
        ctx.move_to(start - cs * 0.35, y + cs * 2.0)
        ctx.quadratic_curve_to(start - cs * 0.05, y + cs * 1.5, start - cs * 0.35, y + cs)
        ctx.line_to(start + len(ns) * cs, y + cs)
        ctx.stroke()
        ctx.restore()
        if solve:
            qs = str(q).rjust(len(ns))
            for i, ch in enumerate(qs):
                if ch != " ":
                    _digits(ctx, ch, start + (i + 1) * cs, y, cs, grey)
            if r:   # the remainder, after the answer
                ctx.save()
                ctx.fill_style = grey
                ctx.set_font(cs * 0.5, 400)
                ctx.text_align, ctx.text_baseline = "left", "alphabetic"
                ctx.fill_text(f"r {r}", start + len(ns) * cs + cs * 0.2, y + cs * 0.5 + cs * 0.18)
                ctx.restore()
            rem = 0   # the remainder carried to each next digit, small, at its top left
            for i, ch in enumerate(ns):
                rem = rem * 10 + int(ch)
                left = rem % b
                if i < len(ns) - 1 and left:
                    ctx.save()
                    ctx.fill_style = grey
                    ctx.set_font(cs * 0.3, 400)
                    ctx.text_align, ctx.text_baseline = "left", "top"
                    ctx.fill_text(str(left), start + (i + 1) * cs + cs * 0.04, y + cs * 1.04)
                    ctx.restore()
                rem = left
        return cols, rows
    long = kind == "mul" and b >= 10
    _squares(ctx, x, y + cs, cols, rows - 2 if not long else rows - 1, cs, lw)
    sign = {"add": "+", "sub": "−", "mul": "×"}[kind]
    _digits(ctx, str(a), right, y + cs, cs)
    _digits(ctx, str(b), right, y + 2 * cs, cs)
    _digits(ctx, sign, x + cs, y + 2 * cs, cs, weight=700)
    _rule(ctx, x, right, y + 3 * cs, lw)
    if long:
        _rule(ctx, x, right, y + 5 * cs, lw)
    else:
        _rule(ctx, x, right, y + 4 * cs, lw)
    if not solve:
        return cols, rows
    if kind == "add":
        _digits(ctx, str(a + b), right, y + 3 * cs, cs, grey)
        for col, d in carries(a, b, "+").items():   # carried digits, small, under the answer line's squares
            _digits(ctx, str(d), right - col * cs, y + 3.55 * cs, cs, grey, size=0.32)
    elif kind == "sub":
        _digits(ctx, str(a - b), right, y + 3 * cs, cs, grey)
    elif not long:
        _digits(ctx, str(a * b), right, y + 3 * cs, cs, grey)
        for col, d in carries(a, b, "×").items():
            _digits(ctx, str(d), right - col * cs, y + 3.55 * cs, cs, grey, size=0.32)
    else:
        ones, tens = b % 10, b // 10
        _digits(ctx, str(a * ones), right, y + 3 * cs, cs, grey)
        _digits(ctx, str(a * tens) + "0", right, y + 4 * cs, cs, grey)
        _digits(ctx, str(a * b), right, y + 5 * cs, cs, grey)
    return cols, rows


def draw(ctx, box, rnd, c, settings=None, lw=1.0, dpi=300, solve=False, **_opts):
    kind = kind_of(settings)
    make = MAKERS[kind]
    sums = [make(rnd, c) for _ in range(how_many(kind, c))]
    sizes = [size_in_squares(kind, a, b) for a, b in sums]
    wcols, wrows = max(s[0] for s in sizes) + 1, max(s[1] for s in sizes)   # each sum's cell, a square for its number
    per_row = 2 if kind == "div" or (kind == "mul" and c >= 7) else 3   # wide sums two to a row
    rows_of = -(-len(sums) // per_row)
    cs = min(box.w / (per_row * (wcols + 1)), box.h / (rows_of * (wrows + 0.6)), dpi * 0.5)
    cell_w, cell_h = (wcols + 1) * cs, (wrows + 0.6) * cs
    x0 = box.x + (box.w - per_row * cell_w) / 2
    y0 = box.y + (box.h - rows_of * cell_h) / 2
    for i, (a, b) in enumerate(sums):
        cols, _rows = sizes[i]
        x = x0 + (i % per_row) * cell_w + cs * 1.2 + (wcols - 1 - cols) * cs
        y = y0 + (i // per_row) * cell_h
        draw_one(ctx, kind, a, b, x, y, cs, lw, solve, i + 1)
    return {"kind": kind, "sums": sums}
