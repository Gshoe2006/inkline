"""Vocabulary: a set of words and what they mean, and three ways to learn them: match each word to its meaning
with a line, write the word for each meaning (from a word bank), and use some of them in sentences.

The words come from Inkline's words to learn (vocab_words.py: describing, doing and feeling words with plain
meanings, in four steps that complexity picks), one of the crossword's themes, in each language (animals, food,
space...: a word and a clue that says what it is), or your own: "word: what it means" lines, or separated by ";", typed or from My word lists.
Complexity sets how many of Inkline's words (4 at 1-2, up to 8 at 9-10); your own are all used, up to 10.

Sections: matching only, matching and "Which word?", or every section (with "Use it"), chosen, or as complexity
sets them (matching at 1-3, both at 4-7, every section at 8-10). The word bank heads the sheet when there's a "Which
word?" section. The answer page draws the matching lines and writes the words in, in grey.

What's typed is checked as other text fields are: control and direction-changing characters taken out, a word up to
30 characters, a meaning up to 90, the list up to 2000 (page.LENGTHS).
"""

import re
import unicodedata

from .. import i18n, linebreak
from ..i18n import tr
from ..listsep import SEMICOLONS, partition_colon
from ..rng import pick
from .crossword import THEME_NAMES, THEMES, THEMES_BY_LANGUAGE, with_pinyin
from .vocab_words import WORDS

KINDS = {"auto": "Automatic", "match": "Match", "write": "Match and write", "all": "Every section"}
SOURCES = {"words": "Inkline's words",   # vocab_words.py: harder words as complexity goes up
           **{k: v for k, v in THEME_NAMES.items() if k != "custom"},   # the crossword's themes
           "custom": "Your own words and meanings"}
MAX_TEXT = 2000
MAX_WORD = 30
MAX_MEANING = 90
MAX_OWN = 10
USE_MOST = 3   # words to use in sentences
_HIDDEN = {"‎", "‏", "‪", "‫", "‬", "‭", "‮", "⁦", "⁧", "⁨", "⁩"}


def clean(text, most):
    """Text as it may be printed: no control or direction-changing characters, spaces as one, at most most long."""
    text = "".join(" " if unicodedata.category(ch)[0] == "C" else ch for ch in (text or "") if ch not in _HIDDEN)
    return " ".join(text.split())[:most].strip()


def parse(text, young=False):
    """[(word, meaning)] from "word: meaning" lines (or ";"-separated), as typed, without repeats; a word with no
    meaning is left out (there's nothing to match it to), and so is a meaning given twice. Full-width colons and
    semicolons work too (猫：喵喵叫；狗：汪汪叫), and the Arabic semicolon."""
    out, seen = [], set()
    for part in re.split(rf"[{SEMICOLONS}\n]+", text or ""):
        word, colon, meaning = partition_colon(part)
        word, meaning = clean(word, MAX_WORD), clean(with_pinyin(meaning, young), MAX_MEANING)
        if colon and word and meaning and any(ch.isalpha() for ch in word) and not {word.lower(), meaning.lower()} & seen:
            seen |= {word.lower(), meaning.lower()}
            out.append((word, meaning))
    return out


def step_for(c):
    """Which of vocab_words.py's steps complexity c takes its words from: 1 at 1-3, 2 at 4-5, 3 at 6-7, 4 at 8-10."""
    return 1 if c <= 3 else 2 if c <= 5 else 3 if c <= 7 else 4


def count_for(c):
    return min(8, 4 + (max(1, c) - 1) // 2)


def kind_for(c, settings=None):
    k = getattr(settings, "vocab_kind", "auto")
    if k in ("match", "write", "all"):
        return k
    return "match" if c <= 3 else "write" if c <= 7 else "all"


def own_words(settings):
    return parse(getattr(settings, "vocab_words", ""))


def note(settings):
    """What the sidebar says about your words, or ""."""
    if getattr(settings, "vocab_theme", "words") != "custom":
        return ""
    mine = own_words(settings)
    if len(mine) < 2:
        return tr("Type at least 2 words, each with what it means: word: meaning.")
    if len(mine) > MAX_OWN:
        return tr("Only the first {n} of your words are used.").format(n=MAX_OWN)
    return ""


def _shuffle(items, rnd):
    for i in range(len(items) - 1, 0, -1):
        j = pick(rnd, i + 1)
        items[i], items[j] = items[j], items[i]
    return items


def _mixed(items, rnd):
    """items in a seeded order that, with 3 or more, leaves none where it was (a match never sits level)."""
    order = _shuffle(list(range(len(items))), rnd)
    if len(items) >= 3:
        for i in range(len(order)):
            if order[i] == i:
                j = (i + 1) % len(order)
                order[i], order[j] = order[j], order[i]
    return [items[k] for k in order]


def make_sheet(rnd, c, settings=None):
    """{"words": [(word, meaning)], "kind": ..., "meanings": the meanings mixed up for matching, "asked": the
    meanings in another order for "Which word?", "bank": the words mixed up, "use": words to write sentences with}."""
    young = c <= 4
    mine = own_words(settings) if getattr(settings, "vocab_theme", "words") == "custom" else []
    if len(mine) >= 2:
        chosen = mine[:MAX_OWN]
    else:
        theme = getattr(settings, "vocab_theme", "words")
        if theme == "words":
            pool = parse(WORDS.get(i18n.LANG, WORDS["en"])[step_for(c)], young)
        else:
            themes = THEMES_BY_LANGUAGE.get(i18n.LANG, THEMES)
            pool = parse(themes.get(theme, themes["animals"]), young)
        # the shorter meanings for the youngest, so a line of text is a line to read
        if c <= 3:
            pool = sorted(pool, key=lambda e: len(e[1]))[:max(count_for(c), len(pool) * 2 // 3)]
        chosen = _shuffle(pool, rnd)[:count_for(c)]
    kind = kind_for(c, settings)
    meanings = _mixed([m for _w, m in chosen], rnd)
    asked = _mixed([(w, m) for w, m in chosen], rnd)
    bank = _shuffle([w for w, _m in chosen], rnd)
    use = _shuffle([w for w, _m in chosen], rnd)[:USE_MOST] if kind == "all" else []
    return {"words": chosen, "kind": kind, "meanings": meanings, "asked": asked, "bank": bank, "use": use}


def _heading(ctx, text, x, y, w, size):
    ctx.set_font(size, 700)
    width = ctx.measure_text(text)
    if width > w:
        ctx.set_font(size * w / width * 0.97, 700)   # (sizes don't measure quite in proportion)
    ctx.fill_text(text, x, y)


def _dot(ctx, x, y, r):
    ctx.begin_path()
    ctx.arc(x, y, r, 0, 6.283185307179586)
    ctx.fill()


def _plan(ctx, sheet, w, fs, stretch=0.0):
    """The sections laid out at font size fs, each row stretch taller: [(name, height, data)], heights in points."""
    words, kind = sheet["words"], sheet["kind"]
    head = fs * 1.15
    out = []
    measure = ctx.measure_text
    if kind != "match":   # the word bank: the words in a framed box, as many rows as they take
        ctx.set_font(fs * 1.05, 600)
        sp, rows, row, used = fs * 1.6, [], [], 0.0
        for word in sheet["bank"]:
            ww = measure(word)
            if row and used + sp + ww > w - fs * 2:
                rows.append(row)
                row, used = [], 0.0
            used += (sp if row else 0) + ww
            row.append(word)
        rows.append(row)
        out.append(("bank", fs * 1.05 * (1.0 + 1.6 * len(rows)) + fs * 0.9, rows))
    # matching: words on the left, meanings (wrapped, at most as wide as the right side) on the right
    ctx.set_font(fs, 600)
    left_w = min(w * 0.36, max(measure(wd) for wd, _m in words) + fs * 1.6)
    right_w = w - left_w - w * 0.16
    ctx.set_font(fs, 400)
    lines = [linebreak.wrap(measure, m, right_w) for m in sheet["meanings"]]
    row_h = [max(1, len(ln)) * fs * 1.25 + fs * 0.9 + stretch for ln in lines]
    out.append(("match", head * 1.6 + sum(row_h), (left_w, right_w, lines, row_h)))
    if kind in ("write", "all"):
        gap_w = max(measure(wd) for wd, _m in words) * 1.3 + fs * 1.5
        num_w = measure(f"{len(words)}. ")
        laid = [linebreak.wrap(measure, m, w - num_w - gap_w - fs) for _w, m in sheet["asked"]]
        out.append(("write", head * 1.6 + sum(len(ln) * fs * 1.25 + fs * 1.0 + stretch for ln in laid), (gap_w, num_w, laid)))
    if kind == "all":
        out.append(("use", head * 1.6 + len(sheet["use"]) * (fs * 2.6 + stretch), None))
    return out


def draw(ctx, box, rnd, c, settings=None, lw=1.0, dpi=300, solve=False, **_opts):
    sheet = make_sheet(rnd, c, settings)
    words = sheet["words"]
    ctx.save()
    ctx.fill_style = ctx.stroke_style = "#000"
    ctx.text_align, ctx.text_baseline = "left", "alphabetic"
    if not words:
        ctx.restore()
        return {"words": [], "kind": sheet["kind"]}
    gap = box.h * 0.03
    fs = min(dpi * (0.24 if c <= 3 else 0.19), box.w * 0.05)
    while True:
        plan = _plan(ctx, sheet, box.w, fs)
        need = sum(h for _n, h, _d in plan) + gap * (len(plan) - 1)
        if need <= box.h or fs < dpi * 0.05:
            break
        fs *= 0.94
    # room to spare: the rows a little apart (room to write, and for lines to cross), then the sections
    rows = len(words) * (2 if sheet["kind"] != "match" else 1) + len(sheet["use"])
    stretch = min(fs * (3.0 if sheet["kind"] == "match" else 1.6), max(0.0, box.h - need) * 0.7 / rows)
    if stretch > 0:
        plan = _plan(ctx, sheet, box.w, fs, stretch)
        need = sum(h for _n, h, _d in plan) + gap * (len(plan) - 1)
    gap += min(max(0.0, (box.h - need) / max(1, len(plan))), fs * 2.5)
    head = fs * 1.15
    y = box.y
    for name, h, data in plan:
        if name == "bank":
            bf = fs * 1.05
            ctx.set_font(bf, 600)
            bh = h - fs * 0.9
            ctx.line_width = max(1.0, lw * 0.9)
            ctx.stroke_rect(box.x, y, box.w, bh)
            sp = fs * 1.6
            for i, row in enumerate(data):
                total = sum(ctx.measure_text(wd) for wd in row) + sp * (len(row) - 1)
                x = box.x + (box.w - total) / 2
                for wd in row:
                    ctx.fill_text(wd, x, y + bf * (1.55 + 1.6 * i))
                    x += ctx.measure_text(wd) + sp
        elif name == "match":
            left_w, right_w, lines, row_h = data
            _heading(ctx, tr("Draw a line from each word to what it means."), box.x, y + head, box.w, head)
            top = y + head * 1.6
            r = max(fs * 0.13, lw)
            lx, rx = box.x + left_w, box.x + box.w - right_w - fs * 0.6
            word_y, meaning_y = [], []
            yy = top
            for k, (word, _m) in enumerate(words):
                mid = yy + row_h[k] / 2
                ctx.set_font(fs, 600)
                ctx.fill_text(word, box.x, mid + fs * 0.35)
                _dot(ctx, lx - fs * 0.3, mid, r)
                word_y.append(mid)
                yy += row_h[k]
            yy = top
            ctx.set_font(fs, 400)
            for k, ln in enumerate(lines):
                mid = yy + row_h[k] / 2
                first = mid - (len(ln) - 1) * fs * 1.25 / 2 + fs * 0.35
                for i, text in enumerate(ln):
                    ctx.fill_text(text, rx + fs * 0.6, first + i * fs * 1.25)
                _dot(ctx, rx, mid, r)
                meaning_y.append(mid)
                yy += row_h[k]
            if solve:
                ctx.stroke_style = "#888"
                ctx.line_width = max(1.0, lw * 0.8)
                where = {m: meaning_y[k] for k, m in enumerate(sheet["meanings"])}
                for k, (_w, meaning) in enumerate(words):
                    ctx.begin_path()
                    ctx.move_to(lx - fs * 0.3, word_y[k])
                    ctx.line_to(rx, where[meaning])
                    ctx.stroke()
                ctx.stroke_style = "#000"
        elif name == "write":
            gap_w, num_w, laid = data
            _heading(ctx, tr("Which word? Write the word from the word bank."), box.x, y + head, box.w, head)
            yy = y + head * 1.6
            ctx.set_font(fs, 400)
            for k, ((word, _m), ln) in enumerate(zip(sheet["asked"], laid)):
                yy += fs * 1.25 + stretch / 2
                ctx.fill_style = "#000"
                ctx.fill_text(f"{k + 1}.", box.x, yy)
                for i, text in enumerate(ln):
                    ctx.fill_text(text, box.x + num_w, yy + i * fs * 1.25)
                base = yy + (len(ln) - 1) * fs * 1.25
                x0 = box.x + box.w - gap_w
                ctx.line_width = max(1.0, lw * 0.6)
                ctx.begin_path()
                ctx.move_to(x0, base + fs * 0.15)
                ctx.line_to(box.x + box.w, base + fs * 0.15)
                ctx.stroke()
                if solve:
                    ctx.fill_style = "#666"
                    ctx.text_align = "center"
                    ctx.fill_text(word, x0 + gap_w / 2, base)
                    ctx.text_align = "left"
                    ctx.fill_style = "#000"
                yy += (len(ln) - 1) * fs * 1.25 + fs * 1.0 + stretch / 2
        elif name == "use":
            _heading(ctx, tr("Use it: write a sentence with each word."), box.x, y + head, box.w, head)
            yy = y + head * 1.6
            ctx.line_width = max(1.0, lw * 0.6)
            for word in sheet["use"]:
                yy += fs * 2.0 + stretch
                ctx.set_font(fs, 600)
                ctx.fill_text(word, box.x, yy)
                x0 = box.x + ctx.measure_text(word) + fs * 0.6
                ctx.stroke_style = "#777"
                ctx.begin_path()
                ctx.move_to(x0, yy + fs * 0.15)
                ctx.line_to(box.x + box.w, yy + fs * 0.15)
                ctx.stroke()
                ctx.stroke_style = "#000"
                yy += fs * 0.6
        y += h + gap
    ctx.restore()
    return {"words": [w for w, _m in words], "kind": sheet["kind"], "use": sheet["use"]}
