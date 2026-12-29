"""Word of the day: one word, and boxes to get to know it: write it, spell it in letter boxes, clap its syllables
(colour a circle for each), draw it, say what it means, use it in a sentence, words that mean the same and its
opposite, and how well I know it (1 to 4).

The word is typed (up to 30 characters, printed as typed), or with none typed one of Inkline's for the age, written
in each language and picked by the seed: things to draw for ages 4-6 (complexity 1-3), describing and doing words
for 7-9 (4-7), richer words for 10 and up (8-10). Boxes: every box, the youngest's (write, spell, clap, draw, a
sentence, how well), or the meaning (no drawing: meaning, same and opposite, a sentence), or as complexity sets them
(the youngest's at 1-3, every box at 4-7, the meaning at 8-10). There's nothing to solve, so no answer page.
"""

import unicodedata

from .. import i18n, words_ko, words_zh
from ..i18n import tr
from ..rng import pick

BOXES = {"auto": "Automatic", "all": "Every box", "young": "Simple", "vocab": "Meaning"}
MAX_WORD = 30
CIRCLES = 6   # syllable circles: enough for most words a child meets

WORDS = {
    "en": [["apple", "rainbow", "rocket", "turtle", "castle", "pencil", "flower", "spider", "dragon", "garden",
            "jelly", "kitten"],
           ["enormous", "whisper", "gentle", "curious", "sparkle", "brave", "giggle", "tumble", "fierce", "cosy",
            "wander", "grumpy"],
           ["reluctant", "magnificent", "fragile", "persuade", "ancient", "determined", "gloomy", "abundant",
            "cautious", "vivid", "generous", "mysterious"]],
    "es": [["manzana", "arcoíris", "cohete", "tortuga", "castillo", "lápiz", "flor", "araña", "dragón", "jardín",
            "gatito", "mariposa"],
           ["enorme", "susurrar", "suave", "curioso", "brillar", "valiente", "reír", "tropezar", "feroz", "acogedor",
            "pasear", "gruñón"],
           ["reacio", "magnífico", "frágil", "convencer", "antiguo", "decidido", "sombrío", "abundante", "prudente",
            "intenso", "generoso", "misterioso"]],
    "fr": [["pomme", "arc-en-ciel", "fusée", "tortue", "château", "crayon", "fleur", "araignée", "dragon", "jardin",
            "chaton", "papillon"],
           ["énorme", "chuchoter", "doux", "curieux", "briller", "courageux", "rigoler", "dégringoler", "féroce",
            "douillet", "flâner", "grognon"],
           ["réticent", "magnifique", "fragile", "persuader", "ancien", "déterminé", "lugubre", "abondant", "prudent",
            "éclatant", "généreux", "mystérieux"]],
    "pt": [["maçã", "arco-íris", "foguete", "tartaruga", "castelo", "lápis", "flor", "aranha", "dragão", "jardim",
            "gatinho", "borboleta"],
           ["enorme", "sussurrar", "suave", "curioso", "brilhar", "corajoso", "rir", "tropeçar", "feroz", "aconchegante",
            "passear", "rabugento"],
           ["relutante", "magnífico", "frágil", "convencer", "antigo", "determinado", "sombrio", "abundante",
            "cauteloso", "vívido", "generoso", "misterioso"]],
    "de": [["Apfel", "Regenbogen", "Rakete", "Schildkröte", "Burg", "Bleistift", "Blume", "Spinne", "Drache", "Garten",
            "Kätzchen", "Schmetterling"],
           ["riesig", "flüstern", "sanft", "neugierig", "funkeln", "mutig", "kichern", "purzeln", "wild", "gemütlich",
            "wandern", "mürrisch"],
           ["zögerlich", "prächtig", "zerbrechlich", "überzeugen", "uralt", "entschlossen", "düster", "reichlich",
            "vorsichtig", "lebhaft", "großzügig", "geheimnisvoll"]],
    "it": [["mela", "arcobaleno", "razzo", "tartaruga", "castello", "matita", "fiore", "ragno", "drago", "giardino",
            "gattino", "farfalla"],
           ["enorme", "sussurrare", "gentile", "curioso", "scintillare", "coraggioso", "ridacchiare", "ruzzolare",
            "feroce", "accogliente", "girovagare", "brontolone"],
           ["riluttante", "magnifico", "fragile", "convincere", "antico", "determinato", "cupo", "abbondante", "prudente",
            "vivace", "generoso", "misterioso"]],
    "nl": [["appel", "regenboog", "raket", "schildpad", "kasteel", "potlood", "bloem", "spin", "draak", "tuin",
            "poesje", "vlinder"],
           ["enorm", "fluisteren", "zacht", "nieuwsgierig", "schitteren", "dapper", "giechelen", "tuimelen", "woest",
            "gezellig", "wandelen", "chagrijnig"],
           ["aarzelend", "prachtig", "breekbaar", "overtuigen", "eeuwenoud", "vastberaden", "somber", "overvloedig",
            "voorzichtig", "levendig", "vrijgevig", "geheimzinnig"]],
    "pl": [["jabłko", "tęcza", "rakieta", "żółw", "zamek", "ołówek", "kwiat", "pająk", "smok", "ogród", "kotek",
            "motyl"],
           ["ogromny", "szeptać", "łagodny", "ciekawski", "błyszczeć", "odważny", "chichotać", "koziołkować", "groźny",
            "przytulny", "wędrować", "marudny"],
           ["niechętny", "wspaniały", "kruchy", "przekonywać", "starożytny", "zdeterminowany", "ponury", "obfity",
            "ostrożny", "barwny", "hojny", "tajemniczy"]],
    "sv": [["äpple", "regnbåge", "raket", "sköldpadda", "slott", "penna", "blomma", "spindel", "drake", "trädgård",
            "kattunge", "fjäril"],
           ["enorm", "viska", "mjuk", "nyfiken", "glittra", "modig", "fnissa", "ramla", "vild", "mysig", "vandra",
            "sur"],
           ["motvillig", "magnifik", "skör", "övertyga", "uråldrig", "beslutsam", "dyster", "riklig", "försiktig",
            "livfull", "generös", "mystisk"]],
    "uk": [["яблуко", "веселка", "ракета", "черепаха", "замок", "олівець", "квітка", "павук", "дракон", "сад",
            "кошеня", "метелик"],
           ["величезний", "шепотіти", "лагідний", "допитливий", "виблискувати", "хоробрий", "хихотіти",
            "перекидатися", "грізний", "затишний", "мандрувати", "буркотливий"],
           ["неохочий", "чудовий", "крихкий", "переконувати", "стародавній", "рішучий", "похмурий", "рясний",
            "обережний", "барвистий", "щедрий", "таємничий"]],
    "ru": [["яблоко", "радуга", "ракета", "черепаха", "замок", "карандаш", "цветок", "паук", "дракон", "сад",
            "котёнок", "бабочка"],
           ["огромный", "шептать", "нежный", "любопытный", "сверкать", "храбрый", "хихикать", "кувыркаться",
            "грозный", "уютный", "странствовать", "ворчливый"],
           ["неохотный", "великолепный", "хрупкий", "убеждать", "древний", "решительный", "мрачный", "обильный",
            "осторожный", "яркий", "щедрый", "таинственный"]],
    # Japanese: in kana, so the spelling boxes take one kana each and the circles count its beats (mora)
    "ja": [["りんご", "にじ", "ロケット", "かめ", "おしろ", "えんぴつ", "ひまわり", "ちょうちょ", "さかな", "にわ",
            "こねこ", "ゆきだるま"],
           ["おおきい", "ささやく", "やさしい", "きらきら", "ゆうき", "くすくす", "ころがる", "ふしぎ", "ぽかぽか",
            "さんぽ", "わくわく", "ぷんぷん"],
           ["しんちょう", "すばらしい", "こわれやすい", "せっとく", "むかし", "けっしん", "どんより", "ゆたか",
            "ていねい", "あざやか", "おもいやり", "なぞめいた"]],
    "ar": [["تفاحة", "صاروخ", "سلحفاة", "قلعة", "قلم", "زهرة", "عنكبوت", "تنين", "حديقة", "فراشة", "قطة", "مظلة"],
           ["ضخم", "يهمس", "لطيف", "فضولي", "يلمع", "شجاع", "يضحك", "يتعثر", "شرس", "دافئ", "يتجول", "غاضب"],
           ["متردد", "رائع", "هش", "يقنع", "قديم", "عازم", "كئيب", "وفير", "حذر", "ساطع", "كريم", "غامض"]],
    "he": [["תפוח", "קשת", "טיל", "צב", "טירה", "עיפרון", "פרח", "עכביש", "דרקון", "גינה", "פרפר", "חתלתול"],
           ["ענק", "לוחש", "עדין", "סקרן", "נוצץ", "אמיץ", "מצחקק", "מתגלגל", "פראי", "נעים", "משוטט", "רגזן"],
           ["מהסס", "מרהיב", "שביר", "לשכנע", "עתיק", "נחוש", "קודר", "שופע", "זהיר", "ססגוני", "נדיב", "מסתורי"]],
}
WORDS["zh"] = words_zh.WORDS_OF_THE_DAY   # (inkengine/words_zh.py and words_ko.py)
WORDS["ko"] = words_ko.WORDS_OF_THE_DAY

# each box: (heading, how tall it is, half the width)
HEADINGS = {"write": "Write it", "spell": "Spell it", "syll": "Clap it: colour a circle for each syllable",
            "draw": "Draw it", "meaning": "What it means", "sentence": "Use it in a sentence",
            "same": "Same meaning", "opposite": "Opposite", "rate": "How well do I know it?"}
LAYOUTS = {
    "young": [("write", 1.0, False), ("spell", 1.0, True), ("syll", 1.0, True), ("draw", 3.2, False),
              ("sentence", 1.4, False), ("rate", 0.9, False)],
    "all": [("write", 0.9, False), ("spell", 1.0, True), ("syll", 1.0, True), ("draw", 2.0, False),
            ("meaning", 1.1, False), ("sentence", 1.3, False), ("same", 1.1, True), ("opposite", 1.1, True),
            ("rate", 0.9, False)],
    "vocab": [("write", 0.9, False), ("spell", 1.0, True), ("syll", 1.0, True), ("meaning", 1.5, False),
              ("same", 1.4, True), ("opposite", 1.4, True), ("sentence", 1.8, False), ("rate", 0.9, False)],
}
_HIDDEN = {"‎", "‏", "‪", "‫", "‬", "‭", "‮", "⁦", "⁧", "⁨", "⁩"}


def clean_word(text):
    """The word as it may be printed: one line, no control or direction-changing characters, up to 30 characters."""
    text = "".join(" " if unicodedata.category(ch)[0] == "C" else ch for ch in (text or "") if ch not in _HIDDEN)
    return " ".join(text.split())[:MAX_WORD].strip()


def level_for(c):
    return 0 if c <= 3 else 1 if c <= 7 else 2


def style_for(c, settings=None):
    s = getattr(settings, "wotd_boxes", "auto")
    if s in LAYOUTS:
        return s
    return "young" if c <= 3 else "all" if c <= 7 else "vocab"


def the_word(rnd, c, settings=None):
    """The typed word, else a seeded pick from Inkline's for the age in the language."""
    typed = clean_word(getattr(settings, "wotd_word", ""))
    if typed:
        return typed
    pool = WORDS.get(i18n.LANG, WORDS["en"])[level_for(c)]
    return pool[pick(rnd, len(pool))]


def _lines(ctx, x, y, w, h, n, lw, handwriting=False):
    """n writing lines in the box; handwriting lines have a dashed middle."""
    step = h / n
    for k in range(n):
        base = y + step * (k + 0.85)
        ctx.stroke_style = "#777"
        ctx.line_width = max(1.0, lw * 0.5)
        ctx.begin_path()
        ctx.move_to(x, base)
        ctx.line_to(x + w, base)
        ctx.stroke()
        if handwriting:
            ctx.line_dash = (lw * 3, lw * 3)
            ctx.begin_path()
            ctx.move_to(x, base - step * 0.32)
            ctx.line_to(x + w, base - step * 0.32)
            ctx.stroke()
            ctx.line_dash = ()
            ctx.begin_path()
            ctx.move_to(x, base - step * 0.64)
            ctx.line_to(x + w, base - step * 0.64)
            ctx.stroke()
    ctx.stroke_style = "#000"


def _fit(ctx, text, size, room, weight):
    ctx.set_font(size, weight)
    w = ctx.measure_text(text)
    if w > room:
        size = size * room / w
        ctx.set_font(size, weight)
    return size


def _box(ctx, key, word, x, y, w, h, lw, fs):
    ctx.line_width = max(1.0, lw * 0.9)
    ctx.stroke_rect(x, y, w, h)
    pad = fs * 0.5
    ctx.fill_style = "#000"
    ctx.text_align, ctx.text_baseline = "left", "alphabetic"
    _fit(ctx, tr(HEADINGS[key]), fs, (w - 2 * pad) * 0.96, 700)   # (in large print, kept from shrinking: squeezed)
    ctx.fill_text(tr(HEADINGS[key]), x + pad, y + pad + fs * 0.8, (w - 2 * pad) * 0.96)
    ix, iy, iw, ih = x + pad, y + pad + fs * 1.3, w - 2 * pad, h - 2 * pad - fs * 1.3
    if ih <= 0:
        return
    if key == "write":
        _lines(ctx, ix, iy, iw, ih, 1, lw, handwriting=True)
    elif key == "spell":
        letters = [ch for ch in word if not ch.isspace()]
        n = max(1, len(letters))
        s = min(ih * 0.9, iw / n)
        ctx.line_width = max(1.0, lw * 0.6)
        for k in range(n):
            ctx.stroke_rect(ix + (iw - s * n) / 2 + k * s, iy + (ih - s) / 2, s, s)
    elif key == "syll":
        r = min(ih * 0.4, iw / CIRCLES * 0.38)
        step = iw / CIRCLES
        ctx.line_width = max(1.0, lw * 0.7)
        for k in range(CIRCLES):
            ctx.begin_path()
            ctx.arc(ix + step * (k + 0.5), iy + ih / 2, r, 0, 6.283185307179586)
            ctx.stroke()
    elif key in ("meaning", "sentence", "same", "opposite"):
        n = max(1, min(4, int(ih / (fs * 2.2))))
        _lines(ctx, ix, iy, iw, ih, n, lw)
    elif key == "rate":
        r = min(ih * 0.3, iw / 4 * 0.2)
        step = iw / 4
        cy = iy + r * 1.1
        for k in range(4):
            cx = ix + step * (k + 0.5)
            ctx.line_width = max(1.0, lw * 0.7)
            ctx.begin_path()
            ctx.arc(cx, cy, r, 0, 6.283185307179586)
            ctx.stroke()
            ctx.text_align, ctx.text_baseline = "center", "middle"
            ctx.set_font(r * 1.1, 700)
            ctx.fill_text(str(k + 1), cx, cy)
        small = min(fs * 0.8, ih - r * 2.3)
        if small > fs * 0.3:
            ctx.text_baseline = "alphabetic"
            for k, text in ((0, tr("New to me")), (3, tr("I can use it"))):
                _fit(ctx, text, small, step * 1.6, 400)
                base = cy + r + small * 1.2
                if ctx.st.font_size > small:   # large print kept it from shrinking: below the circles, in the box
                    base = min(cy + r + ctx.st.font_size * 1.05, y + h - pad * 0.4)
                ctx.text_align = "left" if k == 0 else "right"
                ctx.fill_text(text, ix if k == 0 else ix + iw, base, step * 1.6)
    # draw: an empty box


def _rows(items):
    """Boxes into rows: two halves side by side share a row."""
    rows, i = [], 0
    while i < len(items):
        key, h, half = items[i]
        if half and i + 1 < len(items) and items[i + 1][2]:
            rows.append(([key, items[i + 1][0]], max(h, items[i + 1][1])))
            i += 2
        else:
            rows.append(([key], h))
            i += 1
    return rows


def draw(ctx, box, rnd, c, settings=None, lw=1.0, dpi=300, solve=False, **_opts):
    word = the_word(rnd, c, settings)
    style = style_for(c, settings)
    gap = min(box.w, box.h) * 0.022
    ctx.save()
    ctx.fill_style = ctx.stroke_style = "#000"
    # the word, big, under "Word of the day"
    band = box.h * 0.13
    label = min(dpi * 0.14, band * 0.22)
    ctx.text_align, ctx.text_baseline = "center", "alphabetic"
    ctx.fill_style = "#555"
    _fit(ctx, tr("Word of the day"), label, box.w, 500)
    ctx.fill_text(tr("Word of the day"), box.x + box.w / 2, box.y + label)
    ctx.fill_style = "#000"
    size = _fit(ctx, word, band * 0.62, box.w * 0.9, 800)
    ctx.fill_text(word, box.x + box.w / 2, box.y + label * 1.3 + size * 0.85)
    top = box.y + band + gap
    items = LAYOUTS[style]
    landscape = box.w > box.h * 1.15
    fs = min(dpi * 0.13, box.h * 0.024, box.w * 0.032)
    rows = _rows(items)
    if landscape:   # two columns, the rows shared out between them by height, in order
        total, acc, cut = sum(h for _keys, h in rows), 0, len(rows)
        for i, (_keys, h) in enumerate(rows):
            if acc + h / 2 > total / 2:
                cut = i
                break
            acc += h
        cw = (box.w - gap) / 2
        columns = [(box.x, rows[:cut]), (box.x + cw + gap, rows[cut:])]
    else:
        cw = box.w
        columns = [(box.x, rows)]
    for cx, part in columns:
        total = sum(h for _keys, h in part)
        room = box.y + box.h - top - gap * (len(part) - 1)
        y = top
        for keys, h in part:
            rh = room * h / total
            bw = (cw - gap * (len(keys) - 1)) / len(keys)
            for i, key in enumerate(keys):
                _box(ctx, key, word, cx + i * (bw + gap), y, bw, rh, lw, fs)
            y += rh + gap
    ctx.restore()
    return {"word": word, "style": style, "boxes": [k for k, _h, _half in items]}
