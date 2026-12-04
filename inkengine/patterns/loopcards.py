"""Loop cards ("I have... Who has...?"): cards to cut out and hand round a class. The child with the Start card reads its
question, "Who has 3 × 5?"; whoever has "I have 15." says so and reads their own question, and so on round the loop
back to the start. Every answer is different, so each question has one card that answers it, and the questions run
through every card once. Nothing to solve on paper: the loop checks itself.

Complexity sets how many cards (8 at 1-3, 12 at 4-6, 16 at 7-8, 20 at 9-10) and the facts: adding and taking away
within 20 up to 3, the 2, 5 and 10 times tables at 4-6, and times tables to 12 with sharing from 7.
"""

from ..i18n import tr
from ..rng import pick


def how_many(c):
    return 8 if c <= 3 else 12 if c <= 6 else 16 if c <= 8 else 20


def facts(c):
    """Every (question, answer) the complexity's facts can be."""
    out = []
    if c <= 3:
        for a in range(1, 11):
            for b in range(1, 11):
                out.append((f"{a} + {b}", a + b))
                if a > b:
                    out.append((f"{a + b} − {b}", a))
    elif c <= 6:
        for t in (2, 5, 10):
            for k in range(1, 13):
                out.append((f"{k} × {t}", k * t))
    else:
        for t in range(2, 13):
            for k in range(2, 13):
                out.append((f"{k} × {t}", k * t))
                out.append((f"{k * t} ÷ {t}", k))
    return out


def make(rnd, c):
    """[(answer, question)] in loop order: card i says 'I have answer_i' and asks for answer_(i+1)."""
    pool = facts(c)
    n = how_many(c)
    by_answer = {}
    for q, a in pool:
        by_answer.setdefault(a, []).append(q)
    answers = sorted(by_answer)
    chosen = []
    while len(chosen) < n and answers:
        a = answers.pop(pick(rnd, len(answers)))
        chosen.append((a, by_answer[a][pick(rnd, len(by_answer[a]))]))
    return [(chosen[i][0], chosen[(i + 1) % len(chosen)][1]) for i in range(len(chosen))]


def grid(n):
    return {8: (2, 4), 12: (3, 4), 16: (4, 4), 20: (4, 5)}[n]


def _text(ctx, text, x, y, size, weight=400, colour="#000", max_width=None):
    ctx.save()
    ctx.fill_style = colour
    ctx.set_font(size, weight)
    ctx.text_align, ctx.text_baseline = "center", "middle"
    ctx.fill_text(text, x, y, max_width)
    ctx.restore()


def draw(ctx, box, rnd, c, settings=None, lw=1.0, dpi=300, **_opts):
    cards = make(rnd, c)
    cols, rows = grid(len(cards))
    w, h = box.w / cols, box.h / rows
    for i, (have, ask) in enumerate(cards):
        x, y = box.x + (i % cols) * w, box.y + (i // cols) * h
        pad = min(w, h) * 0.08
        ctx.save()   # each card's outline, to cut along
        ctx.stroke_style, ctx.line_width = "#888", max(1.0, lw * 0.6)
        ctx.line_dash = (dpi * 0.06, dpi * 0.04)
        ctx.stroke_rect(x, y, w, h)
        ctx.restore()
        if i == 0:
            _text(ctx, tr("Start here"), x + w / 2, y + pad + h * 0.06, h * 0.08, 700, "#555")
        fs = min(h * 0.14, w * 0.11)
        _text(ctx, tr("I have {n}.").format(n=have), x + w / 2, y + h * 0.36, fs * 1.15, 700, max_width=w - 2 * pad)
        ctx.save()
        ctx.stroke_style, ctx.line_width = "#ccc", max(1.0, lw * 0.4)
        ctx.begin_path()
        ctx.move_to(x + pad * 2, y + h * 0.55)
        ctx.line_to(x + w - pad * 2, y + h * 0.55)
        ctx.stroke()
        ctx.restore()
        _text(ctx, tr("Who has {q}?").format(q=ask), x + w / 2, y + h * 0.74, fs, max_width=w - 2 * pad)
    return {"cards": cards, "grid": [cols, rows]}
