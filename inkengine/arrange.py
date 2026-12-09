"""Pages you arrange yourself: a page made of boxes, each holding a design, a text box, a line, the title or the
"Name ____" line, placed where you put them (Create → Design → Arrange the page).

A layout is a list of items, each a dict:

    {"kind": "design", "box": [x, y, w, h], "n": 1, "gen": "maze", "complexity": 4, ...}
    {"kind": "text", "box": [...], "text": "Colour the shapes", "size": 18, "align": "start", "bold": False}
    {"kind": "line", "box": [...]}            # a divider along the box's longer side
    {"kind": "title", "box": [...]}           # the page's title (Page text → Title)
    {"kind": "name", "box": [...]}            # the "Name ____" line
    {"kind": "picture", "box": [...], "picture": "house"}   # one of Inkline's own line pictures (pictures.py)
    {"kind": "image", "box": [...], "image": "<base64 JPEG>", "style": "line", "name": "dog.jpg",
     "brightness": 0, "contrast": 110}       # your own picture, with its own tone (as the Photo page's controls)

The box is in shares of the printable area (inside the margins, above a booklet's page number), measured from its
top left corner, so another paper size or orientation keeps the proportions. A design item takes the page's settings
with its own (any of page.PAGE_KEYS) on top, like a booklet page built page by page; its seed is the page's plus
n × 7919 (the same step a sheet of several designs takes), so a new design for the page gives every design on it a
new one, and deleting an item never changes the others. An item may carry its own "seed" instead.

A text box's "start" and "end" alignment follow the language's direction: start is the left in English, the right in
Arabic and Hebrew. In those languages the whole arranged page is drawn mirrored too, as page.py mirrors its own
layouts (the title on the right, the first design of a sheet on the right): each box at the other side (page_box()),
its contents the right way round. The layout itself is kept as it is, so a template made in English puts its title on
the right in Arabic and back on the left in English; the preview's boxes show (and are dragged) where they're drawn.

A picture (one of Inkline's) is drawn as large as fits in the middle of its box, in the page's line weight. An image
is the teacher's own picture, kept in the layout itself (image_data(): grey, at most IMAGE_SIDE pixels across, as a
JPEG in base64), so a project, a remembered page and undo all keep it without a file beside them; it's drawn whole in
its box (fit inside) in one of IMAGE_STYLES, with its own brightness and contrast, as the Photo page draws a photo. At most MAX_IMAGES a page. Templates
leave images out, as they leave photos out (inkapp/template.py).

Everything read from a file goes through clean_layout(): unknown kinds are dropped, boxes are brought inside the
page, numbers into their range and text to its length; at most MAX_ITEMS items. Overlapping boxes are allowed.
"""

import base64
import binascii
import hashlib
import math
import re
from dataclasses import replace

from .box import Box

ITEM_KINDS = ("design", "text", "line", "title", "name", "picture", "image")
PICTURE_KINDS = ("picture", "image")   # what a file needs format 3 for: an older Inkline would drop them
MAX_ITEMS = 12
MIN_SIZE = 0.03          # the smallest box, as a share of the area each way
MAX_TEXT = 600
TEXT_SIZES = (6, 96)     # points
TEXT_SIZE = 16
ALIGNS = ("start", "center", "end")
MAX_SLOT = 999
SEED_STEP = 7919         # as page.panel_specs: a sheet laid out the same way keeps its designs
PICTURE = "star"         # a new picture box's picture
# the photo styles an image can be drawn in: those that are a picture by themselves (colour by number, a nonogram and
# a dot-to-dot are puzzles with keys and answers of their own, on the Photo page)
IMAGE_STYLES = ("fs", "atkinson", "bayer", "halftone", "engrave", "stipple", "threshold", "line")
IMAGE_STYLE = "fs"       # as the Photo page starts
IMAGE_SIDE = 1200        # pixels across the longer side, at most: 4 inches at 300 dpi
MAX_IMAGE = 1_000_000    # characters of base64, at most (a 1200-pixel grey JPEG is usually under 300 000)
MAX_IMAGES = 4           # images on a page
MAX_NAME = 80
BRIGHTNESS, CONTRAST = (-100, 100), (20, 300)   # an image's tone: the Photo page's ranges (page.RANGES)
_B64 = re.compile(r"[A-Za-z0-9+/]*={0,2}")


def _num(v):
    if isinstance(v, bool):
        return None
    try:
        f = float(v)
    except (TypeError, ValueError, OverflowError):
        return None
    return f if math.isfinite(f) else None


def clean_box(v):
    """[x, y, w, h] inside the area (0..1 each way, at least MIN_SIZE across), or None when it isn't four numbers."""
    if not isinstance(v, (list, tuple)) or len(v) != 4:
        return None
    nums = [_num(n) for n in v]
    if any(n is None for n in nums):
        return None
    x, y, w, h = nums
    w, h = max(MIN_SIZE, min(1.0, w)), max(MIN_SIZE, min(1.0, h))
    x, y = max(0.0, min(1.0 - w, x)), max(0.0, min(1.0 - h, y))
    return [round(x, 5), round(y, 5), round(w, 5), round(h, 5)]


def clean_item(d, types=None, choices=None, personal=()):
    """One item as it may be drawn, or None when it can't be (no kind this version knows, no box). personal: page
    keys left out (a template's: names typed for name pages)."""
    from .page import PAGE_KEYS, PAGE_ONLY, clean_page
    if not isinstance(d, dict) or d.get("kind") not in ITEM_KINDS:
        return None
    box = clean_box(d.get("box"))
    if box is None:
        return None
    kind = d["kind"]
    out = {"kind": kind, "box": box}
    if kind == "design":
        page = clean_page({k: v for k, v in d.items() if k in PAGE_KEYS + PAGE_ONLY and k not in personal}, types, choices)
        out.update(page)
        n = _num(d.get("n", 0))
        out["n"] = int(max(0, min(MAX_SLOT, n))) if n is not None else 0
    elif kind == "text":
        text = d.get("text", "")
        out["text"] = (text if isinstance(text, str) else str(text) if isinstance(text, (int, float)) else "")[:MAX_TEXT]
        size = _num(d.get("size", TEXT_SIZE))
        out["size"] = int(max(TEXT_SIZES[0], min(TEXT_SIZES[1], size))) if size is not None else TEXT_SIZE
        out["align"] = d.get("align") if d.get("align") in ALIGNS else "start"
        out["bold"] = d.get("bold") is True or str(d.get("bold")).lower() == "true"
    elif kind == "picture":
        from .pictures import PICTURES
        out["picture"] = d.get("picture") if d.get("picture") in PICTURES else PICTURE
    elif kind == "image":
        data = d.get("image")
        if not isinstance(data, str) or not data or len(data) > MAX_IMAGE or len(data) % 4 or not _B64.fullmatch(data):
            return None   # nothing to draw
        out["image"] = data
        out["style"] = d.get("style") if d.get("style") in IMAGE_STYLES else IMAGE_STYLE
        name = d.get("name", "")
        out["name"] = name[:MAX_NAME] if isinstance(name, str) else ""
        from .page import Settings
        for key, (lo, hi) in (("brightness", BRIGHTNESS), ("contrast", CONTRAST)):
            v = _num(d.get(key, getattr(Settings, key)))
            out[key] = int(round(max(lo, min(hi, v)))) if v is not None else getattr(Settings, key)
    return out


def clean_layout(v, types=None, choices=None, personal=()):
    """A layout as read from a file: [] for anything that isn't a list; items that can't be drawn left out."""
    if not isinstance(v, list):
        return []
    out, images = [], 0
    for d in v[:MAX_ITEMS * 2]:
        item = clean_item(d, types, choices, personal)
        if item is not None and item["kind"] == "image":
            images += 1
            if images > MAX_IMAGES:
                continue
        if item is not None:
            out.append(item)
    return out[:MAX_ITEMS]


def has_pictures(items):
    """Whether a layout has a picture or an image, which an Inkline before 8.0 would leave out."""
    return any(it.get("kind") in PICTURE_KINDS for it in items or [])


def images(items):
    return [it for it in items if it.get("kind") == "image"]


# --- images: the teacher's own pictures, kept in the layout ---------------------------------------------------
def image_data(img):
    """A QImage as an image item keeps it: grey, at most IMAGE_SIDE pixels across, a JPEG (a PNG where this Qt can't
    write JPEG) in base64. None for an empty picture."""
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt
    from PySide6.QtGui import QColor, QImage, QPainter
    from .qt import ensure_app
    ensure_app()
    if img is None or img.isNull():
        return None
    if max(img.width(), img.height()) > IMAGE_SIDE:
        img = img.scaled(IMAGE_SIDE, IMAGE_SIDE, Qt.AspectRatioMode.KeepAspectRatio,
                         Qt.TransformationMode.SmoothTransformation)
    flat = QImage(img.size(), QImage.Format.Format_RGB32)   # transparent parts on white paper
    flat.fill(QColor("white"))
    p = QPainter(flat)
    p.drawImage(0, 0, img)
    p.end()
    grey = flat.convertToFormat(QImage.Format.Format_Grayscale8)
    for fmt, quality in (("JPEG", 88), ("PNG", -1)):
        buf = QByteArray()
        dev = QBuffer(buf)
        dev.open(QIODevice.OpenModeFlag.WriteOnly)
        if grey.save(dev, fmt, quality):
            dev.close()
            data = base64.b64encode(bytes(buf.data())).decode("ascii")
            return data if len(data) <= MAX_IMAGE else None
    return None


_photos = {}   # an image's data (its digest) -> its photo.Photo, so the Photo page's conversion cache keeps it


def image_photo(data):
    """The photo.Photo an image item is drawn from, or None when its data isn't a picture."""
    from PySide6.QtCore import QByteArray
    from PySide6.QtGui import QImage
    from .photo import Photo
    from .qt import ensure_app
    key = hashlib.sha1(data.encode("ascii", "replace")).hexdigest()
    if key in _photos:
        return _photos[key]
    ensure_app()
    img = QImage()
    try:
        raw = base64.b64decode(data, validate=True)
    except (binascii.Error, ValueError):
        raw = b""
    ph = None
    if raw and img.loadFromData(QByteArray(raw)):
        ph = Photo(img.convertToFormat(QImage.Format.Format_ARGB32), name="image")
    if len(_photos) >= 16:   # a few pages' worth
        _photos.pop(next(iter(_photos)))
    _photos[key] = ph
    return ph


def image_settings(s, it):
    """The settings an image is drawn with: its style, fit inside its box, its own brightness and contrast, and the
    Photo page's other controls as they start (an image on a worksheet doesn't follow the photo being converted)."""
    from .page import Settings
    d = Settings()
    return replace(s, style=it.get("style", IMAGE_STYLE), fit="contain", brightness=it.get("brightness", d.brightness),
                   contrast=it.get("contrast", d.contrast), threshold=d.threshold, dot=d.dot, invert=False)


def free_slot(items):
    """The next design's n: one no design on the page has."""
    used = {it.get("n", 0) for it in items if it.get("kind") == "design"}
    return next(n for n in range(MAX_SLOT + 1) if n not in used or n == MAX_SLOT)


def item_seed(item, page_seed):
    if "seed" in item:
        return int(item["seed"]) & 0xFFFFFFFF
    return (int(page_seed) + int(item.get("n", 0)) * SEED_STEP) & 0xFFFFFFFF


def item_opts(item):
    """A design item's own settings (what it draws with over the page's)."""
    from .page import PAGE_KEYS
    return {k: item[k] for k in PAGE_KEYS if k in item and k not in ("gen", "seed", "complexity")}


def designs(items):
    return [it for it in items if it.get("kind") == "design"]


def first_gen(items, default):
    return next((it["gen"] for it in designs(items) if it.get("gen")), default)


# --- where things go --------------------------------------------------------------------------------------------
def layout_area(g, spec):
    """The area a layout's boxes are shares of: inside the margins, above the page number when there is one."""
    x, y, w, h = g.box
    if getattr(spec, "page_no", 0):
        h -= g.dpi * 0.5 * g.scale * 0.6
    return Box(x, y, w, h)


def item_rect(area, box):
    x, y, w, h = box
    return Box(area.x + x * area.w, area.y + y * area.h, w * area.w, h * area.h)


def to_share(area, b):
    return [(b.x - area.x) / area.w, (b.y - area.y) / area.h, b.w / area.w, b.h / area.h]


def mirrored(items):
    """The layout flipped left to right (for a language written right to left): each box at the other side. (Its own
    inverse: mirrored(mirrored(items)) is items.)"""
    return [{**it, "box": [round(1 - it["box"][0] - it["box"][2], 5), *it["box"][1:]]} for it in items]


def page_box(box):
    """Where an item's box is drawn: as arranged, or at the other side in a language written right to left."""
    return [round(1 - box[0] - box[2], 5), *box[1:]] if rtl() else box


def shown(items):
    """The layout as it's drawn (mirrored in Arabic and Hebrew): what the preview's boxes show."""
    return mirrored(items) if rtl() else items


# --- starting layouts -------------------------------------------------------------------------------------------
STARTS = {"one": "One design", "halves": "Two, stacked", "sides": "Two, in a row", "banner": "Three",
          "quarters": "Four", "blank": "Blank page"}


def starting_layout(s, start=None):
    """A layout that draws as the page does now: its sheet of designs (or start: a STARTS key), with the title and
    Name line where the page's top band puts them. "blank" keeps only those."""
    from .page import PageSpec, design_box, geometry, sheet_boxes, sheet_gens
    start = start or (s.sheet if s.sheet in STARTS else "one")
    g = geometry(s, 150)
    header = bool(s.title.strip() or s.name_line)
    spec = PageSpec(kind="design", title=s.title.strip(), name=s.name_line, header=header)
    area = layout_area(g, spec)
    items = []
    band = g.dpi * 0.5 / area.h
    if header:
        if s.title.strip() or not s.name_line:
            items.append({"kind": "title", "box": clean_box([0, 0, 0.55 if s.name_line else 1.0, band])})
        if s.name_line:
            items.append({"kind": "name", "box": clean_box([0.6, 0, 0.4, band])})
    if start != "blank":
        box = design_box(g, spec, replace(s, frame=False))
        gens = sheet_gens(replace(s, sheet=start)) if start != "one" else [s.gen]
        for n, (gen, b) in enumerate(zip(gens, sheet_boxes(box, start, g.dpi * 0.3))):
            items.append({"kind": "design", "box": clean_box(to_share(area, b)), "n": n, "gen": gen})
    return items


def with_page_keys(items, s):
    """The layout with every design item holding all of its settings (page.PAGE_KEYS but the seed), those it hasn't
    got taken from s: what the page's settings are now stays each design's, whichever one Create's controls show."""
    from .page import PAGE_KEYS
    base = {k: getattr(s, k) for k in PAGE_KEYS if k != "seed"}
    return [{**base, **it} if it.get("kind") == "design" else it for it in items]


def _overlap(a, b):
    return max(0.0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])) * max(0.0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))


def free_place(items, w, h, steps=24):
    """Where a w × h box covers least of the boxes already there (nearest the middle among equals)."""
    best = None
    for j in range(steps + 1):
        for i in range(steps + 1):
            x, y = (1 - w) * i / steps, (1 - h) * j / steps
            box = [x, y, w, h]
            cover = sum(_overlap(box, it["box"]) for it in items)
            far = (x + w / 2 - 0.5) ** 2 + (y + h / 2 - 0.5) ** 2
            if best is None or (round(cover, 6), far) < best[0]:
                best = ((round(cover, 6), far), box)
    return best[1]


def new_item(kind, items, gen=None, box=None, image=None, name="", aspect=None):
    """A new item of a kind, in a free place near the middle (a design: gen; an image: its data from image_data(), the
    file's name, and aspect, its width over its height as a share of the area each way, for a box its shape)."""
    sizes = {"design": (0.5, 0.4), "text": (0.6, 0.08), "line": (0.8, 0.02), "title": (0.55, 0.06), "name": (0.4, 0.06),
             "picture": (0.3, 0.22), "image": (0.45, 0.34)}
    w, h = sizes[kind]
    if kind == "image" and aspect:   # the picture's own shape, about as big
        w, h = (min(0.6, 0.39 * math.sqrt(aspect)), 0) if aspect >= 1 else (0, min(0.5, 0.39 / math.sqrt(aspect)))
        w, h = (w, w / aspect) if w else (h * aspect, h)
    if box is None:
        box = free_place(items, w, h)
    item = {"kind": kind, "box": clean_box(box)}
    if kind == "design":
        item.update(gen=gen or "maze", n=free_slot(items))
    elif kind == "text":
        from .i18n import tr
        item.update(text=tr("Your text"), size=TEXT_SIZE, align="start", bold=False)
    elif kind == "picture":
        item["picture"] = PICTURE
    elif kind == "image":
        from .page import Settings
        item.update(image=image or "", style=IMAGE_STYLE, name=(name or "")[:MAX_NAME], brightness=Settings.brightness,
                    contrast=Settings.contrast)
    return item


# --- drawing ----------------------------------------------------------------------------------------------------
def rtl():
    """Whether the page is written right to left (Arabic, Hebrew: i18n.is_rtl)."""
    from . import i18n
    return i18n.is_rtl()


def frame_inset(s, g):
    """How far a design sits inside its box when it has a border round it (Draw a border around the design)."""
    from .page import line_width
    return line_width(s, g) * 8 if s.frame else 0


def design_specs(g, spec, s, items=None):
    """A PageSpec for each design item, at its place on the page (as a sheet's panels are): panel_box is where the
    design itself is drawn (inside its border, with one)."""
    from .page import PageSpec, pattern_name
    from .i18n import tr
    area = layout_area(g, spec)
    inset = frame_inset(s, g)
    out = []
    for k, it in enumerate(spec.layout if items is None else items):
        if it.get("kind") != "design":
            continue
        gen = it.get("gen") or spec.gen
        opts = {**(spec.opts or {}), **item_opts(it)}
        name = tr(pattern_name(gen, s, opts))
        out.append(PageSpec(kind="design", gen=gen, seed=item_seed(it, spec.seed), c=int(it.get("complexity", spec.c)),
                            header=False, title="", name=False, opts=opts, panel_box=item_rect(area, page_box(it["box"])).inset(inset),
                            label=name, idx=k, filled_name=spec.filled_name,
                            key_label=f"{spec.key_label} · {name}" if spec.key_label else ""))
    return out


def solved_items(g, spec, s):
    """The design items whose answers go on the answer page: puzzles (and colour by number), not left out."""
    from .page import has_answer, page_settings
    out = []
    for d in design_specs(g, spec, s):
        if spec.layout[d.idx].get("answer", True) is False:
            continue
        if has_answer(d.gen, page_settings(s, d)):
            out.append(d)
    return out


def has_answers(spec, s):
    from .page import geometry
    return bool(spec.layout) and bool(solved_items(geometry(s, 72), spec, s))


def draw_text(ctx, g, b, it):
    from .linebreak import wrap
    if not it.get("text", "").strip():
        return
    fs = it.get("size", TEXT_SIZE) / 72 * g.dpi * g.scale
    ctx.save()
    ctx.begin_path()
    ctx.rect(*b)
    ctx.clip()
    ctx.set_font(fs, 700 if it.get("bold") else 400)
    ctx.fill_style, ctx.text_baseline = "#000", "alphabetic"
    align = it.get("align", "start")
    if align != "center" and rtl():
        align = "end" if align == "start" else "start"
    ctx.text_align = {"start": "left", "center": "center", "end": "right"}[align]
    x = {"left": b.x, "center": b.x + b.w / 2, "right": b.x + b.w}[ctx.text_align]
    y = b.y + fs
    for para in it["text"].split("\n"):
        for line in wrap(ctx.measure_text, para, b.w) or [""]:
            if y - fs * 0.8 > b.y + b.h:
                break
            ctx.fill_text(line, x, y)
            y += fs * 1.3
    ctx.restore()


def draw_line(ctx, b, lw):
    ctx.save()
    ctx.line_width = max(1.0, lw * 0.6)
    ctx.begin_path()
    if b.w >= b.h:
        ctx.move_to(b.x, b.y + b.h / 2)
        ctx.line_to(b.x + b.w, b.y + b.h / 2)
    else:
        ctx.move_to(b.x + b.w / 2, b.y)
        ctx.line_to(b.x + b.w / 2, b.y + b.h)
    ctx.stroke()
    ctx.restore()


def draw_title(ctx, b, text):
    if not text:
        return
    fs = b.h * 0.44
    ctx.save()
    ctx.set_font(fs, 700)
    ctx.fill_style, ctx.text_baseline = "#000", "alphabetic"
    end = rtl()
    ctx.text_align = "right" if end else "left"
    ctx.fill_text(text, b.x + b.w if end else b.x, b.y + fs, b.w)
    ctx.restore()


def draw_name(ctx, g, b, filled=""):
    from .page import name_line
    fs = b.h * 0.44
    if rtl():   # "Name" at the box's right, the line to its left (as page.py's band draws it)
        ctx.mirror(b.x + b.w / 2)
    ctx.fill_style, ctx.text_baseline, ctx.text_align = "#000", "alphabetic", "left"
    name_line(ctx, g, b.x, b.y + fs, b.x + b.w, fs, filled)


def draw_picture(ctx, g, b, it, s, lw):
    """A picture box: one of Inkline's pictures as large as fits in the middle, or the teacher's image drawn whole in
    its style. An image whose data can't be read is a crossed box, so it can be seen and replaced."""
    if it["kind"] == "picture":
        from . import pictures
        side = min(b.w, b.h)
        pictures.draw(ctx, it.get("picture", PICTURE), b.x + (b.w - side) / 2, b.y + (b.h - side) / 2, side, lw)
        return
    from . import photo
    ph = image_photo(it.get("image", ""))
    if ph is None:
        ctx.line_width = max(1, lw * 0.5)
        ctx.stroke_rect(b.x, b.y, b.w, b.h)
        for x0, y0, x1, y1 in ((b.x, b.y, b.x + b.w, b.y + b.h), (b.x + b.w, b.y, b.x, b.y + b.h)):
            ctx.begin_path()
            ctx.move_to(x0, y0)
            ctx.line_to(x1, y1)
            ctx.stroke()
        return
    photo.convert(ctx, b, g.dpi, image_settings(s, it), ph)


def draw_layout(ctx, g, spec, s, lw):
    """Every item of a page laid out by hand, in order (later items over earlier ones). Returns {"panels": [...]}
    with what each design's generator reported."""
    from . import cbn
    from .page import draw_design, page_settings
    area = layout_area(g, spec)
    specs = {d.idx: d for d in design_specs(g, spec, s)}
    out = []
    for k, it in enumerate(spec.layout):
        b = item_rect(area, page_box(it["box"]))
        kind = it["kind"]
        ctx.save()
        ctx.stroke_style = ctx.fill_style = "#000"
        ctx.line_width = lw
        if kind == "design":
            d = specs[k]
            sd = page_settings(s, d)
            if s.frame:
                ctx.line_width = lw * 1.6
                ctx.stroke_rect(*b)
                ctx.line_width = lw
            b = d.panel_box
            if cbn.is_cbn_design(d.gen, sd):
                out.append(cbn.draw_design_page(ctx, g, b, d, sd, lw))
            else:
                out.append(draw_design(ctx, g, b, d.gen, d.seed, d.c, sd, lw, filled_name=spec.filled_name))
        elif kind == "text":
            draw_text(ctx, g, b, it)
        elif kind == "line":
            draw_line(ctx, b, lw)
        elif kind == "title":
            draw_title(ctx, b, spec.title)
        elif kind == "name" and spec.name:   # (Page text → Add a "Name ______" line turns it on and off)
            draw_name(ctx, g, b, spec.filled_name)
        elif kind in PICTURE_KINDS:
            draw_picture(ctx, g, b, it, s, lw)
        ctx.restore()
    return {"panels": out}


def draw_layout_answers(ctx, g, spec, s, lw):
    """The answer page of a page laid out by hand: each puzzle's answer in the box it has on the page, with the
    page's text and lines; "Answers" where the title goes (and in the top margin)."""
    from .i18n import tr
    from .page import draw_answer, page_settings
    page = spec.items[0]
    area = layout_area(g, page)
    solved = {d.idx: d for d in solved_items(g, page, s)}
    heading = tr("Answers") + (f" · {page.key_label or page.label}" if (page.key_label or page.label) else "")
    titled = any(it["kind"] == "title" for it in page.layout)
    ctx.save()
    ctx.set_font(g.dpi * 0.12, 600)
    ctx.fill_style, ctx.text_align, ctx.text_baseline = "#000", "right" if rtl() else "left", "alphabetic"
    if not titled:   # no title to say so: in the top margin
        ctx.fill_text(heading, g.box.x + g.box.w if rtl() else g.box.x, max(g.dpi * 0.14, g.box.y - g.dpi * 0.08),
                      g.box.w)
    ctx.restore()
    for k, it in enumerate(page.layout):
        b = item_rect(area, page_box(it["box"]))
        ctx.save()
        ctx.stroke_style = ctx.fill_style = "#000"
        ctx.line_width = lw
        if k in solved:
            d = solved[k]
            ctx.line_width = max(1, lw * 0.45)
            draw_answer(ctx, g, d.panel_box, d, page_settings(s, d), lw)
        elif it["kind"] == "text":
            draw_text(ctx, g, b, it)
        elif it["kind"] == "line":
            draw_line(ctx, b, lw)
        elif it["kind"] == "title":
            draw_title(ctx, b, heading)
        elif it["kind"] in PICTURE_KINDS:   # the page's pictures stay, as its text does
            draw_picture(ctx, g, b, it, s, lw)
        ctx.restore()
    return None
