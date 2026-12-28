"""Handwriting and tracing: rows of writing lines, each with a letter, number, word or name written once in
solid and then in dotted outline to trace over, with room at the end to write it unaided.

What's traced is a setting: capital or small letters, numbers, your own words, or a name (a class set's name
for each copy, else the name page's text). Letters and numbers start at a different place on each design, so
copies of a sheet practise different ones. Complexity sets the size: 4 big rows at 1, 11 smaller ones at 10.

Each row has the four lines handwriting is taught on: the top line, a dashed middle line, the base line
(darker) and a light line below for tails.

Japanese is practised in squares instead (マス目), one character to a square with a dotted cross to place it by:
each row has the text once in ink, then in light grey to write over, then empty squares to write it alone. Capital
and small letters are hiragana and katakana there, in Klee One (inkengine/fonts: kana in the shapes Japanese schools
teach), and a word's kana go one to a square. Chinese writes in the same squares (田字格): "Capital letters" are the
first hanzi children write (HANZI), in Inkline Kai (LXGW WenKai, a pen-written kai style), and "Small letters" pinyin,
on the four lines (四线三格) as Chinese schools teach it. Korean writes hangul in squares: "Capital letters" are the
24 jamo (ㄱ ㄴ ㄷ ... ㅏ ㅑ ...), "Small letters" syllables in the order of the 가갸거겨 chart.

Ukrainian and Russian are traced in print letters: the joined-up fonts (Playwrite) have no Cyrillic, and there's no
freely licensed font of the joined letters Ukrainian and Russian schools teach (прописи), so "Joined-up" says so in
the sidebar (note()) and the sheet stays in print.

Stroke order (Japanese and Chinese only): each character large with its strokes numbered where they start (from
KanjiVG for the kanji of school years 1 and 2, Make Me a Hanzi for the hanzi; inkengine/strokes.py), a strip of small
squares building it up a stroke at a time, then grey copies to write over and empty squares. Complexity 1-5 practises
the first year's kanji, 6-10 both years'.

Arabic and Hebrew rows start at the right (page.py draws the sheet mirrored, the writing the right way round): the
model, then copies to trace leftwards. Capital letters are the alphabet's letters; small letters are, in Arabic,
each letter's shapes at the start, middle and end of a word (ب بـ ـبـ ـب), and in Hebrew the alphabet with the five
final letters in their places. Print letters are in the page's Naskh or Hebrew font; joined-up is Playpen Sans
(inkengine/fonts): a hand-written Naskh, and the cursive script Israeli children learn to write.

In Japanese and Chinese, Writing direction "Down" turns the squares into columns, right to left (縦書き).
"""

import re

from ..rng import pick
from .. import i18n, strokes, vertical
from ..i18n import tr
from ..listsep import COMMAS, SEMICOLONS

SOURCES = {"upper": "Capital letters", "lower": "Small letters", "numbers": "Numbers", "words": "Your own words",
           "name": "A name", "strokes": "Stroke order"}
STROKE_LANGS = ("ja", "zh")   # where "Stroke order" is offered (strokes.FILES)
SQUARE_LANGS = ("ja", "zh", "ko")   # written in squares, a character to each
# Korean: the 14 consonants and 10 vowels children learn first, then the syllables of the 가갸거겨 chart
JAMO = "ㄱㄴㄷㄹㅁㅂㅅㅇㅈㅊㅋㅌㅍㅎㅏㅑㅓㅕㅗㅛㅜㅠㅡㅣ"
SYLLABLES = "".join(chr(0xAC00 + (lead * 21 + vowel) * 28) for lead in (0, 2, 3, 5, 6, 7, 9, 11, 12, 14, 15, 16, 17, 18)
                    for vowel in (0, 2, 4, 6, 8, 12, 13, 17, 18, 20))
# Chinese "Small letters": pinyin, the initials then the finals children write on four lines
PINYIN = ("b p m f d t n l g k h j q x zh ch sh r z c s y w a o e i u ü ai ei ui ao ou iu ie üe er an en in un ün "
          "ang eng ing ong").split()
LETTERS = {"print": "Print letters", "joined": "Joined-up (cursive)"}
# joined-up styles (inkengine/fonts, Playwrite): "auto" is the school style of Inkline's language
HANDS = {"auto": "Your language's school style", "gb": "England", "us-trad": "United States (traditional cursive)",
         "us-modern": "United States (modern cursive)", "au": "Australia (New South Wales)", "nz": "New Zealand",
         "ie": "Ireland", "ca": "Canada", "es": "Spain", "mx": "Mexico", "fr": "France", "br": "Brazil",
         "pt": "Portugal", "de": "Germany", "it": "Italy", "nl": "Netherlands", "pl": "Poland"}
UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
DIGITS = "0123456789"
DEFAULT_WORDS = {"en": ["cat", "dog", "sun", "tree"], "es": ["gato", "perro", "sol", "árbol"],
                 "fr": ["chat", "chien", "soleil", "arbre"], "pt": ["gato", "cachorro", "sol", "árvore"],
                 "de": ["Katze", "Hund", "Sonne", "Baum"], "it": ["gatto", "cane", "sole", "albero"],
                 "nl": ["kat", "hond", "zon", "boom"], "pl": ["kot", "pies", "słońce", "drzewo"],
                 "sv": ["katt", "hund", "sol", "träd"], "ja": ["ねこ", "いぬ", "はな", "やま"],
                 "uk": ["кіт", "пес", "сонце", "дерево"], "ru": ["кот", "пёс", "солнце", "дерево"],
                 "zh": ["大人", "小鸟", "山水", "日月"], "ko": ["나무", "바다", "하늘", "가방"],
                 "ar": ["قطة", "كلب", "شمس", "شجرة"], "he": ["חתול", "כלב", "שמש", "עץ"]}   # Your own words, empty
# Japanese kanji practice: the kanji of school years 1 (80) and 2 (160), in the order of the Ministry's list (あいうえお
# order of their readings); stroke order from KanjiVG (inkengine/fonts/kanji-strokes.json.gz)
KANJI_GRADES = ("一右雨円王音下火花貝学気九休玉金空月犬見五口校左三山子四糸字耳七車手十出女小上森人水正生青夕石赤千川先早草"
                "足村大男竹中虫町天田土二日入年白八百文木本名目立力林六",
                "引羽雲園遠何科夏家歌画回会海絵外角楽活間丸岩顔汽記帰弓牛魚京強教近兄形計元言原戸古午後語工公広交光考行高黄合谷"
                "国黒今才細作算止市矢姉思紙寺自時室社弱首秋週春書少場色食心新親図数西声星晴切雪船線前組走多太体台地池知茶昼長鳥朝"
                "直通弟店点電刀冬当東答頭同道読内南肉馬売買麦半番父風分聞米歩母方北毎妹万明鳴毛門夜野友用曜来里理話")
# Chinese: about 300 hanzi children write in their first year (一年级), simplest first, as the 写字表 orders them; stroke
# order from Make Me a Hanzi (inkengine/fonts/hanzi-strokes.json.gz)
HANZI = ("一二三十木禾上下土个八入大天人火文六七儿九无口日中了子门月不开四五目耳头米见白田电也长山出飞马鸟云公车牛羊小少巾牙"
         "尺毛卜又心风力手水广升足走方半巴业本平书自已东西回片皮生里果几用鱼今正雨两瓜衣来年左右春冬雪花姓什么双国王青清气晴"
         "情请字红时动万吃叫主江住没以会北京午和才从刀知道那朋友爸妈我你他她们家好学校老师同早晚说话听看写读后前草地河林森星"
         "光金石竹虫立百千美高远近多男女去在有是的这很都要想做给起过还跑跳唱歌画玩喜欢笑哭吗呢爷奶哥姐弟妹狗猫鸭虾树叶苗菜饭"
         "面茶汤桃冰热冷亮黑绿黄蓝色声音明朝夜岁爱吧问答身体服鞋帽球步船机路桥城村农园秋夏川海洋沙鸡兔虎象熊猪蛋肉糖笔纸桌椅"
         "窗床灯包钱元角分点钟号周期快乐新旧")
HEBREW_WITH_FINALS = "אבגדהוזחטיכךלמםנןסעפףצץקרשת"
_ARABIC_NON_JOINING = "اأإآدذرزوؤء"   # letters that never join to the letter after them


def rows_for(c):
    """How many rows of writing at complexity c (1..10)."""
    return [4, 5, 5, 6, 7, 7, 8, 9, 10, 11][c - 1]


def words_from(text):
    return [w for w in (x.strip() for x in re.split(rf"[{COMMAS}{SEMICOLONS}\n]+", text or "")) if w][:40]


def lines_to_trace(rnd, c, settings, name=""):
    """The text of each row."""
    n = rows_for(c)
    source = getattr(settings, "trace_source", "upper")
    if source == "name":
        who = name or (getattr(settings, "name_text", "") or "").strip() or tr("Your name")
        return [who] * n
    if source == "words":
        words = words_from(getattr(settings, "trace_text", "")) or DEFAULT_WORDS.get(i18n.LANG, DEFAULT_WORDS["en"])
        start = pick(rnd, len(words))
        return [words[(start + k) % len(words)] for k in range(n)]
    if source == "strokes" and i18n.LANG in STROKE_LANGS:
        chars = [ch for ch in stroke_chars(c) if strokes.has(i18n.LANG, ch)]
        if chars:
            start = pick(rnd, len(chars))
            return [chars[(start + k) % len(chars)] for k in range(stroke_rows(c))]
        source = "upper"   # no stroke order data (a package that left it out): the characters alone
    if i18n.LANG == "zh" and source != "numbers":   # hanzi in squares; pinyin on lines
        chars = HANZI[:100 + 20 * c] if source != "lower" else PINYIN
        start = pick(rnd, len(chars))
        return [chars[(start + k) % len(chars)] for k in range(n)]
    if i18n.LANG == "ko" and source != "numbers":
        chars = JAMO if source != "lower" else SYLLABLES
        start = pick(rnd, len(chars))
        return [chars[(start + k) % len(chars)] for k in range(n)]
    upper = i18n.alphabet() if i18n.LANG in i18n.ALPHABETS else UPPER   # Spanish has Ñ, Polish Ł, Swedish Å...
    if i18n.LANG == "ja":   # the 46 plain hiragana (あ to ん), or the same in katakana
        upper = upper[:46]
        lower = "".join(chr(ord(ch) + 0x60) for ch in upper)
    elif i18n.LANG == "ar":   # small letters: each letter's shapes alone, at the start, in the middle, at the end
        upper, lower = list(upper), [arabic_forms(ch) for ch in upper]
    elif i18n.LANG == "he":   # small letters: the alphabet with its final letters (כ ך, מ ם...)
        lower = HEBREW_WITH_FINALS
    else:
        lower = upper.lower()
    chars = DIGITS if source == "numbers" else lower if source == "lower" else upper
    start = pick(rnd, len(chars))
    return [chars[(start + k) % len(chars)] for k in range(n)]


def joined_possible():
    """Whether the current language can be written joined up (Playwrite has no Cyrillic)."""
    return i18n.LANG not in i18n.CYRILLIC


def note(settings):
    """What the sidebar says when joined-up writing was asked for in a language it can't write, else ""."""
    if getattr(settings, "trace_style", "print") == "joined" and not joined_possible():
        return tr("Joined-up handwriting has no Cyrillic letters yet, so this sheet is in print letters.")
    return ""


def stroke_chars(c, lang=None):
    """The characters stroke order is practised with at complexity c: Japanese, the first year's kanji up to 5 and
    both years' from 6; Chinese, the first 120 hanzi up to 5 and all of them from 6."""
    lang = lang or i18n.LANG
    if lang == "ja":
        return KANJI_GRADES[0] if c <= 5 else KANJI_GRADES[0] + KANJI_GRADES[1]
    return HANZI[:120] if c <= 5 else HANZI


def stroke_rows(c):
    """How many characters a stroke-order sheet practises."""
    return [3, 3, 4, 4, 4, 5, 5, 5, 6, 6][c - 1]


def in_squares(texts, settings=None):
    """Whether the sheet is written in squares: Japanese always, Chinese and Korean unless it's in Latin letters
    (pinyin, or a name typed in them)."""
    if i18n.LANG not in SQUARE_LANGS:
        return False
    if i18n.LANG == "zh" and getattr(settings, "trace_source", "upper") == "lower":
        return False   # pinyin, on four lines
    return i18n.LANG == "ja" or not all(re.fullmatch(r"[A-Za-z\u00c0-\u024f' .-]+", t) for t in texts)


def arabic_forms(ch):
    """An Arabic letter's shapes, alone, then starting, in the middle of and ending a word (joined with tatweel):
    "ب بـ ـبـ ـب". Letters that don't join to the next (ا د ر و...) have two: "د ـد"."""
    if ch in _ARABIC_NON_JOINING:
        return f"{ch} ـ{ch}"
    return f"{ch} {ch}ـ ـ{ch}ـ ـ{ch}"


def font_for(settings):
    """(family, weight) the sheet is written in: Inkline's print letters, or the language's joined-up
    handwriting font (Playwrite; Playpen Sans in Arabic and Hebrew), which has one weight (print letters where it has
    no letters for the language)."""
    if getattr(settings, "trace_style", "print") == "joined" and i18n.is_rtl():
        from ..qt import rtl_hand_family
        family = rtl_hand_family(i18n.LANG)
        if family:
            return family, 400
    if getattr(settings, "trace_style", "print") == "joined" and joined_possible():
        from ..qt import joined_family
        family = joined_family(i18n.LANG, getattr(settings, "trace_hand", "auto"))
        if family:
            return family, 400
    return "", 500


PRINT_LINES = (0.72, 0.52, 0.2)   # print letters: ascender line, x-height and descender line, in font sizes


# letters to measure the lines by: (tall letters, letters with neither, letters with tails)
GUIDE_LETTERS = {"ar": ("ألطظك", "سصمهـ", "رزنيجعق"), "he": ("ל", "אבגדהמשת", "קךןףץ")}


def guide_lines(family, weight):
    """(ascender, x-height, descender) for the handwriting lines, in font sizes: print letters' own, or measured
    from a joined-up font (whose loops reach much higher and lower: the French school style's twice as far), or
    from the Arabic or Hebrew letters (Hebrew letters hang between the middle and base lines, ל above, ק ך ן below)."""
    if not family and i18n.LANG not in GUIDE_LETTERS:
        return PRINT_LINES
    from PySide6.QtGui import QFontMetricsF
    from ..qt import make_font
    m = QFontMetricsF(make_font(100, weight, family))
    tall, short, tails = GUIDE_LETTERS.get(i18n.LANG, ("bdfhklt", "xnmuvw", "gjpqy"))
    return (-m.tightBoundingRect(tall).top() / 100, -m.tightBoundingRect(short).top() / 100,
            m.tightBoundingRect(tails).bottom() / 100)


def _square(ctx, x, y, cell, lw):
    """One square with a dotted cross (田字格, マス目)."""
    ctx.line_dash, ctx.stroke_style, ctx.line_width = (cell * 0.04, cell * 0.05), "#bbb", max(1.0, lw * 0.4)
    ctx.begin_path()
    ctx.move_to(x + cell / 2, y)
    ctx.line_to(x + cell / 2, y + cell)
    ctx.move_to(x, y + cell / 2)
    ctx.line_to(x + cell, y + cell / 2)
    ctx.stroke()
    ctx.line_dash, ctx.stroke_style, ctx.line_width = (), "#555", max(1.0, lw * 0.7)
    ctx.stroke_rect(x, y, cell, cell)


def draw_columns(ctx, box, texts, lw, dpi):
    """Japanese and Chinese written down (縦書き): columns of squares from the right, each with the text in ink at the
    top, then in grey to trace, then empty squares."""
    from ..qt import hand_family
    family = hand_family(i18n.LANG)
    n = len(texts)
    longest = max(len(t) for t in texts)
    gap = 0.35   # between columns, in squares
    cell = min(box.w / (n * (1 + gap) - gap), box.h / max(8, 2 * longest + 2), dpi * 0.9)
    down = int(box.h // cell)
    y0 = box.y + (box.h - down * cell) / 2
    cols = max(n, min(2 * n, int((box.w + gap * cell) // (cell * (1 + gap)))))
    texts = [texts[k % n] for k in range(cols)]
    pitch = (box.w - cell) / (cols - 1) if cols > 1 else 0
    placed = []
    ctx.save()
    for i, text in enumerate(texts):
        x = box.x + box.w - cell - i * pitch   # the first column at the right
        cells = vertical.units(text)
        copies = max(1, down // len(cells))
        grey = max(1, copies - 1 - max(1, copies // 3)) if copies > 2 else copies - 1
        for k in range(down):
            _square(ctx, x, y0 + k * cell, cell, lw)
        ctx.set_font(cell * 0.78, 400, family)
        for copy in range(1 + grey):
            ctx.fill_style = "#000" if copy == 0 else "#bbb"
            for k, (ch, kind) in enumerate(cells):
                pos = copy * len(cells) + k
                if pos < down and kind != "space":
                    vertical.draw_char(ctx, ch, kind, x + cell / 2, y0 + pos * cell + cell * 0.11, cell * 0.78)
                    placed.append((ch, x, y0 + pos * cell))
    ctx.restore()
    return {"rows": texts, "squares": down, "down": True, "cells": placed}


def draw_strokes(ctx, box, texts, lw, dpi):
    """Stroke order: for each character a row of big squares, the first with the character's strokes numbered, then
    grey copies to write over and empty squares; under it a strip of small squares building it up stroke by stroke."""
    lang = i18n.LANG
    n = len(texts)
    credit_h = dpi * 0.16
    room_h = box.h - credit_h
    most = max(strokes.count(lang, ch) for ch in texts)
    # each character: its big row, a gap, the strip (one or two rows of half squares), a gap
    def height(cell):
        per_strip = max(1, int(box.w // (cell * 0.5)))
        strip_rows = -(-most // per_strip)
        return cell * (1 + 0.15 + 0.5 * strip_rows + 0.45)
    cell = min(box.w / 8, dpi * 1.0)
    while n * height(cell) - cell * 0.45 > room_h and cell > dpi * 0.3:
        cell *= 0.95
    across = int(box.w // cell)
    x0 = box.x + (box.w - across * cell) / 2
    spare = max(0.0, room_h - (n * height(cell) - cell * 0.45))
    y = box.y
    step = height(cell) + (spare / (n - 1) if n > 1 else 0)   # the rows spread down the page
    mini = cell * 0.5
    per_strip = max(1, int((across * cell) // mini))
    out = []
    ctx.save()
    for ch in texts:
        count = strokes.count(lang, ch)
        for k in range(across):
            _square(ctx, x0 + k * cell, y, cell, lw)
        pad = cell * 0.06
        strokes.draw(ctx, lang, ch, x0 + pad, y + pad, cell - 2 * pad, numbers=True)
        grey = max(1, min(across - 2, across // 2 - 1))
        for k in range(1, 1 + grey):
            strokes.draw(ctx, lang, ch, x0 + k * cell + pad, y + pad, cell - 2 * pad, ink="#c4c4c4", before="#c4c4c4")
        sy = y + cell * 1.15
        for s in range(count):   # stroke by stroke: the new stroke in ink, the ones before it grey
            r, col = divmod(s, per_strip)
            mx, my = x0 + col * mini, sy + r * mini
            ctx.line_dash, ctx.stroke_style, ctx.line_width = (), "#888", max(1.0, lw * 0.5)
            ctx.stroke_rect(mx, my, mini, mini)
            strokes.draw(ctx, lang, ch, mx + mini * 0.08, my + mini * 0.08, mini * 0.84, upto=s + 1, before="#aaa",
                         width=mini * 0.84 * 0.06)
        out.append({"char": ch, "strokes": count, "x": x0, "y": y, "cell": cell})
        y += step
    ctx.set_font(credit_h * 0.55, 400)
    ctx.fill_style = "#888"
    ctx.text_align, ctx.text_baseline = "right", "alphabetic"
    ctx.fill_text(tr("Stroke order: {source}").format(source=strokes.CREDITS[lang].split(": ", 1)[1]),
                  box.x + box.w, box.y + box.h - credit_h * 0.2)
    ctx.restore()
    return {"rows": texts, "strokes": out, "squares": across}


def draw_squares(ctx, box, texts, lw, dpi):
    """Japanese, Chinese and Korean: rows of squares (マス目, 田字格), the text in ink, then in grey to trace, then empty
    squares."""
    from ..qt import hand_family
    family = hand_family(i18n.LANG)
    n = len(texts)
    longest = max(len(t) for t in texts)
    gap = 0.35   # between rows, in squares
    cell = min(box.h / (n * (1 + gap) - gap), box.w / max(8, 2 * longest + 2), dpi * 0.9)
    across = int(box.w // cell)
    x0 = box.x + (box.w - across * cell) / 2
    rows = max(n, min(2 * n, int((box.h + gap * cell) // (cell * (1 + gap)))))
    texts = [texts[k % n] for k in range(rows)]
    pitch = (box.h - cell) / (rows - 1) if rows > 1 else 0
    ctx.save()
    ctx.text_align, ctx.text_baseline = "center", "middle"
    for r, text in enumerate(texts):
        y = box.y + r * pitch
        copies = max(1, across // len(text))
        grey = max(1, copies - 1 - max(1, copies // 3)) if copies > 2 else copies - 1
        for k in range(across):   # the squares, each with a dotted cross
            _square(ctx, x0 + k * cell, y, cell, lw)
        ctx.set_font(cell * 0.78, 400, family)
        for copy in range(1 + grey):
            ctx.fill_style = "#000" if copy == 0 else "#bbb"
            for k, ch in enumerate(text):
                pos = copy * len(text) + k
                if pos < across:
                    ctx.fill_text(ch, x0 + (pos + 0.5) * cell, y + cell * 0.52)
    ctx.restore()
    return {"rows": texts, "squares": across}


def draw(ctx, box, rnd, c, settings=None, lw=1.0, dpi=300, filled_name="", **_opts):
    texts = lines_to_trace(rnd, c, settings, filled_name)
    if getattr(settings, "trace_source", "") == "strokes" and i18n.LANG in STROKE_LANGS and \
            all(strokes.has(i18n.LANG, t) for t in texts):
        return draw_strokes(ctx, box, texts, lw, dpi)
    if i18n.LANG in SQUARE_LANGS and in_squares(texts, settings):
        if vertical.is_down(settings, "trace_dir"):
            return draw_columns(ctx, box, texts, lw, dpi)
        return draw_squares(ctx, box, texts, lw, dpi)
    family, weight = font_for(settings)
    asc, xh, desc = guide_lines(family, weight)
    span = (asc + desc) / sum(PRINT_LINES[::2])   # how much taller than print letters a row's writing is
    room = box.w * 0.97
    ctx.save()
    # one size for the whole sheet: as big as the rows allow, but the widest text fits four times across (the
    # model, two to trace and a space to write it), so every row has something to trace
    ctx.set_font(100, weight, family)
    widest = max(ctx.measure_text(text) for text in texts) / 100
    if room * 0.98 / (widest * 2 + 0.6) < dpi * 0.45 and any(" " in text for text in texts):
        # too long to trace at a good size (a full name): each word of it on rows of its own
        words = [w for text in texts for w in text.split()]
        texts = [words[k % len(words)] for k in range(len(texts))]
        widest = max(ctx.measure_text(text) for text in texts) / 100
    tall = box.h / len(texts) * 0.66 / span

    def across(n):   # the size at which the widest text fits n times
        return room * 0.98 / (widest * n + max(0.6, widest * 0.35) * (n - 1))
    # four times across if that keeps it big enough, else three (the model, one to trace, the space). Too long
    # even for that at a size a child can trace: rows in pairs, the text in ink on one and dotted on the next
    pairs = across(3) < min(tall, dpi * 0.45)
    if pairs:
        fs = min(tall, across(1), dpi * 0.6)
        texts = [x for text in texts[: max(1, len(texts) // 2)] for x in (text, text)]
    else:
        fs = min(tall, across(4) if across(4) >= tall * 0.6 else across(3))
    rows = max(len(texts), min(2 * len(texts), 16, int(box.h // (fs * 1.6 * span))))   # smaller writing: more rows
    if pairs:
        rows -= rows % 2
    texts = [texts[k % len(texts)] for k in range(rows)]
    rh = box.h / rows
    dot = max(1.0, min(lw * 1.1, fs * 0.03))
    ctx.text_baseline, ctx.text_align = "alphabetic", "left"
    for r, text in enumerate(texts):
        # the writing (ascenders to descenders) in the middle of the row
        base = box.y + r * rh + (rh - fs * (asc + desc)) / 2 + fs * asc
        top, mid, tail = base - fs * asc, base - fs * xh, base + fs * desc
        for y, width, dash, colour in ((top, 0.5, (), "#999"), (mid, 0.5, (fs * 0.06, fs * 0.06), "#aaa"),
                                       (base, 0.9, (), "#555"), (tail, 0.4, (fs * 0.03, fs * 0.08), "#bbb")):
            ctx.line_width, ctx.line_dash, ctx.stroke_style = max(1.0, lw * width), dash, colour
            ctx.begin_path()
            ctx.move_to(box.x, y)
            ctx.line_to(box.x + box.w, y)
            ctx.stroke()
        ctx.line_dash = ()
        ctx.set_font(fs, weight, family)
        unit = ctx.measure_text(text)
        gap = max(fs * 0.6, unit * 0.35)
        width = min(unit, room)
        fits = max(1, int((room + gap) // (width + gap)))
        traced = 1 if pairs else max(1, fits - 1) if fits > 2 else fits   # leave the last place empty
        alone = pairs and r % 2 == 1   # in pairs: the second row of each is the dotted one
        x = box.x + fs * 0.15
        for k in range(traced):
            if k == 0 and not alone:   # the model, in solid ink
                ctx.fill_style = "#000"
                ctx.fill_text(text, x, base, room)
            else:        # then dotted outlines to trace
                ctx.line_width, ctx.stroke_style = dot, "#555"
                ctx.line_dash = (fs * 0.035, fs * 0.04)
                ctx.stroke_text(text, x, base, room)
                ctx.line_dash = ()
            x += width + gap
    ctx.restore()
    return {"rows": texts}
