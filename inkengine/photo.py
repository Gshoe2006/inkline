"""Photos to black & white, ported from index.html (conversionInput, processPixels, convert and the
drawing for each style).

A photo is cropped (rotated in 90 degree steps, zoomed, panned, fitted inside or filling the box)
into a small work image, one pixel per dot, then turned into tones and drawn in one of these styles:

  fs         smooth dither (Floyd-Steinberg)        halftone   dots that grow with the darkness
  atkinson   crisp dither (Atkinson)                engrave    wavy lines that swell where it's dark
  bayer      pattern dither (ordered)               stipple    same-size dots, packed closer where dark
  threshold  solid black & white                    nono       a nonogram puzzle that reveals the photo
  line       line drawing (difference of Gaussians, for colouring)
  cbn        colour by number, with a crayon key (cbn.py)
  dots       a dot-to-dot of the photo's main outline (photodots.py)

From the work image on, this matches index.html exactly: tones are kept in 32-bit floats where the
JavaScript keeps them in Float32Arrays (numpy float32 and array('f') round the same way), and the
error-diffusion dithers visit pixels in the same serpentine order. tests/test_photo.py feeds the
JavaScript's own work images through and compares. The cropping itself is done by Qt's scaler, which
resamples a little differently from Chromium's, so a whole photo can differ from 2.x by the odd dot.

Dithers spread each pixel's error to the next, so they run pixel by pixel in plain Python: about
1.6 s for a Letter page at 300 dpi and the default dot size. Previews draw at screen resolution.
When the optional Rust module inkline_fast is installed (rust/inkline_fast; most packages ship it), it
runs the slow loops instead (the dithers, stipple's dot placement, engraving's lines, the blur and
despeckle of line drawings), with exactly the same result. tests/test_inkline_fast.py compares them.
"""

import itertools
import math
import threading
from array import array
from dataclasses import dataclass, field

import numpy as np
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QImage, QPainter

from .box import Box
from .patterns import nonogram
from .qt import ensure_app
from .i18n import tr

# optional: the slow loops in Rust (rust/inkline_fast); the Python below gives the same results (None without it; fast.py)
from .fast import inkline_fast

STYLES = ["fs", "atkinson", "bayer", "halftone", "engrave", "stipple", "cbn", "nono", "threshold", "line", "dots"]
# the Style list's entries; colour by number's and dot-to-dot's longer wording is their tooltip there, as it's longer
# than the list (inkapp.widgets.OPTION_TIPS)
STYLE_NAMES = {"fs": "Dither: smooth (Floyd–Steinberg)", "atkinson": "Dither: crisp (Atkinson)",
               "bayer": "Dither: pattern (ordered)", "halftone": "Halftone dots", "engrave": "Engraving lines",
               "stipple": "Stippling dots", "cbn": "Colour by number",
               "nono": "Nonogram puzzle (picture logic)", "threshold": "Solid black & white",
               "line": "Line drawing (colouring page)", "dots": "Dot-to-dot"}
VECTOR_STYLES = {"engrave", "stipple", "nono", "cbn", "dots"}   # drawn as shapes, so they save as real vector SVG


def _js_round(x):
    return int(math.floor(x + 0.5))


def _f32(x):
    return float(np.float32(x))


# --- tables -------------------------------------------------------------------------------------------

def _bayer():
    m = [[0, 2], [3, 1]]
    b, n = m, 2
    while n < 8:
        b = [[4 * b[y % n][x % n] + m[y // n][x // n] for x in range(n * 2)] for y in range(n * 2)]
        n *= 2
    return b


BAYER = _bayer()


def _halftone_r():
    """Dot radius (in cell widths) whose inked area matches each grey level. A dot covers pi r^2 of its
    cell until it touches the edges (r = 0.5); after that the parts beyond the cell are cut off (and made
    up by the neighbours' overhang), until r = 0.707 covers the cell fully."""
    def cover(r):
        if r <= 0.5:
            return math.pi * r * r
        return math.pi * r * r - 4 * (r * r * math.acos(0.5 / r) - 0.5 * math.sqrt(r * r - 0.25))
    t = []
    for i in range(256):
        lo, hi = 0.0, math.sqrt(0.5)
        for _ in range(40):
            m = (lo + hi) / 2
            if cover(m) < i / 255:
                lo = m
            else:
                hi = m
        t.append(_f32(hi))
    return t


HALFTONE_R = _halftone_r()

ENGRAVE_PITCH, ENGRAVE_STEP = 4, 2
ENGRAVE_PIECE = 32   # points in each piece of an engraving's line drawn into pixels (_draw_engraving)
STIPPLE_R, STIPPLE_JITTER, STIPPLE_WOBBLE = 0.75, 0.3, 0.15
# Ink coverage measured by simulation at 0/32 .. 32/32 of sites dotted (dots overlap where it's dark).
STIPPLE_COVER = [0, .055, .11, .165, .22, .275, .329, .381, .431, .476, .517, .559, .598, .634, .672, .713, .756,
                 .767, .787, .809, .829, .848, .867, .883, .897, .91, .924, .935, .946, .958, .97, .981, .991]


def _stipple_f():
    """Darkness 0..255 -> share of sites to dot (the curve made never-falling so it inverts)."""
    c = list(itertools.accumulate(STIPPLE_COVER, max))
    n, t = len(c) - 1, []
    for i in range(256):
        d = min(i / 255, c[n])
        k = 1
        while k < n and c[k] < d:
            k += 1
        t.append(_f32((k - 1 + ((d - c[k - 1]) / (c[k] - c[k - 1]) if c[k] > c[k - 1] else 1)) / n))
    t[255] = 1.0
    return t


STIPPLE_F = _stipple_f()
_STIPPLE_F32 = np.array(STIPPLE_F, np.float32)   # for inkline_fast.stipple_sites


def _imul(a, b):
    return (a * b) & 0xFFFFFFFF


def stipple_nudge(i, k):
    """A fixed pseudo-random number in [-1, 1) for site i, as index.html's stippleNudge."""
    h = _imul(i, 374761393) ^ _imul(k, 668265263)
    h = _imul(h ^ (h >> 13), 1274126177)
    h ^= h >> 16
    return h / 2147483648 - 1


def _stipple_nudges(idx, k):
    """stipple_nudge for a whole array of sites at once (the same 32-bit arithmetic, so the same numbers)."""
    m = np.uint64(0xFFFFFFFF)
    i = np.asarray(idx, np.uint64)
    h = ((i * np.uint64(374761393)) & m) ^ np.uint64(_imul(k, 668265263))
    h = ((h ^ (h >> np.uint64(13))) * np.uint64(1274126177)) & m
    h ^= h >> np.uint64(16)
    return h.astype(np.float64) / 2147483648 - 1


# --- photos and cropping ------------------------------------------------------------------------------

_ids = itertools.count(1)


@dataclass
class Photo:
    """A picture and its crop. rot is 0/90/180/270; zoom 100..400 (%); panx, pany -100..100 (%) of the
    overhang. neutral pictures (the test page's grey ramps) stretch to fill and ignore tone controls."""
    image: QImage
    rot: int = 0
    zoom: float = 100
    panx: float = 0
    pany: float = 0
    neutral: bool = False
    name: str = ""
    id: int = field(default_factory=lambda: next(_ids))


def load_photo(path):
    ensure_app()
    img = QImage(str(path))
    if img.isNull():
        raise OSError(f"couldn't read {path} as a picture")
    return Photo(img.convertToFormat(QImage.Format.Format_ARGB32), name=str(path))


def grey_ramp():
    """White on the left to black on the right, as a neutral photo for the test page."""
    ensure_app()
    img = QImage(1024, 8, QImage.Format.Format_ARGB32)
    for x in range(1024):
        v = _js_round(255 * (1 - x / 1023))
        for y in range(8):
            img.setPixel(x, y, 0xFF000000 | (v << 16) | (v << 8) | v)
    return Photo(img, neutral=True, name="ramp")


def conversion_input(box, cell, style, photo, s):
    """The cropped photo drawn into a work image of (box size / cell) pixels: (ww, wh, RGBA bytes, params)."""
    ensure_app()
    ww, wh = max(1, _js_round(box.w / cell)), max(1, _js_round(box.h / cell))
    work = QImage(ww, wh, QImage.Format.Format_RGBA8888_Premultiplied)
    work.fill(Qt.GlobalColor.transparent)
    p = QPainter(work)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    img = photo.image
    iw, ih, rot = img.width(), img.height(), photo.rot % 360
    rw, rh = (ih, iw) if rot % 180 else (iw, ih)
    cover = s.fit == "cover"
    sc = (max(ww / rw, wh / rh) if cover else min(ww / rw, wh / rh)) * photo.zoom / 100
    ex, ey = max(0, rw * sc - ww) / 2, max(0, rh * sc - wh) / 2   # overhang on each side
    if photo.neutral:
        p.drawImage(QRectF(0, 0, ww, wh), img)
    else:
        p.translate(ww / 2 + photo.panx / 100 * ex, wh / 2 + photo.pany / 100 * ey)
        p.rotate(rot)
        p.drawImage(QRectF(-iw * sc / 2, -ih * sc / 2, iw * sc, ih * sc), img)
    p.end()
    work = work.convertToFormat(QImage.Format.Format_RGBA8888)
    data = np.frombuffer(work.constBits(), np.uint8, work.sizeInBytes()).reshape(wh, work.bytesPerLine())[:, :ww * 4]
    neutral = photo.neutral
    params = {"style": style, "br": 0 if neutral else s.brightness * 1.28, "ct": 1 if neutral else s.contrast / 100,
              "t": 128 if neutral else s.threshold, "inv": (not neutral) and s.invert, "k": s.pcbn_colours,
              "n": s.pnono_size}
    # copy: without padding at the row ends the slice is a view of the QImage, which Qt frees on return
    return ww, wh, data.copy().reshape(-1), params, (ex * cell, ey * cell)


# --- the pixel work -----------------------------------------------------------------------------------

def gauss_blur(src, w, h, sigma):
    """Separable Gaussian blur with clamped edges, summing in index.html's order (float32 results)."""
    r = math.ceil(sigma * 3)
    ex = [math.exp(-(i * i) / (2 * sigma * sigma)) for i in range(-r, r + 1)]
    total = 0.0
    for e in ex:
        total += e
    k = (np.array(ex, np.float32).astype(np.float64) / total).astype(np.float32).astype(np.float64)
    if inkline_fast is not None and src.dtype == np.float32 and w > 0 and h > 0:
        return inkline_fast.gauss_blur(np.ascontiguousarray(src).reshape(-1), w, h, k)
    img = np.pad(src.reshape(h, w).astype(np.float64), ((0, 0), (r, r)), mode="edge")   # clamped edges
    a = np.zeros((h, w))
    for n in range(2 * r + 1):                       # tap by tap, left to right, as the JavaScript summed
        a += img[:, n:n + w] * k[n]
    tmp = np.pad(a.astype(np.float32).astype(np.float64), ((r, r), (0, 0)), mode="edge")
    a = np.zeros((h, w))
    for n in range(2 * r + 1):
        a += tmp[n:n + h, :] * k[n]
    return a.astype(np.float32).reshape(-1)


def despeckle(img, w, h, min_size):
    """Turn black blobs smaller than min_size pixels (8-connected) white, in place (img: bytearray)."""
    if inkline_fast is not None:
        img[:] = inkline_fast.despeckle(bytes(img), w, h, min_size)
        return
    seen = bytearray(w * h)
    for i in range(w * h):
        if img[i] != 0 or seen[i]:
            continue
        stack, blob = [i], []
        seen[i] = 1
        while stack:
            q = stack.pop()
            blob.append(q)
            x, y = q % w, q // w
            for dy in (-1, 0, 1):
                Y = y + dy
                if Y < 0 or Y >= h:
                    continue
                for dx in (-1, 0, 1):
                    X = x + dx
                    if X < 0 or X >= w:
                        continue
                    j = Y * w + X
                    if img[j] == 0 and not seen[j]:
                        seen[j] = 1
                        stack.append(j)
        if len(blob) < min_size:
            for j in blob:
                img[j] = 255


def _error_diffusion(lum, mask, ww, wh, t, atkinson):
    if inkline_fast is not None:
        return bytearray(inkline_fast.error_diffusion(np.ascontiguousarray(lum, np.float32).ravel(),
                                                      np.ascontiguousarray(mask, np.uint8).ravel(),
                                                      ww, wh, float(t), bool(atkinson)))
    L = array("f", lum.tobytes())   # 32-bit floats, rounding on every update as a Float32Array does
    out = bytearray(b"\xff") * (ww * wh)
    for y in range(wh):
        s = -1 if y & 1 else 1      # serpentine scan avoids directional streaks
        row = y * ww
        for k in range(ww):
            x = k if s > 0 else ww - 1 - k
            i = row + x
            if not mask[i]:         # empty space round the photo takes no part in diffusion
                continue
            v = L[i]
            o = 0 if v < t else 255
            e = v - o
            out[i] = o
            if atkinson:
                w8 = e * 0.125
                for dx, dy in ((1, 0), (2, 0), (-1, 1), (0, 1), (1, 1), (0, 2)):
                    X, Y = x + dx * s, y + dy
                    if 0 <= X < ww and Y < wh:
                        j = Y * ww + X
                        if mask[j]:
                            L[j] += w8
            else:
                for dx, dy, wt in ((1, 0, 7 / 16), (-1, 1, 3 / 16), (0, 1, 5 / 16), (1, 1, 1 / 16)):
                    X, Y = x + dx * s, y + dy
                    if 0 <= X < ww and Y < wh:
                        j = Y * ww + X
                        if mask[j]:
                            L[j] += e * wt
    return out


def process_pixels(D, ww, wh, p):
    """Tones, mask and the black & white result for one work image (D: RGBA bytes). Returns a dict with
    lum (float32), mask (uint8), grey (the 1-bit image as 0/255 bytes, for the dither styles) and nono."""
    N = ww * wh
    D_bytes = D
    D = np.asarray(D, np.uint8).reshape(N, 4).astype(np.float64)
    a = D[:, 3] / 255
    mask = (a > 0.02).astype(np.uint8)
    y = (0.2126 * D[:, 0] + 0.7152 * D[:, 1] + 0.0722 * D[:, 2]) * a + 255 * (1 - a)
    # clamp to what paper can show: contrast can push white past 255, and error diffusion would carry it on
    lum = np.minimum(255, np.maximum(0, (y - 128) * p["ct"] + 128 + p["br"])).astype(np.float32)
    style, t, inv = p["style"], p["t"], p["inv"]
    out, nono = None, None
    if style == "threshold":
        out = bytearray(np.where(lum.astype(np.float64) < t, 0, 255).astype(np.uint8).tobytes())
    elif style == "bayer":
        b = np.array(BAYER, np.float64)
        ys, xs = np.divmod(np.arange(N), ww)
        limit = (b[ys & 7, xs & 7] + 0.5) * 4 + (t - 128)
        out = bytearray(np.where(lum.astype(np.float64) < limit, 0, 255).astype(np.uint8).tobytes())
    elif style in ("fs", "atkinson"):
        out = _error_diffusion(lum, mask, ww, wh, t, style == "atkinson")
    elif style == "line":
        # Difference of Gaussians: ink where a lightly blurred copy is darker than a heavily blurred one.
        # That traces the dark side of each edge as a stroke, while grain (gone in both blurs) stays white.
        sigma = max(0.8, min(ww, wh) / 700)
        g1, g2 = gauss_blur(lum, ww, wh, sigma), gauss_blur(lum, ww, wh, sigma * 1.6)
        thr = (260 - t) / 60
        ink = (mask == 1) & (g1.astype(np.float64) - g2.astype(np.float64) < -thr)
        out = bytearray(np.where(ink, 0, 255).astype(np.uint8).tobytes())
        despeckle(out, ww, wh, max(12, _js_round(N / 40000)))
    elif style == "nono":
        nono = _nono_picture(lum, mask, ww, wh, p)
    label = cbn_result = None
    if style == "cbn":
        from .cbn import process_photo
        label, cbn_result = process_photo(D_bytes, mask, ww, wh, p)
    grey = None
    if out is not None:
        o = np.frombuffer(bytes(out), np.uint8).copy()
        o[mask == 0] = 255
        if inv:
            o[mask == 1] = 255 - o[mask == 1]
        grey = o
    return {"lum": lum, "mask": mask, "grey": grey, "nono": nono, "label": label, "cbn": cbn_result}


def _nono_picture(lum, mask, ww, wh, p):
    """The picture's extent split into exactly n squares across, each the average tone under it, shaded
    if darker than Threshold, then made solvable by from_picture()."""
    n, t, inv = p["n"], p["t"], p["inv"]
    ys, xs = np.nonzero(mask.reshape(wh, ww))
    if not len(xs):
        return None
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
    bw = (x1 - x0 + 1) / n
    gw, gh = n, max(1, min(45, _js_round((y1 - y0 + 1) / bw)))
    bh = (y1 - y0 + 1) / gh
    L = lum.astype(np.float64)
    tone, pic = [0.0] * (gw * gh), [0] * (gw * gh)
    for gy in range(gh):
        for gx in range(gw):
            total, cnt = 0.0, 0
            for yy in range(math.floor(y0 + gy * bh), math.floor(y0 + (gy + 1) * bh)):
                for xx in range(math.floor(x0 + gx * bw), math.floor(x0 + (gx + 1) * bw)):
                    i = yy * ww + xx
                    if mask[i]:
                        total += 255 - L[i] if inv else L[i]
                        cnt += 1
            j = gy * gw + gx
            tone[j] = _f32(total / cnt) if cnt else 255.0
            pic[j] = 1 if tone[j] < t else 0
    return from_picture(pic, tone, gw, gh, t)


def from_picture(pic0, lum, w, h, t):
    """A black & white grid as a fair nonogram. While logic alone can't finish it, flip the undecided
    square whose tone is nearest the threshold (the least visible change), each square at most once; if
    that isn't enough, print some undecided shaded squares already filled in to start from."""
    pic, flipped = list(pic0), set()
    while True:
        rows, cols = nonogram.clues(pic, w, h)
        sol = nonogram.solve(rows, cols)
        open_ = [i for i, x in enumerate(sol) if x < 0 and i not in flipped]
        if all(x >= 0 for x in sol):
            return {"w": w, "h": h, "pic": pic, "rows": rows, "cols": cols, "givens": None, "flips": len(flipped)}
        if not open_ or len(flipped) >= 3 * max(w, h):
            start, givens = [-1] * (w * h), [0] * (w * h)
            while True:
                s2 = nonogram.solve(rows, cols, start)
                left = [i for i, x in enumerate(s2) if x < 0]
                if not left:
                    return {"w": w, "h": h, "pic": pic, "rows": rows, "cols": cols, "givens": givens, "flips": len(flipped)}
                i = next((j for j in left if pic[j]), left[0])   # an ambiguity always involves shaded squares
                start[i] = pic[i]
                if pic[i]:
                    givens[i] = 1
        best = open_[0]
        for i in open_:
            if abs(lum[i] - t) < abs(lum[best] - t):
                best = i
        pic[best] ^= 1
        flipped.add(best)


# --- a converted image, cached ------------------------------------------------------------------------

@dataclass
class Conversion:
    ww: int
    wh: int
    lum: np.ndarray
    mask: np.ndarray
    grey: object = None          # 0/255 bytes for the dither styles
    nono: dict = None
    cbn: dict = None             # colour by number: crayons, region colours, number spots, border lines
    overhang: tuple = (0, 0)     # page pixels the crop overhangs on each side (for drag-to-pan)
    stipple: dict = field(default_factory=dict)
    outlines: dict = field(default_factory=dict)   # dot-to-dot: the outline's dots, for each number of dots
    _image: QImage = None

    def image(self):
        """The 1-bit result as a QImage (dither styles)."""
        if self._image is None and self.grey is not None:
            buf = np.ascontiguousarray(self.grey, np.uint8).tobytes()
            self._image = QImage(buf, self.ww, self.wh, self.ww, QImage.Format.Format_Grayscale8).copy()
        return self._image


CACHE_PIXELS = 40_000_000
_cache = {}
_hooks = threading.local()


def set_on_convert(fn):
    """Call fn whenever a conversion on this thread isn't cached and has to be worked out (the window
    shows "converting photo…"). Per thread, so a save and the preview don't trip each other's."""
    _hooks.on_convert = fn


def _cache_get(key):
    e = _cache.pop(key, None)
    if e is not None:
        _cache[key] = e          # most recently used goes last
    return e


def _cache_put(key, e):
    _cache[key] = e
    total = sum(x.ww * x.wh for x in _cache.values())
    for k in list(_cache):
        if total <= CACHE_PIXELS or len(_cache) <= 1:
            break
        total -= _cache[k].ww * _cache[k].wh
        del _cache[k]
    return e


def clear_cache():
    _cache.clear()


def conversion(box, cell, style, photo, s):
    key = (photo.id, box.w, box.h, cell, style, s.brightness, s.contrast, s.threshold, s.fit, s.invert,
           s.pcbn_colours if style == "cbn" else s.pnono_size if style == "nono" else "", photo.rot, photo.zoom, photo.panx, photo.pany)
    e = _cache_get(key)
    if e is None:
        hook = getattr(_hooks, "on_convert", None)
        if hook:
            hook()
        ww, wh, data, params, overhang = conversion_input(box, cell, style, photo, s)
        r = process_pixels(data, ww, wh, params)
        e = _cache_put(key, Conversion(ww, wh, r["lum"], r["mask"], r["grey"], r["nono"], r["cbn"], overhang))
    return e


# --- drawing ------------------------------------------------------------------------------------------

def cell_size(style, dot, box, s, dpi):
    if style == "halftone":
        c = dot * 5
    elif style == "stipple":
        c = dot * 2
    elif style == "nono":
        c = box.w / (s.pnono_size * 8)
    elif style == "cbn":
        from .cbn import CBN_DPI
        c = dpi / CBN_DPI
    elif style == "dots":
        from .photodots import work_cell
        c = work_cell(box)
    else:
        c = dot
    return max(1, c)


def convert(ctx, box, dpi, s, photo, style=None, dot=None, view=None):
    """Draw the converted photo into box. style and dot override the settings (the test page shows them
    all); view (a poster sheet's area) lets the dot and line styles skip what's off that sheet."""
    if photo is None:
        ctx.fill_style, ctx.text_align = "#888", "center"
        ctx.set_font(box.w / 28, 400)
        ctx.fill_text(tr("Open or drop an image to convert it"), box.x + box.w / 2, box.y + box.h / 2)
        return None
    style = style or s.style
    dot = (s.dot if dot is None else dot) * (dpi / s.dpi)   # dot size stays physical at preview resolution
    key_box = None
    if style == "cbn":   # the crayon key takes a band under the picture
        from .cbn import key_height
        kh = key_height(box, dpi, s.pcbn_colours)
        key_box = Box(box.x, box.y + box.h - kh, box.w, kh)
        box = Box(box.x, box.y, box.w, box.h - kh - dpi * 0.12)
    e = conversion(box, cell_size(style, dot, box, s, dpi), style, photo, s)
    inv = (not photo.neutral) and s.invert
    if style == "engrave":
        _draw_engraving(ctx, box, e, inv, view)
    elif style == "stipple":
        _draw_stipple(ctx, box, e, inv, view)
    elif style == "halftone":
        _draw_halftone(ctx, box, e, inv, view)
    elif style == "cbn":
        from .cbn import draw_photo
        draw_photo(ctx, box, key_box, dpi, e)
    elif style == "nono":
        if e.nono:
            nonogram.draw_nonogram(ctx, box, dpi, s.weight * dpi / 150, e.nono, s.pnono_answer)
    elif style == "dots":
        from . import photodots
        photodots.draw(ctx, box, dpi, s, e, inv)
    else:
        ctx.draw_image(e.image(), box.x, box.y, box.w, box.h)
    return e


def _darkness(lum_value, inv):
    d = 1 - min(255.0, max(0.0, lum_value)) / 255
    return 1 - d if inv else d


def _draw_halftone(ctx, box, e, inv, view):
    ww, wh, lum, mask = e.ww, e.wh, e.lum.astype(np.float64), e.mask
    sx, sy = box.w / ww, box.h / wh
    side = math.sqrt(sx * sy)
    x0, x1, y0, y1 = 0, ww, 0, wh
    if view:
        x0 = max(0, math.floor((view.x - box.x) / sx) - 1)
        x1 = min(ww, math.ceil((view.x + view.w - box.x) / sx) + 1)
        y0 = max(0, math.floor((view.y - box.y) / sy) - 1)
        y1 = min(wh, math.ceil((view.y + view.h - box.y) / sy) + 1)
    ctx.save()
    ctx.begin_path()
    ctx.rect(box.x, box.y, box.w, box.h)
    ctx.clip()
    ctx.fill_style = "#000"
    for y in range(y0, y1):
        for x in range(x0, x1):
            i = y * ww + x
            if not mask[i]:
                continue
            dark = _darkness(lum[i], inv)
            if dark < 0.03:
                continue
            ctx.begin_path()
            ctx.arc(box.x + (x + 0.5) * sx, box.y + (y + 0.5) * sy, side * HALFTONE_R[_js_round(dark * 255)], 0, math.pi * 2)
            ctx.fill()
    ctx.restore()


def _draw_engraving(ctx, box, e, inv, view):
    """Parallel wavy lines, ENGRAVE_PITCH work pixels apart, that swell where the photo is dark; each
    line's half-width is darkness x pitch / 2, so the ink covers exactly that share of its band."""
    ww, wh = e.ww, e.wh
    sx, sy, P = box.w / ww, box.h / wh, ENGRAVE_PITCH
    if inkline_fast is not None:
        lum, mask = np.ascontiguousarray(e.lum, np.float32), np.ascontiguousarray(e.mask, np.uint8)
    else:
        lum, mask = e.lum.astype(np.float64), e.mask
    ctx.save()
    ctx.begin_path()
    ctx.rect(box.x, box.y, box.w, box.h)
    ctx.clip()
    ctx.fill_style = "#000"
    band = 0
    while band * P < wh:
        y0, y1 = band * P, min(wh, band * P + P)
        if view and (box.y + y1 * sy < view.y or box.y + y0 * sy > view.y + view.h):   # poster sheets skip lines off the sheet
            band += 1
            continue
        if inkline_fast is not None:
            pts, lens = inkline_fast.engrave_band(lum, mask, ww, wh, bool(inv), band, P, ENGRAVE_STEP)
            segs = np.split(pts, np.cumsum(lens)[:-1]) if len(lens) else []
        else:
            segs = [np.array(s, np.float64) for s in _engrave_band(lum, mask, ww, wh, inv, band)]
        for seg in segs:   # one stretch of line: along its top edge, back along its bottom edge
            xs = (box.x + seg[:, 0] * sx).tolist()
            top = (box.y + (seg[:, 1] - seg[:, 2]) * sy).tolist()
            bottom = (box.y + (seg[:, 1] + seg[:, 2]) * sy).tolist()
            for xs_, top_, bottom_ in _engrave_pieces(ctx, xs, top, bottom):
                ctx.begin_path()
                ctx.move_to(xs_[0], top_[0])
                ctx.lines_to(xs_, top_)
                ctx.lines_to(xs_[::-1], bottom_[::-1])
                ctx.close_path()
                ctx.fill()
        band += 1
    ctx.restore()


def _engrave_pieces(ctx, xs, top, bottom):
    """One stretch of an engraving's line as the shapes to fill: lists of x, top y and bottom y. Into pixels, pieces of
    about ENGRAVE_PIECE points: Qt fills a long thin shape of 800 points about 7x slower than the same in pieces. Each
    piece ends, and the next starts, on a point added on the line's own edges at a boundary between device pixels
    (ctx.pixel_edge), so no pixel is shared and they cover exactly the pixels the whole shape would (a join inside a
    pixel leaves a thin grey line across the black). A PDF, an SVG or a rotated page gets the one shape."""
    n = len(xs)
    if n <= ENGRAVE_PIECE + 1 or ctx.pixel_edge(xs[0]) is None:
        return [(xs, top, bottom)]
    pieces, i, cur = [], 0, ([xs[0]], [top[0]], [bottom[0]])
    for k in range(1, n):
        cut = None
        if k - i >= ENGRAVE_PIECE and k < n - 1:
            edge = ctx.pixel_edge(xs[k - 1])
            if xs[k - 1] < edge < xs[k] or edge == xs[k - 1]:
                cut = edge
        if cut is not None and cut != xs[k - 1]:
            t = (cut - xs[k - 1]) / (xs[k] - xs[k - 1])   # on the edges between the two points: the same shape
            yt, yb = top[k - 1] + t * (top[k] - top[k - 1]), bottom[k - 1] + t * (bottom[k] - bottom[k - 1])
            cur[0].append(cut), cur[1].append(yt), cur[2].append(yb)
            pieces.append(cur)
            cur, i = ([cut], [yt], [yb]), k
        elif cut is not None:   # the point is on a boundary already
            pieces.append(cur)
            cur, i = ([xs[k - 1]], [top[k - 1]], [bottom[k - 1]]), k
        cur[0].append(xs[k]), cur[1].append(top[k]), cur[2].append(bottom[k])
    pieces.append(cur)
    return pieces


def _engrave_band(lum, mask, ww, wh, inv, band):
    """The stretches of one engraving line that have two points or more: lists of (x, centre y, half-width) in
    work pixels. lum is float64. inkline_fast.engrave_band does the same in Rust."""
    P = ENGRAVE_PITCH
    y0, y1 = band * P, min(wh, band * P + P)
    mid = (y0 + y1) / 2
    segs, seg = [], []
    for x in range(0, ww + 1, ENGRAVE_STEP):
        xi = min(ww - 1, x)
        dark, n = 0.0, 0
        for yy in range(y0, y1):
            i = yy * ww + xi
            if mask[i]:
                dark += _darkness(lum[i], inv)
            n += 1
        hw = (dark / n) * (y1 - y0) / 2
        cy = mid + math.sin(x * 0.11 + band * 0.04) * P * 0.22   # the same phase on neighbouring lines
        if hw > 0.04:
            seg.append((x, cy, hw))
        else:
            if len(seg) >= 2:
                segs.append(seg)
            seg = []
    if len(seg) >= 2:
        segs.append(seg)
    return segs


def stipple_sites(e, inv):
    """The dotted sites (sorted work-pixel indexes), worked out once per conversion: error diffusion
    picks them, with a small wobble in its threshold to break up worms and streaks."""
    if inv in e.stipple:
        return e.stipple[inv]
    ww, wh, mask = e.ww, e.wh, e.mask
    if inkline_fast is not None:
        sites = inkline_fast.stipple_sites(np.ascontiguousarray(e.lum, np.float32).ravel(),
                                           np.ascontiguousarray(mask, np.uint8).ravel(), ww, wh, bool(inv),
                                           _STIPPLE_F32).tolist()
        e.stipple[inv] = sites
        return sites
    lum = e.lum.astype(np.float64)
    L = array("f", bytes(4 * ww * wh))
    for i in np.nonzero(mask)[0].tolist():
        L[i] = STIPPLE_F[_js_round(_darkness(lum[i], inv) * 255)]
    sites = []
    for y in range(wh):
        s = -1 if y & 1 else 1
        for k in range(ww):
            x = k if s > 0 else ww - 1 - k
            i = y * ww + x
            if not mask[i]:
                continue
            o = 1 if L[i] >= 0.5 + STIPPLE_WOBBLE * stipple_nudge(i, 3) else 0
            err = L[i] - o
            if o:
                sites.append(i)
            for dx, dy, wt in ((1, 0, 7 / 16), (-1, 1, 3 / 16), (0, 1, 5 / 16), (1, 1, 1 / 16)):
                X2, Y2 = x + dx * s, y + dy
                if 0 <= X2 < ww and Y2 < wh and mask[Y2 * ww + X2]:
                    L[Y2 * ww + X2] += err * wt
    sites.sort()
    e.stipple[inv] = sites
    return sites


def _draw_stipple(ctx, box, e, inv, view):
    ww, sites = e.ww, stipple_sites(e, inv)
    sx, sy = box.w / ww, box.h / e.wh
    r, J = STIPPLE_R * math.sqrt(sx * sy), STIPPLE_JITTER
    ctx.save()
    ctx.begin_path()
    ctx.rect(box.x, box.y, box.w, box.h)
    ctx.clip()
    ctx.fill_style = "#000"
    idx = np.asarray(sites, np.int64)
    ys, xs = np.divmod(idx, ww)
    # the dots' centres, worked out for all of them at once in the same order of operations as one by one
    cxs = (box.x + ((xs + 0.5) + _stipple_nudges(idx, 1) * J) * sx).tolist()
    cys = (box.y + ((ys + 0.5) + _stipple_nudges(idx, 2) * J) * sy).tolist()
    move_to, arc, tau = ctx.move_to, ctx.arc, math.pi * 2
    row = -1
    for y, cx, cy in zip(ys.tolist(), cxs, cys):   # one filled shape per row of dots keeps the SVG small
        if y != row:
            if row >= 0:
                ctx.fill()
            ctx.begin_path()
            row = y
        if view and (cx + r < view.x or cx - r > view.x + view.w or cy + r < view.y or cy - r > view.y + view.h):
            continue
        move_to(cx + r, cy)
        arc(cx, cy, r, 0, tau)
    if row >= 0:
        ctx.fill()
    ctx.restore()
