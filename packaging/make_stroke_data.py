#!/usr/bin/env python3
"""Writes the stroke-order data the kanji and hanzi practice sheets draw from (inkengine/fonts/*.json.gz).

    python3 packaging/make_stroke_data.py kanjivg KANJIVG_DIR     kanji-strokes.json.gz from KanjiVG
    python3 packaging/make_stroke_data.py hanzi HANZI_WRITER_DIR  hanzi-strokes.json.gz from hanzi-writer-data

KANJIVG_DIR holds KanjiVG's kanji/*.svg (a KanjiVG release, or the kanjivg wheel on PyPI). Only the 240 kanji of
school years 1 and 2 are kept (trace.KANJI_GRADES): each stroke's centre line in order, and where KanjiVG puts its
number. KanjiVG is copyright Ulrich Apel, CC BY-SA 3.0 (inkengine/fonts/COPYING-KanjiVG.txt); the file written is
an adaptation of it under the same licence.

HANZI_WRITER_DIR holds hanzi-writer-data's <character>.json files (npm: hanzi-writer-data), which come from Make Me
a Hanzi, whose shapes were taken from Arphic's AR PL fonts: the Arphic Public License
(inkengine/fonts/COPYING-ArphicPL.txt). Only the hanzi of the Chinese handwriting sheets are kept (trace.HANZI):
each stroke's outline in order, and where it starts (its median's first point), turned the right way up.

Both are written with absolute commands only (M, L, Q, C, Z), coordinates rounded, as {"size": the box,
"strokes": {character: [[path, number x, number y], ...]}}; inkengine/strokes.py reads them.
"""

import gzip
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
FONTS = os.path.join(ROOT, "inkengine", "fonts")
NUM = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def _r(v, nd):
    v = round(v, nd)
    return str(int(v)) if v == int(v) else f"{v:.{nd}f}".rstrip("0")


def absolute(d, nd=1, flip=None):
    """An SVG path's d as absolute M/L/Q/C/Z only (relative, smooth, H and V commands worked out)."""
    toks = re.findall(r"[MmLlHhVvCcSsQqTtZz]|" + NUM.pattern, d)
    out, i, cmd = [], 0, None
    x = y = sx = sy = 0.0
    last_c = last_q = None
    fy = (lambda v: flip - v) if flip is not None else (lambda v: v)

    def take(n):
        nonlocal i
        vals = [float(t) for t in toks[i:i + n]]
        i += n
        return vals

    def put(c, *pts):
        out.append(c + " ".join(f"{_r(px, nd)} {_r(fy(py), nd)}" for px, py in pts))

    while i < len(toks):
        if re.match("[A-Za-z]", toks[i]):
            cmd = toks[i]
            i += 1
            if cmd in "Zz":
                out.append("Z")
                x, y = sx, sy
                last_c = last_q = None
                continue
        rel = cmd.islower()
        c = cmd.upper()
        ox, oy = (x, y) if rel else (0.0, 0.0)
        if c == "M":
            px, py = take(2)
            x, y = ox + px, oy + py
            sx, sy = x, y
            put("M", (x, y))
            cmd = "l" if rel else "L"   # further pairs are lines
            last_c = last_q = None
        elif c == "L":
            px, py = take(2)
            x, y = ox + px, oy + py
            put("L", (x, y))
            last_c = last_q = None
        elif c == "H":
            (px,) = take(1)
            x = ox + px
            put("L", (x, y))
            last_c = last_q = None
        elif c == "V":
            (py,) = take(1)
            y = oy + py
            put("L", (x, y))
            last_c = last_q = None
        elif c in "CS":
            if c == "C":
                a, b, c2x, c2y, ex, ey = take(6)
                c1 = (ox + a, oy + b)
            else:
                c2x, c2y, ex, ey = take(4)
                c1 = (2 * x - last_c[0], 2 * y - last_c[1]) if last_c else (x, y)
            c2, end = (ox + c2x, oy + c2y), (ox + ex, oy + ey)
            put("C", c1, c2, end)
            last_c, last_q = c2, None
            x, y = end
        elif c in "QT":
            if c == "Q":
                a, b, ex, ey = take(4)
                q = (ox + a, oy + b)
            else:
                ex, ey = take(2)
                q = (2 * x - last_q[0], 2 * y - last_q[1]) if last_q else (x, y)
            end = (ox + ex, oy + ey)
            put("Q", q, end)
            last_q, last_c = q, None
            x, y = end
        else:
            raise ValueError(f"unsupported path command {cmd!r}")
    return "".join(out)


def kanjivg(src):
    from inkengine.patterns import trace
    kanji_dir = next(os.path.join(b, "kanji") for b, dirs, _f in os.walk(src) if "kanji" in dirs)
    strokes = {}
    for ch in "".join(trace.KANJI_GRADES):
        with open(os.path.join(kanji_dir, f"{ord(ch):05x}.svg"), encoding="utf-8") as f:
            svg = f.read()
        paths = re.findall(r'<path id="kvg:[0-9a-f]+-s(\d+)"[^>]*\sd="([^"]+)"', svg)
        nums = re.findall(r'<text transform="matrix\(1 0 0 1 ([\d.]+) ([\d.]+)\)">(\d+)</text>', svg)
        assert [int(n) for n, _d in paths] == list(range(1, len(paths) + 1)), ch
        at = {int(n): (float(x), float(y)) for x, y, n in nums}
        strokes[ch] = [[absolute(d), at[k + 1][0], at[k + 1][1]] for k, (_n, d) in enumerate(paths)]
    return {"size": 109, "source": "KanjiVG (CC BY-SA 3.0, Ulrich Apel)", "kind": "line", "strokes": strokes}


def hanzi(src):
    from inkengine.patterns import trace
    strokes = {}
    for ch in dict.fromkeys(trace.HANZI):
        with open(os.path.join(src, f"{ch}.json"), encoding="utf-8") as f:
            data = json.load(f)
        # hanzi-writer's box is 1024 square with y up and the baseline 124 above its foot: y' = 900 - y
        strokes[ch] = [[absolute(d, 0, flip=900), m[0][0], 900 - m[0][1]]
                       for d, m in zip(data["strokes"], data["medians"])]
    return {"size": 1024, "source": "Make Me a Hanzi / hanzi-writer-data (Arphic Public License)", "kind": "fill",
            "strokes": strokes}


def write(data, name):
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")
    path = os.path.join(FONTS, name)
    with open(path, "wb") as f:
        f.write(gzip.compress(raw, 9, mtime=0))
    print(f"{name}: {len(data['strokes'])} characters, {len(raw) / 1e3:.0f} KB, {os.path.getsize(path) / 1e3:.0f} KB gzipped")


def main(argv):
    if len(argv) != 2 or argv[0] not in ("kanjivg", "hanzi"):
        raise SystemExit(__doc__)
    if argv[0] == "kanjivg":
        write(kanjivg(argv[1]), "kanji-strokes.json.gz")
    else:
        write(hanzi(argv[1]), "hanzi-strokes.json.gz")


if __name__ == "__main__":
    main(sys.argv[1:])
