"""Reading comprehension: a short passage for the age, with questions to answer about it.

Passages live in inkengine/reading/<language>.json (English when a language has none): original texts at three
levels, 40-70 words for ages 5-7, 90-140 for 7-9 and 160-220 for 9-11. Complexity picks the level (1-3, 4-7,
8-10) and the seed picks a passage from it. Multiple-choice questions have a circle to tick by each answer;
written questions have lines to write on. The answer page ticks the right circles and writes a model answer
on the lines.
"""

import json
import os

from .. import i18n, linebreak

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "reading")
_cache = {}


def passages(lang=None):
    """Every passage for a language (English's when it has no file)."""
    lang = lang or i18n.LANG
    if lang not in _cache:
        path = os.path.join(HERE, f"{lang}.json")
        if not os.path.exists(path):
            return passages("en") if lang != "en" else []
        with open(path, encoding="utf-8") as f:
            _cache[lang] = json.load(f)
    return _cache[lang]


def level_for(c):
    return 1 if c <= 3 else 2 if c <= 7 else 3


def choose(rnd, c):
    """The passage for complexity c, picked by the seed."""
    pool = [p for p in passages() if p["level"] == level_for(c)]
    return pool[int(rnd() * len(pool)) % len(pool)] if pool else None


def _wrap(ctx, text, width):
    """text broken into lines no wider than width (linebreak.wrap: at spaces, or between Japanese characters)."""
    return linebreak.wrap(ctx.measure_text, text, width)


def _layout(ctx, p, box, fs, letters):
    """The page at text size fs: [(kind, x, y, text or data)] and the height it takes."""
    items, y = [], box.y
    lh = fs * 1.45
    ctx.set_font(fs * 1.5, 700)
    y += fs * 1.5
    items.append(("title", box.x, y, p["title"]))
    y += fs * 0.9
    ctx.set_font(fs, 400)
    for para in p["text"].split("\n\n"):
        for line in _wrap(ctx, para, box.w):
            y += lh
            items.append(("text", box.x, y, line))
        y += fs * 0.5
    y += fs * 0.8
    for n, q in enumerate(p["questions"]):
        ctx.set_font(fs, 600)
        for k, line in enumerate(_wrap(ctx, f"{n + 1}. {q['q']}", box.w)):
            y += lh
            items.append(("q", box.x, y, line))
        if "choices" in q:
            ctx.set_font(fs, 400)
            for i, choice in enumerate(q["choices"]):
                y += lh
                items.append(("choice", box.x + fs * 1.2, y, (letters[i], choice, i == q["answer"])))
        else:
            for k in range(2):   # two lines to write on; the model answer on the first
                y += lh * 1.25
                items.append(("line", box.x + fs * 1.2, y, q["answer"] if k == 0 else ""))
        y += fs * 0.7
    return items, y - box.y


# --- written down (縦書き): Japanese and Chinese ----------------------------------------------------------------------
# The page is in tiers (段), each a row of columns read from the right: the title and passage first, the questions
# starting a tier of their own. Each choice is a column with a circle to fill at its head; a written answer is a tall
# box to write in. Font size and number of tiers (2 or 3) are the largest that fit.

CHOICE_MARKS = {"ja": "アイウエ", "zh": "ABCD"}


def _v_blocks(ctx, p, fs, tier_h):
    """The page's columns at text size fs: [(kind, text, em, weight, width)], with "break" before the questions."""
    from .. import vertical
    out = []
    ctx.set_font(fs * 1.3, 700)
    for col in vertical.wrap(ctx, p["title"], tier_h, fs * 1.3):
        out.append(("title", col, fs * 1.3, 700, fs * 2.1))
    out.append(("gap", "", fs, 400, fs * 0.6))
    ctx.set_font(fs, 400)
    indent = 2 if i18n.LANG == "zh" else 1
    for para in p["text"].split("\n\n"):
        for col in vertical.wrap(ctx, para, tier_h, fs, indent):
            out.append(("text", col, fs, 400, fs * 1.75))
    out.append(("break", "", fs, 400, 0))
    marks = CHOICE_MARKS.get(i18n.LANG, "ABCD")
    for n, q in enumerate(p["questions"]):
        ctx.set_font(fs, 600)
        for col in vertical.wrap(ctx, f"{n + 1} {q['q']}", tier_h, fs):
            out.append(("q", col, fs, 600, fs * 1.75))
        if "choices" in q:
            ctx.set_font(fs, 400)
            for i, choice in enumerate(q["choices"]):
                for k, col in enumerate(vertical.wrap(ctx, f"{marks[i]} {choice}", tier_h - fs * 1.4, fs)):
                    out.append(("choice" if k == 0 else "choice+", col, fs, 400, fs * 1.6, i == q["answer"]))
        else:
            out.append(("answer", q["answer"], fs, 400, fs * 2.4))
        out.append(("gap", "", fs, 400, fs * 0.8))
    return out


def _v_place(blocks, box, tiers, gap):
    """[(block, right edge x, tier top y)] or None if the columns don't fit in that many tiers."""
    tier_h = (box.h - gap * (tiers - 1)) / tiers
    placed, tier, x = [], 0, box.x + box.w
    for b in blocks:
        if b[0] == "break":
            if x < box.x + box.w:
                tier, x = tier + 1, box.x + box.w
            continue
        if x - b[4] < box.x - 0.5:
            tier, x = tier + 1, box.x + box.w
            if b[0] == "gap":
                continue
        if tier >= tiers:
            return None
        placed.append((b, x, box.y + tier * (tier_h + gap)))
        x -= b[4]
    return placed, tier_h


def draw_down(ctx, p, box, c, dpi, lw, solve):
    """The reading page written down in columns; returns where each column went (for tests)."""
    from .. import vertical
    gap = dpi * 0.25
    fs = min(dpi * (0.27 if level_for(c) == 1 else 0.21 if level_for(c) == 2 else 0.17), box.w / 14)
    while True:
        layout = None
        for tiers in (2, 3):
            tier_h = (box.h - gap * (tiers - 1)) / tiers
            layout = _v_place(_v_blocks(ctx, p, fs, tier_h), box, tiers, gap)
            if layout:
                break
        if layout or fs < dpi * 0.08:
            break
        fs *= 0.94
    if not layout:   # never smaller than that: whatever fits
        tiers = 3
        layout = (_v_place(_v_blocks(ctx, p, fs, (box.h - 2 * gap) / 3), box, 99, gap) or ([], 0))
    placed, tier_h = layout
    ctx.save()
    ctx.fill_style = ctx.stroke_style = "#000"
    columns, tops = [], set()
    for b, right, top in placed:
        kind, text, em, weight, width = b[:5]
        cx = right - width / 2
        tops.add(top)
        if kind in ("title", "text", "q", "choice", "choice+"):
            ctx.set_font(em, weight)
            y = top + (em * 1.4 if kind == "choice+" else 0)
            if kind == "choice":
                r = em * 0.36
                ctx.line_width = max(1.0, lw * 0.7)
                ctx.begin_path()
                ctx.arc(cx, top + em * 0.5, r, 0, 6.2832)
                if solve and b[5]:
                    ctx.fill_style = "#666"
                    ctx.fill()
                    ctx.fill_style = "#000"
                ctx.stroke()
                y = top + em * 1.4
            cells = vertical.draw_column(ctx, text, cx, y, em)
            columns.append({"kind": kind, "x": cx, "top": top, "text": text, "cells": cells})
        elif kind == "answer":
            ctx.line_width = max(1.0, lw * 0.6)
            ctx.stroke_rect(cx - width * 0.36, top, width * 0.72, tier_h)
            if solve and text:
                ctx.set_font(em * 0.85, 500)
                ctx.fill_style = "#666"
                for k, col in enumerate(vertical.wrap(ctx, text, tier_h - em, em * 0.85)[:2]):
                    vertical.draw_column(ctx, col, cx + width * 0.17 - k * width * 0.34, top + em * 0.4, em * 0.85)
                ctx.fill_style = "#000"
            columns.append({"kind": kind, "x": cx, "top": top, "text": text, "cells": []})
    ctx.line_width = max(1.0, lw * 0.4)   # a line between the tiers
    ctx.stroke_style = "#999"
    for top in sorted(tops)[1:]:
        ctx.begin_path()
        ctx.move_to(box.x, top - gap / 2)
        ctx.line_to(box.x + box.w, top - gap / 2)
        ctx.stroke()
    ctx.restore()
    return {"title": p["title"], "level": p["level"], "size": fs, "down": True, "columns": columns,
            "tier_h": tier_h}


def draw(ctx, box, rnd, c, settings=None, lw=1.0, dpi=300, solve=False, **_opts):
    p = choose(rnd, c)
    if p is None:
        return None
    from .. import vertical
    if vertical.is_down(settings, "read_dir"):
        return draw_down(ctx, p, box, c, dpi, lw, solve)
    # the choices' letters: A B C D; Cyrillic А Б В Г; as Arabic (in abjad order, أ ب ج د) and Hebrew (א ב ג ד) letter
    # their lists
    letters = {"ar": "أبجد", "he": "אבגד", "uk": "АБВГ", "ru": "АБВГ"}.get(i18n.LANG, "ABCD")
    ctx.save()
    fs = min(dpi * (0.27 if level_for(c) == 1 else 0.21 if level_for(c) == 2 else 0.17), box.h / 16)
    items, height = _layout(ctx, p, box, fs, letters)
    while height > box.h and fs > dpi * 0.08:   # smaller until it all fits on the page
        fs *= 0.94
        items, height = _layout(ctx, p, box, fs, letters)
    ctx.fill_style = ctx.stroke_style = "#000"
    ctx.text_align, ctx.text_baseline = "left", "alphabetic"
    for kind, x, y, data in items:
        if kind == "title":
            ctx.set_font(fs * 1.5, 700)
            ctx.fill_text(data, x, y)
        elif kind == "text":
            ctx.set_font(fs, 400)
            ctx.fill_text(data, x, y)
        elif kind == "q":
            ctx.set_font(fs, 600)
            ctx.fill_text(data, x, y)
        elif kind == "choice":
            letter, text, right = data
            r = fs * 0.36
            ctx.line_width = max(1.0, lw * 0.7)
            ctx.begin_path()
            ctx.arc(x + r, y - fs * 0.32, r, 0, 6.2832)
            if solve and right:
                ctx.fill_style = "#666"
                ctx.fill()
                ctx.fill_style = "#000"
            ctx.stroke()
            ctx.set_font(fs, 400)
            ctx.fill_text(f"{letter}  {text}", x + r * 2 + fs * 0.4, y)
        elif kind == "line":
            ctx.line_width = max(1.0, lw * 0.5)
            ctx.begin_path()
            ctx.move_to(x, y + fs * 0.15)
            ctx.line_to(box.x + box.w, y + fs * 0.15)
            ctx.stroke()
            if solve and data:
                ctx.set_font(fs, 500)
                ctx.fill_style = "#666"
                ctx.fill_text(data, x + fs * 0.2, y - fs * 0.05)
                ctx.fill_style = "#000"
    ctx.restore()
    return {"title": p["title"], "level": p["level"], "size": fs}
