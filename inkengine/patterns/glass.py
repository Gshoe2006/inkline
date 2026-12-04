"""Stained glass: a window of irregular pieces of glass held in thick lead lines, to colour. It can be colour by number
(cbn.CBN_GENS): every piece is a closed space.

Window (glass_shape) chooses the outline: an arched window, a round (rose) window or the whole page. Complexity
sets how many pieces: about 10 at 1, up to about 150 at 10.

Each piece is the part of the window nearer one seed point than any other (a Voronoi cell), cut from the window's
outline one neighbour at a time, so every piece is an exact polygon (sharp in a PDF or SVG). An arched window and
the whole page scatter their seed points evenly with a little wobble; a round window sets them in rings with the same
wobble in every slice, so it comes out with the symmetry of a rose window.
"""

import math

from ..rng import pick

SHAPES = {"arch": "Arched window", "round": "Round window", "page": "Whole page"}
PIECES = (10, 16, 24, 34, 46, 60, 76, 95, 120, 150)   # about how many pieces at complexity 1..10


def shape_of(settings):
    s = getattr(settings, "glass_shape", "arch")
    return s if s in SHAPES else "arch"


def outline(box, shape):
    """The window's outline in box, a convex polygon [(x, y), ...] going round clockwise (y down)."""
    if shape == "round":
        r = min(box.w, box.h) / 2 * 0.97
        cx, cy = box.x + box.w / 2, box.y + box.h / 2
        return [(cx + r * math.cos(2 * math.pi * i / 120), cy + r * math.sin(2 * math.pi * i / 120)) for i in range(120)]
    if shape == "page":
        return [(box.x, box.y), (box.x + box.w, box.y), (box.x + box.w, box.y + box.h), (box.x, box.y + box.h)]
    w = min(box.w, box.h * 0.66)   # an arch: a tall rectangle with a half circle on top
    r = w / 2
    x0, x1 = box.x + (box.w - w) / 2, box.x + (box.w + w) / 2
    top, bottom = box.y + r, box.y + box.h
    pts = [(x0 + r - r * math.cos(math.pi * i / 60), top - r * math.sin(math.pi * i / 60)) for i in range(61)]
    return pts + [(x1, bottom), (x0, bottom)]


def _inside(poly, p):
    """Whether p is inside the convex polygon poly (clockwise, y down)."""
    n = len(poly)
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        if (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax) < 0:
            return False
    return True


def sites(box, shape, n, rnd):
    """The seed points: about n of them inside the window."""
    poly = outline(box, shape)
    if shape == "round":
        cx, cy = box.x + box.w / 2, box.y + box.h / 2
        r = min(box.w, box.h) / 2 * 0.97
        slices = (6, 8)[pick(rnd, 2)]
        # ring k has slices * k points: as many rings as come nearest n pieces (the middle one counted)
        rings = min(range(1, 12), key=lambda r: abs(1 + slices * r * (r + 1) // 2 - n))
        out = [(cx, cy)]
        for k in range(1, rings + 1):
            per = slices * k
            wob = [(rnd() - 0.5) * 0.5 for _ in range(k)]   # the same wobble in every slice: symmetry
            rad = r * (k - 0.35) / (rings + 0.15)
            for j in range(per):
                a = 2 * math.pi * (j + 0.5 * (k % 2) + wob[j % k]) / per
                out.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
        return out
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    left, top, right, bottom = min(xs), min(ys), max(xs), max(ys)
    area = 0.0
    for i in range(len(poly)):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % len(poly)]
        area += ax * by - bx * ay
    cell = math.sqrt(abs(area) / 2 / n)
    out = []
    y = top + cell / 2
    while y < bottom:
        x = left + cell / 2
        while x < right:
            p = (x + (rnd() - 0.5) * cell * 0.7, y + (rnd() - 0.5) * cell * 0.7)
            if _inside(poly, p):
                out.append(p)
            x += cell
        y += cell
    return out


def _clip(poly, a, b, c):
    """The part of poly where a*x + b*y <= c (one Sutherland-Hodgman step)."""
    out = []
    n = len(poly)
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]
        fp, fq = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
        if fp <= 0:
            out.append(p)
        if (fp < 0 < fq) or (fq < 0 < fp):
            t = fp / (fp - fq)
            out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out


def cells(poly, pts):
    """Each point's piece: the part of poly nearer it than any other point. Only points close enough to cut a piece
    are tried (half their distance must be inside the piece's farthest corner), nearest first."""
    out = []
    for i, (sx, sy) in enumerate(pts):
        others = sorted((((qx - sx) ** 2 + (qy - sy) ** 2), j) for j, (qx, qy) in enumerate(pts) if j != i)
        piece = list(poly)
        for d2, j in others:
            reach = max((px - sx) ** 2 + (py - sy) ** 2 for px, py in piece) if piece else 0
            if d2 / 4 > reach:   # this point, and every farther one, is too far away to cut the piece
                break
            qx, qy = pts[j]
            piece = _clip(piece, qx - sx, qy - sy, (qx * qx + qy * qy - sx * sx - sy * sy) / 2)
            if len(piece) < 3:
                break
        if len(piece) >= 3:
            out.append(piece)
    return out


def draw(ctx, box, rnd, c, settings=None, lw=1.0, dpi=300, **_opts):
    shape = shape_of(settings)
    poly = outline(box, shape)
    pieces = cells(poly, sites(box, shape, PIECES[max(1, min(10, c)) - 1], rnd))
    ctx.save()
    ctx.stroke_style = "#000"
    ctx.line_join, ctx.line_cap = "round", "round"
    ctx.line_width = max(2.0, lw * 2.4)   # the lead between the pieces
    ctx.begin_path()
    for piece in pieces:
        ctx.move_to(*piece[0])
        for p in piece[1:]:
            ctx.line_to(*p)
        ctx.close_path()
    ctx.stroke()
    ctx.line_width = max(3.0, lw * 4.0)   # the window's frame, heavier
    ctx.begin_path()
    ctx.move_to(*poly[0])
    for p in poly[1:]:
        ctx.line_to(*p)
    ctx.close_path()
    ctx.stroke()
    ctx.restore()
    return {"shape": shape, "pieces": len(pieces)}
