"""Arranging a page on the preview: select a box, drag it, drag its handles, snap it, nudge it with the keys.

The preview's Page holds an Arranger while the page shown is arranged by hand (inkengine.arrange). The Arranger knows
the page's boxes and where the layout's area is on the picture, draws the boxes' outlines, the selected one's handles
and the guides it snaps to, and turns the pointer, a finger and the keys into changes, which it asks for through its
signals; the window makes them (an undo step each: one for a whole drag) and draws the page again.

Boxes snap to a grid (GRID steps across and down the area) and to the edges and middles of the other boxes and the
area; Shift held while dragging (or nudging) places them freely. Alt and an arrow resize the selected box from its end
(right; left, right to left) or bottom edge. A touch screen's handles are theme.TOUCH_TARGET
across, and a long press opens the box's menu (a right click does with a mouse).
"""

from PySide6.QtCore import QObject, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPen

from inkengine import i18n, pictures
from inkengine.arrange import MIN_SIZE, PICTURE, clean_box
from inkengine.i18n import tr
from inkengine.patterns import NAMES

from . import theme

GRID = 24              # snap steps across (and down) the area
SNAP_PX = 8            # how near (screen px) an edge comes before it snaps; doubled on a touch screen
HANDLE_PX = 9          # a handle's drawn size with a mouse (its reach is HIT_PX)
HIT_PX = 14
NUDGE = 1 / 96         # one arrow key press, as a share of the area (Shift: a fine step, without snapping)
FINE = 1 / 480
LONG_PRESS_MS = 550
DRAG_PX = 4            # a press that moves less than this is a click, not a drag
UNSELECTED_ALPHA = 200  # the other boxes' dashed outlines: plainly lighter than the selected one's, still 3:1 on white
KIND_NAMES = {"text": "Text box", "line": "Line", "title": "Title", "name": "Name line", "image": "Your own picture"}
# the handles: which edges each one moves (left, top, right, bottom)
HANDLES = {"nw": (1, 1, 0, 0), "n": (0, 1, 0, 0), "ne": (0, 1, 1, 0), "e": (0, 0, 1, 0), "se": (0, 0, 1, 1),
           "s": (0, 0, 0, 1), "sw": (1, 0, 0, 1), "w": (1, 0, 0, 0)}


def item_name(item):
    """What a box is called (translated): its pattern for a design, its picture for one of Inkline's, else its kind."""
    if item.get("kind") == "design":
        return tr(NAMES.get(item.get("gen"), item.get("gen") or "Design"))
    if item.get("kind") == "picture":
        word = pictures.word(item.get("picture", PICTURE), i18n.LANG)
        return word[:1].upper() + word[1:]
    return tr(KIND_NAMES.get(item.get("kind"), "Box"))


def snap(value, targets, reach):
    """value moved to the nearest target within reach: (the new value, the target) or (value, None)."""
    best, at = reach, None
    for t in targets:
        if abs(t - value) <= best:
            best, at = abs(t - value), t
    return (value if at is None else at), at


class Arranger(QObject):
    selected = Signal(int)            # a box was chosen (-1: none)
    changed = Signal(list, str)       # the boxes, changed, and what changed them ("move", "resize", "nudge", "size")
    finished = Signal()               # a drag ended: the next change is a new undo step
    removed = Signal(int)
    duplicated = Signal(int)
    menu_wanted = Signal(int, QPointF)   # the box's menu, at a place on the page widget

    def __init__(self, page):
        super().__init__(page)
        self.page = page
        self.items = []
        self.area = QRectF(0, 0, 1, 1)   # the layout's area, as shares of the picture
        self.sel = -1
        self._drag = None                # (handle or "move", where it started (widget px), the box then)
        self._moved = False
        self.guides = []                 # ("x" or "y", share): where the dragged box snapped, drawn while dragging
        self._long = QTimer(self, singleShot=True, interval=LONG_PRESS_MS, timeout=self._long_press)
        self._long_at = None

    # --- what's shown ---------------------------------------------------------------------------------------
    def set_items(self, items, area, sel):
        if self._drag is not None:   # the page drawn mid-drag: the boxes being dragged are the ones shown
            return
        self.items = [dict(it) for it in items]
        self.area = QRectF(area)
        self.sel = sel if 0 <= sel < len(items) else -1
        self.page.update()

    def dragging(self):
        return self._drag is not None and self._moved

    def _area_rect(self):
        """The layout's area in widget pixels."""
        r = self.page.page_rect()
        a = self.area
        return QRectF(r.x() + a.x() * r.width(), r.y() + a.y() * r.height(), a.width() * r.width(), a.height() * r.height())

    def rect_of(self, k):
        a = self._area_rect()
        x, y, w, h = self.items[k]["box"]
        return QRectF(a.x() + x * a.width(), a.y() + y * a.height(), w * a.width(), h * a.height())

    def _touch(self):
        return theme.TOUCH["on"]

    def hit_size(self):
        return theme.TOUCH_TARGET if self._touch() else HIT_PX

    def handle_size(self):
        return theme.TOUCH_TARGET // 2 if self._touch() else HANDLE_PX

    def handle_out(self):
        """How far a handle's centre sits outside the box's edge: a touch screen's large handles go just outside it,
        so they never cover the box's own letters or lines; a mouse's small ones sit on the edge."""
        return self.handle_size() / 2 if self._touch() else 0.0

    def handle_points(self, k):
        r = self.rect_of(k)
        o = self.handle_out()
        if o:   # outside the box, but never past the preview's edge (a box on a page that fills it), where it'd be cut
            half, wd, ht = self.handle_size() / 2, self.page.width(), self.page.height()
            out_x = lambda v: max(half, min(wd - half, v))
            out_y = lambda v: max(half, min(ht - half, v))
        else:
            out_x = out_y = lambda v: v
        xs = {"w": out_x(r.left() - o), "c": r.center().x(), "e": out_x(r.right() + o)}
        ys = {"n": out_y(r.top() - o), "c": r.center().y(), "s": out_y(r.bottom() + o)}
        out = {}
        for name in HANDLES:
            v = name[0] if name[0] in "ns" else "c"
            h = name[-1] if name[-1] in "we" else "c"
            out[name] = QPointF(xs[h], ys[v])
        if r.width() < 3 * self.hit_size() or r.height() < 3 * self.hit_size():   # small: the corners only
            out = {n: p for n, p in out.items() if len(n) == 2 or r.width() >= 3 * self.hit_size() and n in "ns"
                   or r.height() >= 3 * self.hit_size() and n in "we"}
        return out

    def hit(self, pos):
        """(index, handle) under a point: a handle of the selected box first, then the topmost box ("move")."""
        pos = QPointF(pos)
        if 0 <= self.sel < len(self.items):
            half = self.hit_size() / 2
            for name, p in self.handle_points(self.sel).items():
                if abs(p.x() - pos.x()) <= half and abs(p.y() - pos.y()) <= half:
                    return self.sel, name
        for k in range(len(self.items) - 1, -1, -1):
            r = self.rect_of(k)
            grow = max(0.0, (self.hit_size() - min(r.width(), r.height())) / 2)   # a thin line is still easy to hit
            if r.adjusted(-grow, -grow, grow, grow).contains(pos):
                return k, "move"
        return -1, None

    # --- the pointer and a finger --------------------------------------------------------------------------
    def press(self, pos, mods=Qt.KeyboardModifier.NoModifier, touch=False):
        """A press on the page: True when it's the Arranger's (on a box), so the page doesn't pan."""
        k, handle = self.hit(pos)
        if k != self.sel:
            self.sel = k
            self.selected.emit(k)
            self.page.update()
        if k < 0:
            return False
        self._drag = (handle, QPointF(pos), list(self.items[k]["box"]))
        self._moved = False
        if touch:
            self._long_at = QPointF(pos)
            self._long.start()
        return True

    def move(self, pos, mods=Qt.KeyboardModifier.NoModifier):
        if self._drag is None:
            return False
        handle, start, box = self._drag
        d = QPointF(pos) - start
        reach = DRAG_PX * (3 if self._long.isActive() else 1)
        if not self._moved and d.manhattanLength() < reach:
            return True
        self._long.stop()
        self._moved = True
        a = self._area_rect()
        if a.width() <= 0 or a.height() <= 0:
            return True
        dx, dy = d.x() / a.width(), d.y() / a.height()
        free = bool(mods & Qt.KeyboardModifier.ShiftModifier)
        new = self._moved_box(box, handle, dx, dy, free, a)
        if new != self.items[self.sel]["box"]:
            self.items[self.sel] = {**self.items[self.sel], "box": new}
            self.changed.emit([dict(it) for it in self.items], "move" if handle == "move" else "resize")
        self.page.update()
        return True

    def release(self):
        self._long.stop()
        if self._drag is None:
            return False
        moved, self._moved, self._drag = self._moved, False, None
        self.guides = []
        self.page.update()
        if moved:
            self.finished.emit()
        return True

    def cancel(self):
        """A drag stopped without finishing (a second finger came down): what it did so far stays."""
        self.release()

    def _long_press(self):
        if self._drag is not None and not self._moved and self.sel >= 0:
            at = self._long_at
            self._drag = None
            self.menu_wanted.emit(self.sel, at)

    def menu_at(self, pos):
        """A right click: the menu of the box under it (selecting it)."""
        k, _h = self.hit(pos)
        if k < 0:
            return False
        if k != self.sel:
            self.sel = k
            self.selected.emit(k)
            self.page.update()
        self.menu_wanted.emit(k, QPointF(pos))
        return True

    # --- snapping ----------------------------------------------------------------------------------------------
    def _targets(self, axis):
        """The shares a box's edge may snap to along an axis: the area's edges and middle, the other boxes' edges and
        middles, and the grid."""
        out = [0.0, 0.5, 1.0] + [i / GRID for i in range(GRID + 1)]
        j = 0 if axis == "x" else 1
        for k, it in enumerate(self.items):
            if k == self.sel:
                continue
            b = it["box"]
            out += [b[j], b[j] + b[j + 2], b[j] + b[j + 2] / 2]
        return out

    def _moved_box(self, box, handle, dx, dy, free, a):
        x, y, w, h = box
        self.guides = []
        if handle == "move":
            x, y = x + dx, y + dy
            if not free:
                x = self._snap_move(x, w, "x", SNAP_PX * (2 if self._touch() else 1) / a.width())
                y = self._snap_move(y, h, "y", SNAP_PX * (2 if self._touch() else 1) / a.height())
            x, y = max(0.0, min(1 - w, x)), max(0.0, min(1 - h, y))
            return clean_box([x, y, w, h])
        left, top, right, bottom = HANDLES[handle]
        x0, y0, x1, y1 = x, y, x + w, y + h
        rx, ry = SNAP_PX * (2 if self._touch() else 1) / a.width(), SNAP_PX * (2 if self._touch() else 1) / a.height()
        if left:
            x0 = self._snap_edge(min(x1 - MIN_SIZE, max(0.0, x0 + dx)), "x", rx, free)
        if right:
            x1 = self._snap_edge(max(x0 + MIN_SIZE, min(1.0, x1 + dx)), "x", rx, free)
        if top:
            y0 = self._snap_edge(min(y1 - MIN_SIZE, max(0.0, y0 + dy)), "y", ry, free)
        if bottom:
            y1 = self._snap_edge(max(y0 + MIN_SIZE, min(1.0, y1 + dy)), "y", ry, free)
        return clean_box([x0, y0, max(MIN_SIZE, x1 - x0), max(MIN_SIZE, y1 - y0)])

    def _snap_edge(self, v, axis, reach, free):
        if free:
            return v
        v2, at = snap(v, self._targets(axis), reach)
        if at is not None:
            self.guides.append((axis, at))
        return v2

    def _snap_move(self, pos, size, axis, reach):
        """The start of a moving box, snapped by whichever of its start, middle or end comes nearest a target."""
        targets = self._targets(axis)
        best = None
        for off in (0.0, size / 2, size):
            v, at = snap(pos + off, targets, reach)
            if at is not None and (best is None or abs(at - pos - off) < best[0]):
                best = (abs(at - pos - off), at - off, at)
        if best is None:
            return pos
        self.guides.append((axis, best[2]))
        return best[1]

    # --- the keys ----------------------------------------------------------------------------------------------
    def key(self, e):
        """With the preview focused: the arrows nudge the selected box (Shift: a fine step), Alt and an arrow resize it
        (resize_by), Delete removes it, Ctrl+D duplicates it, Escape lets go of it, the Menu key opens its menu. True
        when the key was used."""
        key, mods = e.key(), e.modifiers()
        if self.sel < 0 or self.sel >= len(self.items):
            return False
        moves = {Qt.Key.Key_Left: (-1, 0), Qt.Key.Key_Right: (1, 0), Qt.Key.Key_Up: (0, -1), Qt.Key.Key_Down: (0, 1)}
        if key in moves and mods & Qt.KeyboardModifier.AltModifier:
            self.resize_by(*moves[key], fine=bool(mods & Qt.KeyboardModifier.ShiftModifier))
            return True
        if key in moves:
            step = FINE if mods & Qt.KeyboardModifier.ShiftModifier else NUDGE
            dx, dy = moves[key]
            x, y, w, h = self.items[self.sel]["box"]
            new = clean_box([x + dx * step, y + dy * step, w, h])
            if new != self.items[self.sel]["box"]:
                self.items[self.sel] = {**self.items[self.sel], "box": new}
                self.changed.emit([dict(it) for it in self.items], "nudge")
                self.page.update()
            return True
        if key in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            self.removed.emit(self.sel)
            return True
        if key == Qt.Key.Key_D and mods & Qt.KeyboardModifier.ControlModifier:
            self.duplicated.emit(self.sel)
            return True
        if key == Qt.Key.Key_Escape:
            self.select(-1)
            return True
        if key == Qt.Key.Key_Menu or (key == Qt.Key.Key_F10 and mods & Qt.KeyboardModifier.ShiftModifier):
            self.menu_wanted.emit(self.sel, self.rect_of(self.sel).center())
            return True
        return False

    def resize_by(self, dx, dy, fine=False):
        """Alt and an arrow (or the box's menu → Box size): the selected box's end edge (its right one; its left one
        right to left, where a box ends on the left) or its bottom edge moves the way the arrow points on the screen,
        a nudge's step (fine: Shift's), kept on the page and at least MIN_SIZE across, as a drag of that handle is."""
        if not 0 <= self.sel < len(self.items):
            return False
        step = FINE if fine else NUDGE
        handle = ("w" if theme.is_rtl() else "e") if dx else "s"
        box = list(self.items[self.sel]["box"])
        new = self._moved_box(box, handle, dx * step, dy * step, True, self._area_rect())
        self.guides = []
        if new == self.items[self.sel]["box"]:
            return False
        self.items[self.sel] = {**self.items[self.sel], "box": new}
        self.changed.emit([dict(it) for it in self.items], "size")
        self.page.update()
        return True

    def select(self, k):
        k = k if 0 <= k < len(self.items) else -1
        if k != self.sel:
            self.sel = k
            self.selected.emit(k)
        self.page.update()

    def step(self, forward):
        """Tab and Shift+Tab: the next (or previous) box; False past the last (or first), so the focus moves on."""
        n = len(self.items)
        k = self.sel + (1 if forward else -1) if self.sel >= 0 else (0 if forward else n - 1)
        if not 0 <= k < n:
            self.select(-1)
            return False
        self.select(k)
        return True

    # --- drawing -----------------------------------------------------------------------------------------------
    def tag_rect(self, r, width, height):
        """Where the selected box's name tag goes: above the box (inside it at the top of the page), clear of its
        handles, from the box's start corner (its right one, right to left), kept inside the page across."""
        hs, page = self.handle_size(), self.page.page_rect()
        gap = hs / 2 + self.handle_out()
        y = r.top() - height - gap if r.top() - height - gap >= page.top() else r.top() + hs / 2 + 2
        x = r.right() - hs - width if theme.is_rtl() else r.left() + hs
        x = max(page.left(), min(x, page.right() - width))
        return QRectF(x, y, width, height)

    def paint(self, p):
        t = theme.tokens()
        accent = QColor(theme.paper_accent(t))   # drawn on white paper: an accent that shows there in every theme
        faint = QColor(accent)
        faint.setAlpha(UNSELECTED_ALPHA)
        p.save()
        p.setRenderHint(p.RenderHint.Antialiasing, True)
        p.setBrush(Qt.BrushStyle.NoBrush)
        for k in range(len(self.items)):   # every box, so an empty text box or title can be found
            if k != self.sel:
                p.setPen(QPen(faint, 1, Qt.PenStyle.DashLine))
                p.drawRect(self.rect_of(k))
        a = self._area_rect()
        p.setPen(QPen(accent, 1, Qt.PenStyle.DotLine))
        for axis, at in self.guides:
            if axis == "x":
                x = a.x() + at * a.width()
                p.drawLine(QPointF(x, a.top()), QPointF(x, a.bottom()))
            else:
                y = a.y() + at * a.height()
                p.drawLine(QPointF(a.left(), y), QPointF(a.right(), y))
        if 0 <= self.sel < len(self.items):
            r = self.rect_of(self.sel)
            p.setPen(QPen(accent, 2))
            p.drawRect(r)
            hs = self.handle_size()
            p.setBrush(QColor(theme.PAPER_COLOUR))
            for pt in self.handle_points(self.sel).values():
                box = QRectF(pt.x() - hs / 2, pt.y() - hs / 2, hs, hs)
                p.drawEllipse(box) if self._touch() else p.drawRect(box)
            # its name in a tag above it (inside, when it's at the top of the page), as a poster's sheets are named
            f = QFont()
            f.setPixelSize(12 if not self._touch() else 14)
            f.setBold(True)
            p.setFont(f)
            name = item_name(self.items[self.sel])
            tag = self.tag_rect(r, p.fontMetrics().horizontalAdvance(name) + 12, p.fontMetrics().height() + 4)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(accent)
            p.drawRect(tag)
            p.setPen(QColor(theme.paper_accent_ink(t)))
            p.drawText(tag, Qt.AlignmentFlag.AlignCenter, name)
        p.restore()

    # the pointer's shape over a handle: the way it resizes (the handles are named as they sit on the screen, so right
    # to left needs nothing more), and a move cross over a box
    CURSORS = {"nw": Qt.CursorShape.SizeFDiagCursor, "se": Qt.CursorShape.SizeFDiagCursor,
               "ne": Qt.CursorShape.SizeBDiagCursor, "sw": Qt.CursorShape.SizeBDiagCursor,
               "e": Qt.CursorShape.SizeHorCursor, "w": Qt.CursorShape.SizeHorCursor,
               "n": Qt.CursorShape.SizeVerCursor, "s": Qt.CursorShape.SizeVerCursor,
               "move": Qt.CursorShape.SizeAllCursor}

    def cursor_at(self, pos):
        """The pointer's shape over pos: a resize arrow over the selected box's handles, a move cross over a box,
        None elsewhere (the page's own cursor). During a drag, the dragged handle's."""
        if self._drag is not None:
            return self.CURSORS.get(self._drag[0])
        if pos is None:
            return None
        _k, handle = self.hit(pos)
        return self.CURSORS.get(handle)
