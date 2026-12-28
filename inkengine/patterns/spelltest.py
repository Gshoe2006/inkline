"""Spelling test: a numbered line for each word the teacher reads aloud, and an answer page with the words.

The words come from the same place as the word search's: this week's spelling words (your own list, all of
it, up to 20) or a theme (a seeded pick, as many as Complexity sets: 6 at 1, 15 at 10). The sheet shows only
the numbers and the lines, never the words; the teacher reads them in the order of the answer page.

Spelling bee (Mode): the caller's sheet for a spelling bee played aloud. The words in rounds that get harder
(easier words first: spelling.py scores each by its length, silent letters, double letters and the like), a box to tick beside each word once it's spelled, spare words for a tie, and a table of
spellers with a box for each round. Complexity sets the rounds (2 up to 3, 3 up to 7, 4 from 8) and which of the
theme's words: its easiest for the youngest, its hardest from 8. Your own list is all used (up to 40), easiest
first. The words are printed as written (with their accents), for the caller to read; there's no answer page.
Bee words: Inkline's words (vocab_words.py, the step complexity takes and the one before), each with what it means
beside it on its own line, 5 to a round.
"""

import re
import unicodedata

from .. import i18n
from ..i18n import tr
from ..listsep import COMMAS, SEMICOLONS
from ..rng import pick
from .spelling import difficulty
from .words import THEMES, THEMES_BY_LANGUAGE, word_pool

MAX_OWN = 20
MODES = {"test": "Spelling test", "bee": "Spelling bee"}
BEE_FROM = {"theme": "A theme or your own words", "words": "Inkline's words (with meanings)"}
BEE_PER_ROUND_MEANINGS = 5   # a word and its meaning take a line each: fewer to a round
BEE_MAX_OWN = 40
BEE_PER_ROUND = 6
BEE_SPARE = 4
BEE_SPELLERS = 8
BEE_MAX_WORD = 30
_HIDDEN = {"\u200e", "\u200f", "\u202a", "\u202b", "\u202c", "\u202d", "\u202e", "\u2066", "\u2067", "\u2068", "\u2069"}


def test_words(rnd, c, theme="animals", own=""):
    """The words in the order they're read: your own list mixed up by the seed (so last week's order isn't
    remembered), or a theme's pick."""
    pool = word_pool(rnd, c, theme, own)
    if theme == "custom" and own.strip():
        out = list(pool[:MAX_OWN])
        for i in range(len(out) - 1, 0, -1):
            j = pick(rnd, i + 1)
            out[i], out[j] = out[j], out[i]
        return out
    return pool[:5 + c]


def draw(ctx, box, rnd, c, settings=None, lw=1.0, dpi=300, solve=False, **_opts):
    """The numbered lines (or, with solve=True, each word written on its line); in Spelling bee mode, the caller's
    sheet."""
    if is_bee(settings):
        return draw_bee(ctx, box, rnd, c, settings, lw, dpi)
    words = test_words(rnd, c, getattr(settings, "ws_theme", "animals"), getattr(settings, "ws_words", ""))
    if not words:
        return None
    cols = 1 if len(words) <= 12 else 2
    rows = -(-len(words) // cols)
    cw, rh = box.w / cols, box.h / max(rows, 8)
    fs = min(rh * 0.42, dpi * 0.3)
    ctx.save()
    ctx.fill_style = ctx.stroke_style = "#000"
    ctx.text_baseline, ctx.text_align = "alphabetic", "left"
    for k, word in enumerate(words):
        col, row = k // rows, k % rows
        x = box.x + col * cw + cw * 0.04
        y = box.y + row * rh + rh * 0.7
        ctx.set_font(fs * 0.7, 400)
        ctx.fill_style = "#666"
        ctx.fill_text(f"{k + 1}.", x, y)
        lx, rx = x + fs * 1.8, box.x + (col + 1) * cw - cw * 0.06
        ctx.line_width = max(1.0, lw * 0.6)
        ctx.begin_path()
        ctx.move_to(lx, y + fs * 0.1)
        ctx.line_to(rx, y + fs * 0.1)
        ctx.stroke()
        if solve:
            ctx.set_font(fs, 600)
            ctx.fill_text(word.lower(), lx + fs * 0.3, y - fs * 0.08)
        ctx.fill_style = "#000"
    ctx.restore()
    return {"words": words}


# --- spelling bee -----------------------------------------------------------------------------------------------
def is_bee(settings):
    return getattr(settings, "spell_kind", "test") == "bee"


def _clean(word):
    word = "".join(ch for ch in word if ch not in _HIDDEN and unicodedata.category(ch)[0] != "C")
    return word.strip(" .,;:!?\"'()")[:BEE_MAX_WORD]


def bee_rounds(c):
    return 2 if c <= 3 else 3 if c <= 7 else 4


def _letters(word):
    return sum(1 for ch in word if ch.isalpha())


def _harder(word):
    """Where word goes among the bee's words, easier first: how hard it is to spell (spelling.py), then its length."""
    return difficulty(word, i18n.LANG), _letters(word)


def bee_meanings(rnd, c):
    """{"rounds", "spare", "meanings": {word: meaning}} from Vocabulary's words to learn (vocab_words.py): the step
    complexity takes and the one before it, easier words first, each with what it means for the caller to read."""
    from .vocab import parse, step_for
    from .vocab_words import WORDS
    from .crossword import with_pinyin
    step = step_for(c)
    words = WORDS.get(i18n.LANG, WORDS["en"])
    pool = []
    for k in range(max(1, step - 1), step + 1):
        entries = parse(words[k])
        for i in range(len(entries) - 1, 0, -1):
            j = pick(rnd, i + 1)
            entries[i], entries[j] = entries[j], entries[i]
        pool += sorted(((k, _harder(w)), w, with_pinyin(m, False)) for w, m in entries)
    pool.sort(key=lambda e: e[0])
    rounds = bee_rounds(c)
    need = min(len(pool), BEE_PER_ROUND_MEANINGS * rounds + BEE_SPARE)
    chosen = pool[len(pool) - need:] if step > 1 else pool[:need]
    main, extra = chosen[:need - BEE_SPARE], chosen[need - BEE_SPARE:]
    size = -(-len(main) // rounds)
    return {"rounds": [[w for _k, w, _m in main[r * size:(r + 1) * size]] for r in range(rounds)
                       if main[r * size:(r + 1) * size]],
            "spare": [w for _k, w, _m in extra], "meanings": {w: m for _k, w, m in chosen}}


def bee_sheet(rnd, c, settings=None):
    """The bee's words: Inkline's with their meanings, or the theme's or your own (Words from)."""
    if getattr(settings, "bee_from", "theme") == "words":
        return bee_meanings(rnd, c)
    return bee_words(rnd, c, getattr(settings, "ws_theme", "animals"), getattr(settings, "ws_words", ""))


def bee_words(rnd, c, theme="animals", own=""):
    """{"rounds": [[words]], "spare": [words]}: the words as written, easier rounds first."""
    mine = []
    if theme == "custom":
        for w in re.split(rf"[\s{COMMAS}{SEMICOLONS}]+", own or ""):
            w = _clean(w)
            if w and any(ch.isalpha() for ch in w) and w.lower() not in {m.lower() for m in mine}:
                mine.append(w)
    rounds = bee_rounds(c)
    if mine:
        pool = mine[:BEE_MAX_OWN]
        for i in range(len(pool) - 1, 0, -1):
            j = pick(rnd, i + 1)
            pool[i], pool[j] = pool[j], pool[i]
        pool.sort(key=_harder)
        spare = BEE_SPARE if len(pool) >= rounds * 2 + BEE_SPARE else 0
        main, extra = pool[:len(pool) - spare], pool[len(pool) - spare:]
    else:
        themes = THEMES_BY_LANGUAGE.get(i18n.LANG, THEMES)
        pool = []
        for w in themes.get(theme, themes["animals"]).split():
            w = _clean(w)
            if w and w.lower() not in {p.lower() for p in pool}:
                pool.append(w)
        for i in range(len(pool) - 1, 0, -1):
            j = pick(rnd, i + 1)
            pool[i], pool[j] = pool[j], pool[i]
        pool.sort(key=_harder)
        per = max(1, min(BEE_PER_ROUND, (len(pool) - BEE_SPARE) // rounds))
        need = min(len(pool), per * rounds + BEE_SPARE)
        start = 0 if c <= 3 else len(pool) - need if c >= 8 else (len(pool) - need) // 2
        chosen = pool[start:start + need]
        main, extra = chosen[:per * rounds], chosen[per * rounds:]
    rounds = min(rounds, max(1, len(main)))
    size = -(-len(main) // rounds)
    return {"rounds": [main[k * size:(k + 1) * size] for k in range(rounds) if main[k * size:(k + 1) * size]],
            "spare": extra}


def _bee_plan(ctx, sheet, w, fs, stretch=0.0):
    """[(kind, height, data)] at font size fs, each row stretch taller."""
    meanings = sheet.get("meanings")
    cols = 1 if meanings else 3 if w > fs * 30 else 2
    out = [("intro", fs * 2.0, None)]
    groups = [(tr("Round {n}").format(n=k + 1), words) for k, words in enumerate(sheet["rounds"])]
    if sheet["spare"]:
        groups.append((tr("Spare words, for a tie"), sheet["spare"]))
    for title, words in groups:
        rows = -(-len(words) // cols)
        out.append(("group", fs * 1.9 + rows * (fs * 1.7 + stretch), (title, words, cols, rows)))
    out.append(("spellers", fs * 1.9 + (BEE_SPELLERS + 1) * (fs * 1.9 + stretch), None))
    return out


def draw_bee(ctx, box, rnd, c, settings=None, lw=1.0, dpi=300):
    sheet = bee_sheet(rnd, c, settings)
    meanings = sheet.get("meanings") or {}
    if not sheet["rounds"]:
        return None
    ctx.save()
    ctx.fill_style = ctx.stroke_style = "#000"
    ctx.text_baseline, ctx.text_align = "alphabetic", "left"
    gap = fs = min(dpi * 0.17, box.w * 0.04)
    while True:
        gap = fs * 0.8
        plan = _bee_plan(ctx, sheet, box.w, fs)
        need = sum(h for _k, h, _d in plan) + gap * (len(plan) - 1)
        if need <= box.h or fs < dpi * 0.05:
            break
        fs *= 0.94
    rows = sum(d[3] for k, _h, d in plan if k == "group") + BEE_SPELLERS + 1
    stretch = min(fs * 1.2, max(0.0, box.h - need) * 0.6 / rows)
    plan = _bee_plan(ctx, sheet, box.w, fs, stretch)
    need = sum(h for _k, h, _d in plan) + gap * (len(plan) - 1)
    gap += min(fs * 2, max(0.0, box.h - need) / max(1, len(plan) - 1))
    lwt = max(1.0, lw * 0.6)
    y = box.y
    for kind, h, data in plan:
        if kind == "intro":
            ctx.set_font(fs * 0.85, 400)
            ctx.fill_style = "#555"
            text = tr("Say each word, use it in a sentence and say it again. Spell it right to stay in.")
            if meanings:
                text = tr("Say each word, what it means and the word again. Spell it right to stay in.")
            width = ctx.measure_text(text)
            if width > box.w:
                ctx.set_font(fs * 0.85 * box.w / width * 0.97, 400)
            ctx.fill_text(text, box.x, y + fs)
            ctx.fill_style = "#000"
        elif kind == "group":
            title, words, cols, nrows = data
            ctx.set_font(fs * 1.1, 700)
            ctx.fill_text(title, box.x, y + fs * 1.1)
            cw = box.w / cols
            row_h = (h - fs * 1.9) / max(1, nrows)
            sq = fs * 0.85
            for k, word in enumerate(words):
                col, row = k % cols, k // cols
                x = box.x + col * cw
                base = y + fs * 1.9 + row * row_h + fs * 1.1
                ctx.line_width = lwt
                ctx.stroke_rect(x, base - sq * 0.9, sq, sq)
                ctx.set_font(fs, 600)
                room = (cw * 0.34 if meanings else cw) - sq * 1.6 - fs * 0.4
                width = ctx.measure_text(word)
                if width > room:
                    ctx.set_font(fs * room / width * 0.97, 600)
                ctx.fill_text(word, x + sq * 1.6, base)
                if word in meanings:   # what it means, for the caller to read out when a speller asks
                    ctx.set_font(fs * 0.9, 400)
                    ctx.fill_style = "#444"
                    mx = x + cw * 0.34 + fs * 0.4
                    mroom = cw - (mx - x)
                    width = ctx.measure_text(meanings[word])
                    if width > mroom:
                        ctx.set_font(fs * 0.9 * mroom / width * 0.97, 400)
                    ctx.fill_text(meanings[word], mx, base)
                    ctx.fill_style = "#000"
        elif kind == "spellers":
            ctx.set_font(fs * 1.1, 700)
            ctx.fill_text(tr("Spellers"), box.x, y + fs * 1.1)
            n = len(sheet["rounds"])
            top = y + fs * 1.9
            row_h = (h - fs * 1.9) / (BEE_SPELLERS + 1)
            name_w = box.w * 0.46
            col_w = (box.w - name_w) / n
            ctx.line_width = lwt
            ctx.stroke_rect(box.x, top, box.w, row_h * (BEE_SPELLERS + 1))
            ctx.set_font(fs * 0.85, 600)
            ctx.fill_text(tr("Name"), box.x + fs * 0.4, top + row_h * 0.5 + fs * 0.3)
            ctx.text_align = "center"
            for k in range(n):
                label = tr("Round {n}").format(n=k + 1)
                width = ctx.measure_text(label)
                if width > col_w * 0.92:
                    ctx.set_font(fs * 0.85 * col_w * 0.92 / width * 0.97, 600)
                ctx.fill_text(label, box.x + name_w + col_w * (k + 0.5), top + row_h * 0.5 + fs * 0.3)
                ctx.set_font(fs * 0.85, 600)
            ctx.text_align = "left"
            for r in range(1, BEE_SPELLERS + 1):
                ctx.begin_path()
                ctx.move_to(box.x, top + row_h * r)
                ctx.line_to(box.x + box.w, top + row_h * r)
                ctx.stroke()
            for k in range(n):
                ctx.begin_path()
                ctx.move_to(box.x + name_w + col_w * k, top)
                ctx.line_to(box.x + name_w + col_w * k, top + row_h * (BEE_SPELLERS + 1))
                ctx.stroke()
        y += h + gap
    ctx.restore()
    return {"rounds": sheet["rounds"], "spare": sheet["spare"], "meanings": meanings}
