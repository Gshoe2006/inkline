"""What Print and Save produce, for whatever the state shows (2.x's job, runBook, runPoster...).

A Job is a run of pages at true paper size, each drawn with the engine at the settings' dpi: the page,
every page of a booklet or photo book, the sides of a fold-and-staple book, or a poster's sheets.
run() draws a job onto a QPdfWriter or QPrinter, page by page, on whatever thread calls it.
"""

import re
from dataclasses import dataclass, replace

from PySide6.QtCore import QMarginsF
from PySide6.QtGui import QPageLayout, QPageSize, QPainter, QPicture
try:
    from PySide6.QtPrintSupport import QPrinter
except ImportError:   # iOS: Qt has no printing there (Print hands a PDF to iOS's own dialog: ios_print)
    QPrinter = None

from inkengine import book, output, poster
from inkengine.canvas import QtCanvas
from inkengine.arrange import has_answers
from inkengine.page import (PANELS, PageSpec, backs_page, draw_page, geometry, has_answer, layout_answer_page, panel_specs,
                            single_page)
from inkengine.testpage import draw_test_page
from inkengine.i18n import tr
from inkengine.listsep import COMMAS, SEMICOLONS

from .classset import (MAX_COPIES, ClassSet, copies_have_answers, copies_vary, copy_labels, copy_seed,  # noqa: F401
                       copy_settings, LEVELS, level_name, level_settings, named_pages, parse_class, parse_names, always_vary,
                       takes_names, writes_names)
from .render import shown_copy, view

PAPER_IDS = {"letter": QPageSize.PageSizeId.Letter, "a4": QPageSize.PageSizeId.A4}


@dataclass
class Job:
    name: str              # file name without extension
    label: str             # page, booklet, photo book, poster, test page
    count: int
    orient: str
    geometry: object       # the page geometry at the settings' dpi
    draw: object           # draw(ctx, i): page i onto a canvas of that geometry
    duplex: bool = False   # fold-and-staple: double-sided, flipping on the short edge
    answers: int = 0       # copies: answer pages after them; booklets: the answer book's pages (counted in count)
    copies: int = 0        # booklets: how many booklets the pages make up
    backs: bool = False    # memory cards with their backs: each page of cards followed by its backs, double-sided,
                           # flipping on the long edge

    @property
    def unit(self):
        return "sheet" if self.label == "poster" else "page"

    def amount(self):
        """ "14-page booklet", "2 sheets (both sides)": what the job prints, for the status line."""
        if self.backs:   # memory cards: each sheet of cards and its backs
            n = (self.count - self.answers) // 2
            return (tr("1 sheet of cards with their backs (both sides)") if n == 1 else
                    tr("{n} sheets of cards with their backs (both sides)")).format(n=n)
        books = (tr("1 booklet") if self.copies == 1 else tr("{n} booklets")).format(n=self.copies)
        if self.duplex:   # a fold-and-staple book: two printed sides per sheet
            n = self.count // 2
            sheets = (tr("1 sheet (both sides)") if n == 1 else tr("{n} sheets (both sides)")).format(n=n)
            if self.label != "booklets":
                return sheets
            return (tr("{books} and an answer book, {sheets}") if self.answers else tr("{books}, {sheets}")).format(
                books=books, sheets=sheets)
        if self.label == "booklets":
            if self.answers:
                return tr("{books} ({n} pages) and a {m}-page answer book").format(books=books, n=self.count - self.answers,
                                                                                   m=self.answers)
            return tr("{books} ({n} pages)").format(books=books, n=self.count)
        if self.label == "copies":
            n = self.count - self.answers
            if self.answers:
                return (tr("{n} copies and 1 answer page") if self.answers == 1 else
                        tr("{n} copies and {m} answer pages")).format(n=n, m=self.answers)
            return tr("{n} copies").format(n=n)
        if self.label == "poster":
            return tr("{n}-sheet poster").format(n=self.count)
        if self.label == "photo book":
            return tr("{n}-page photo book").format(n=self.count)
        return tr("{n}-page booklet").format(n=self.count)


def base_name(state):
    """2.x's file names: inkline-maze-12345, or inkline-<photo name>."""
    s = state.settings
    if s.mode == "make":
        return f"inkline-{s.gen}-{s.seed}"
    nm = state.photo.name if state.photo else "photo"
    nm = re.sub(r"\.[^.]+$", "", re.split(r"[\\/]", nm)[-1])   # a path from Linux or Windows
    return "inkline-" + re.sub(r"[^\w-]+", "-", nm).lower()


COVER_WORDS = ("cover", "the cover", "portada", "la portada")
ANSWER_WORDS = ("answers", "answer", "answer pages", "respuestas", "soluciones")


def parse_pages(text, pages):
    """Which pages (0-based, in order) a list like "3-5, 8, cover, answers" picks, counting as the pager does
    (the cover, when there is one, is page 1). Empty text picks every page. Raises ValueError with a message
    to show when the text doesn't make sense. "cover" and "answers" are understood in every language Inkline has, and
    full-width and Arabic commas and semicolons (3-5، 8) separate as well as "," and ";"."""
    text = (text or "").strip().lower().replace("–", "-").replace("—", "-")
    if not text:
        return list(range(len(pages)))
    n, chosen = len(pages), set()
    for token in [t.strip() for t in re.split(rf"[{COMMAS}{SEMICOLONS}]", text) if t.strip()]:
        if token in COVER_WORDS or token == tr("cover").lower():
            found = [i for i, p in enumerate(pages) if p.kind in ("cover", "pcover")]
            if not found:
                raise ValueError(tr("This book has no cover page."))
            chosen.update(found)
        elif token in ANSWER_WORDS or token == tr("answers").lower():
            found = [i for i, p in enumerate(pages) if p.kind == "answers"]
            if not found:
                raise ValueError(tr("This book has no answer pages."))
            chosen.update(found)
        elif m := re.fullmatch(r"(\d+)\s*(?:-\s*(\d+))?", token):
            a, b = int(m.group(1)), int(m.group(2) or m.group(1))
            if a > b:
                a, b = b, a
            if a < 1 or b > n:
                raise ValueError((tr("There's no page {p}: this book has {n} pages.") if n != 1 else
                                  tr("There's no page {p}: this book has 1 page.")).format(p=b if b > n else a, n=n))
            chosen.update(range(a - 1, b))
        else:
            raise ValueError(tr("“{token}” isn't a page. Use page numbers, ranges like 3-5, “cover” or “answers”.").format(
                token=token))
    if not chosen:
        raise ValueError(tr("No pages there. Use page numbers, ranges like 3-5, “cover” or “answers”."))
    return sorted(chosen)


def _runs(indices):
    """["3–5", "8"]: a choice of pages (0-based) as 1-based runs."""
    runs, start = [], None
    for k, i in enumerate(indices):
        if start is None:
            start = i
        if k + 1 == len(indices) or indices[k + 1] != i + 1:
            runs.append(f"{start + 1}" if start == i else f"{start + 1}–{i + 1}")
            start = None
    return runs


def describe_pages(indices, total, sheets=False):
    """ "pages 3–5 and 8": a short name for a choice of pages (1-based, ranges joined); with sheets, of sheets."""
    runs = _runs(indices)
    names = (tr("{list} and {last}").format(list=", ".join(runs[:-1]), last=runs[-1]) if len(runs) > 1
             else runs[0] if runs else "")
    if sheets:
        return (tr("sheets {names}") if len(indices) > 1 else tr("sheet {names}")).format(names=names)
    return (tr("pages {names}") if len(indices) > 1 else tr("page {names}")).format(names=names)


def fold_sheets(indices, n):
    """The sheets (0-based) of an n-page fold-and-staple book that carry any of these pages."""
    sides = book.fold_order(n)
    return sorted({k // 2 for k, side in enumerate(sides) if set(side) & set(indices)})





def job(state, only="", copies=1, vary=False, answers=False, names=(), answer_book=False, levels=()):
    """What Print and Save PDF produce. only: a choice of pages as parse_pages() reads it (booklets and photo
    books; empty for all). copies: how many of a single page, each with its own design when vary (Make one up),
    then with answers their answer pages, each copy numbered to match. Raises ValueError when the choice of
    pages doesn't make sense. names: a class set, one copy per name, each name on its copy's "Name" line (only
    with the Name line on, or on a design that writes the name itself: takes_names); they replace copies. levels:
    each name's own age level ("" for the page's): that child's copy, or booklet, is made at it (level_settings)."""
    s, v = state.settings, view(state)
    if v.kind == "testpage":
        st = replace(s, orient="portrait")
        return Job("inkline-printer-test", "test page", 1, "portrait", geometry(st), lambda ctx, i: draw_test_page(ctx, st))
    if v.kind == "poster":
        P, spec = poster.poster_geometry(s), single_page(s, state.photo)
        return Job(f"{base_name(state)}-poster-{P.cols}x{P.rows}", "poster", P.sheets, s.orient, geometry(s),
                   lambda ctx, i: poster.draw_sheet(ctx, s, P, spec, i))
    photo_book = s.mode == "convert" and s.photobook and state.photos
    named = list(names)[:MAX_COPIES] if takes_names(s) else []
    if v.kind in ("booklet", "fold") and not photo_book and (named or int(copies or 1) > 1):
        return _booklets(state, only, copies, vary, named, answer_book and s.key, _levels(levels, named))
    if v.kind in ("booklet", "photobook", "fold"):
        pages = book.photo_book_pages(s, state.photos) if photo_book else book.book_pages(s)
        name = f"inkline-photobook-{len(pages)}p" if photo_book else f"inkline-booklet-{s.seed}"
        label = "photo book" if photo_book else "booklet"
        picked = parse_pages(only, pages)
        part = bool((only or "").strip()) and len(picked) < len(pages)
        if part:   # inkline-booklet-123-p1_3-5_8
            name += "-p" + "_".join(_runs(picked)).replace("–", "-")
        if s.fold:
            pages = book.fold_pages(pages)
            sides = [k for sheet in (fold_sheets(picked, len(pages)) if part else range(len(pages) // 4))
                     for k in (2 * sheet, 2 * sheet + 1)]
            return Job(f"{name}-fold", label, len(sides), "landscape", book.sheet_geometry(s),
                       lambda ctx, i: book.draw_fold_side(ctx, s, pages, sides[i]), duplex=True)
        g = geometry(s)
        return Job(name, label, len(picked), s.orient, g, lambda ctx, i: draw_page(ctx, g, pages[picked[i]], s))
    g, spec = geometry(s), single_page(s, state.photo)
    names = list(names)[:MAX_COPIES] if takes_names(s) else []
    copies = len(names) if names else max(1, min(MAX_COPIES, int(copies or 1)))
    levels = _levels(levels, names)
    backs = card_backs(s)
    if copies == 1 and not names:
        if backs:   # the cards, then their backs for the other side of the sheet
            pages = [spec, backs_page(spec)]
            return Job(base_name(state) + "-with-backs", "page", 2, s.orient, g,
                       lambda ctx, i: draw_page(ctx, g, pages[i], s), backs=True)
        return Job(base_name(state), "page", 1, s.orient, g, lambda ctx, i: draw_page(ctx, g, spec, s))
    vary = (vary or always_vary(s)) and copies_vary(s)[0]   # a photo has one look, a plain name page one design: their copies are alike
    name = f"{base_name(state)}-{copies}{'-designs' if vary else '-copies'}{'-named' if names else ''}"
    answers = answers and copies_have_answers(s)
    labels = copy_labels(names) if names else [tr("Copy {n}").format(n=i + 1) for i in range(copies)]

    def copy_s(i):   # a child's copy at their own level: that level's complexity
        return level_settings(s, levels[i])

    def copy_spec(i):
        si = replace(spec, seed=copy_seed(s.seed, i)) if vary else spec
        if levels[i]:
            si = replace(si, c=copy_s(i).complexity)
        return replace(si, filled_name=names[i]) if names else si
    if backs:   # each copy's cards, then their backs (memory cards have nothing to solve)
        return Job(name + "-with-backs", "copies", 2 * copies, s.orient, g,
                   lambda ctx, i: draw_page(ctx, g, copy_spec(i // 2) if i % 2 == 0 else backs_page(copy_spec(i // 2)),
                                            copy_s(i // 2)),
                   backs=True)
    if not answers:
        return Job(name, "copies", copies, s.orient, g, lambda ctx, i: draw_page(ctx, g, copy_spec(i), copy_s(i)))
    # each answer is called by its copy's name, or "Copy 7", which unnamed copies carry under them (in the
    # margin: a page number's band would shrink the design, and copy 1 would no longer be the one shown); alike
    # copies share one answer
    # alike copies share one answer, and so do alike copies at each level: one for each level there is
    kinds = list(dict.fromkeys(levels[:copies]))
    every = tr("Every copy") if len(kinds) == 1 else ""
    designs = [replace(copy_spec(i), stamp="" if names else labels[i],
                       key_label=labels[i] if vary else every or _level_label(levels[i])) for i in range(copies)]
    firsts = [designs[levels.index(lv)] for lv in kinds]
    solved = designs if vary else firsts
    if s.gen == "bingo":   # every card is called from one caller's sheet (one for each level's cards)
        solved = [replace(d, key_label=tr("Caller's sheet for every card") if every else
                          tr("Caller's sheet for {level}").format(level=_level_label(lv)))
                  for d, lv in zip(firsts, kinds)]
    if spec.layout:   # a page arranged by hand: each copy's answers where its puzzles are on it
        keys = [layout_answer_page(d) for d in solved if has_answers(d, s)]
    else:
        if PANELS.get(s.sheet, 1) > 1:   # a sheet of several designs: an answer for each puzzle on it
            solved = [p for d in solved for p in panel_specs(g, d, s) if has_answer(p.gen, s)]
        keys = [PageSpec(kind="answers", header=True, title=tr("Answers"), items=solved[k:k + 4])
                for k in range(0, len(solved), 4)]
    pages = designs + keys
    return Job(name + "-with-answers", "copies", len(pages), s.orient, g,
               lambda ctx, i: draw_page(ctx, g, pages[i], s), answers=len(keys))


def card_backs(s):
    """Whether a single page prints with a page of card backs after it: memory cards with Card backs on, one design
    on the sheet."""
    return (s.mode == "make" and s.gen == "memory" and bool(getattr(s, "memory_backs", False))
            and PANELS.get(s.sheet, 1) == 1 and s.sheet != "free" and not s.booklet and not s.poster and not s.testpage)


def _levels(levels, names):
    """Each named copy's own level ("" for the page's), one for every copy there can be."""
    levels = [lv if lv in LEVELS else "" for lv in list(levels or ())[:len(names)]]
    return levels + [""] * (MAX_COPIES - len(levels))


def _level_label(level):
    """What alike copies at one level are called on the answer pages: "Ages 4–6", or the page's own level."""
    return level_name(level) or tr("Page's level")


def _booklets(state, only, copies, vary, names, answer_book=False, levels=None):
    """A class set of booklets: each its own (with vary, its own designs; with names, the child's name on the
    cover, on every Name line and over its answers), one after another, each with only the pages chosen. With
    answer_book, the answer pages leave the children's booklets and follow them all as the teacher's answer book,
    each headed with its child's name (or "Booklet 3", which that booklet's cover then says too)."""
    s = state.settings
    copies = len(names) if names else max(1, min(MAX_COPIES, int(copies or 1)))
    vary = (vary or always_vary(s)) and s.mode == "make"
    levels = levels or [""] * copies

    def whose(i):
        return names[i] if names else tr("Booklet {n}").format(n=i + 1) if answer_book else ""
    books = [(si, named_pages(book.book_pages(si), whose(i)))
             for i, si in enumerate(copy_settings(s, i, vary, levels[i]) for i in range(copies))]
    keys = []
    if answer_book:   # the answers, in booklet order, without the booklet's page numbers
        keys = [replace(p, page_no=0) for _si, ps in books for p in ps if p.kind == "answers"]
        books = [(si, [p for p in ps if p.kind != "answers"]) for si, ps in books]
    first = books[0][1]
    picked = parse_pages(only, first)   # every booklet has the same pages, so they're chosen once
    part = bool((only or "").strip()) and len(picked) < len(first)
    name = f"inkline-booklet-{s.seed}-{copies}-booklets{'-named' if names else ''}{'-answer-book' if keys else ''}"
    if part:
        name += "-p" + "_".join(_runs(picked)).replace("–", "-")
    if s.fold:   # each booklet folds and staples on its own: its sheets, one booklet after another
        sides = []
        for si, pages in books:
            folded = book.fold_pages(pages)
            sheets = fold_sheets(picked, len(folded)) if part else range(len(folded) // 4)
            sides += [(si, folded, k) for sheet in sheets for k in (2 * sheet, 2 * sheet + 1)]
        if keys:   # the answer book folds as a booklet of its own
            folded = book.fold_pages(keys)
            sides += [(s, folded, k) for sheet in range(len(folded) // 4) for k in (2 * sheet, 2 * sheet + 1)]
        return Job(f"{name}-fold", "booklets", len(sides), "landscape", book.sheet_geometry(s),
                   lambda ctx, i: book.draw_fold_side(ctx, *sides[i]), duplex=True, copies=copies, answers=len(keys))
    g = geometry(s)
    pages = [(si, ps[k]) for si, ps in books for k in picked] + [(s, p) for p in keys]
    return Job(name, "booklets", len(pages), s.orient, g, lambda ctx, i: draw_page(ctx, g, pages[i][1], pages[i][0]),
               copies=copies, answers=len(keys))


def printed_orient(s, kind):
    """Which way round the sheet goes through the printer for a view: as job() prints it."""
    if kind == "testpage":
        return "portrait"
    if kind == "fold":
        return "landscape"
    return s.orient


_margin_cache = {}


def printer_margins(name, s, orient):
    """What a printer can't reach on this paper: (name shown to people, (left, top, right, bottom) in inches,
    (width, height) of the paper in inches). name "" is the system's default printer. None with no printer."""
    try:
        from PySide6.QtPrintSupport import QPrinter, QPrinterInfo
    except ImportError:   # iOS: no printers Qt knows of
        return None
    key = (name, s.paper, orient)
    if key not in _margin_cache:
        info = QPrinterInfo.printerInfo(name) if name else QPrinterInfo.defaultPrinter()
        if info.isNull():
            return None
        printer = QPrinter(info, QPrinter.PrinterMode.HighResolution)
        printer.setPageLayout(page_layout(s, orient))
        layout = printer.pageLayout()
        layout.setUnits(QPageLayout.Unit.Inch)
        m, full = layout.minimumMargins(), layout.fullRect(QPageLayout.Unit.Inch)
        _margin_cache[key] = (info.description() or info.printerName(),
                              (m.left(), m.top(), m.right(), m.bottom()), (full.width(), full.height()))
    return _margin_cache[key]


def forget_printer_margins():
    _margin_cache.clear()


def page_layout(s, orient):
    o = QPageLayout.Orientation.Landscape if orient == "landscape" else QPageLayout.Orientation.Portrait
    return QPageLayout(QPageSize(PAPER_IDS[s.paper]), o, QMarginsF(0, 0, 0, 0))


def run(j, device, progress=None, cancelled=lambda: False):
    """Draw every page of the job onto a QPdfWriter or QPrinter (already set up). True when finished.
    A printer gets the job only once every page is drawn (see _print), so cancelling never prints anything."""
    if hasattr(j, "run"):   # the print queue (printqueue.Queue): several jobs, each with its own paper
        return j.run(device, progress, cancelled)
    if QPrinter is not None and isinstance(device, QPrinter):
        return _print(j, device, progress, cancelled)
    return _draw(j, device, progress, cancelled)


def _record(j, done, progress, cancelled):
    """Every page of a job drawn as a QPicture (a print draws first and sends after: see _print); None if cancelled.
    done: how many pages of a larger run came before, for progress."""
    g, pages = j.geometry, []
    for i in range(j.count):
        if cancelled():
            return None
        if progress:
            progress(done + i)
        pic = QPicture()
        p = QPainter(pic)
        try:
            j.draw(QtCanvas(p, g.W, g.H), i)
        finally:
            p.end()
        pages.append(pic)
    return pages


def _play(p, printer, g, pic):
    """A recorded page onto the printer's page."""
    p.save()
    _page_window(p, g)
    # a picture plays back scaled from the resolution it was recorded at to the printer's: undo that, so it lands
    # where the page's own coordinates say
    p.scale(pic.logicalDpiX() / printer.logicalDpiX(), pic.logicalDpiY() / printer.logicalDpiY())
    p.drawPicture(0, 0, pic)
    p.restore()


def print_parts(parts, printer, progress=None, cancelled=lambda: False):
    """The print queue onto a printer: every page of every job drawn first, then each job sent as its own print
    job, with its own paper, orientation and double-sided printing. parts: [(job, settings)]."""
    recorded, done = [], 0
    for j, _s in parts:
        pages = _record(j, done, progress, cancelled)
        if pages is None:
            return False
        recorded.append(pages)
        done += j.count
    if cancelled():
        return False
    if progress:
        progress(done)   # every page drawn: now they go to the printer
    name = printer.docName()
    for (j, s), pages in zip(parts, recorded):
        printer.setPageLayout(page_layout(s, j.orient))
        printer.setDocName(f"{name} - {j.name}" if name else j.name)
        printer.setDuplex(QPrinter.DuplexMode.DuplexShortSide if j.duplex else
                          QPrinter.DuplexMode.DuplexLongSide if j.backs else QPrinter.DuplexMode.DuplexNone)
        p = QPainter()
        if not p.begin(printer):
            return False
        try:
            for i, pic in enumerate(pages):
                if i and not printer.newPage():
                    return False
                _play(p, printer, j.geometry, pic)
        finally:
            p.end()
    return True


def draw_parts(parts, device, progress=None, cancelled=lambda: False):
    """The print queue as one PDF (a QPdfWriter), each page with its own job's paper and orientation."""
    if not parts:
        return False
    device.setPageLayout(page_layout(parts[0][1], parts[0][0].orient))
    p = QPainter()
    if not p.begin(device):
        return False
    try:
        n = 0
        for j, s in parts:
            g = j.geometry
            for i in range(j.count):
                if cancelled():
                    return False
                if n:
                    if i == 0:   # the next job's paper, from this page on
                        device.setPageLayout(page_layout(s, j.orient))
                    if not device.newPage():
                        return False
                if progress:
                    progress(n)
                p.save()
                p.setViewport(0, 0, device.width(), device.height())   # the painter keeps the first page's size
                _page_window(p, g)
                j.draw(QtCanvas(p, g.W, g.H), i)
                p.restore()
                n += 1
        return True
    finally:
        p.end()


def _page_window(p, g):
    """Page pixels at the settings' dpi onto the device's whole page."""
    p.setWindow(0, 0, g.W, g.H)
    vp = p.viewport()
    sc = min(vp.width() / g.W, vp.height() / g.H)
    w, h = round(g.W * sc), round(g.H * sc)
    p.setViewport(vp.x() + (vp.width() - w) // 2, vp.y() + (vp.height() - h) // 2, w, h)


def _print(j, printer, progress, cancelled):
    """Print a job: every page is drawn first (recorded as a QPicture), and only then is the printer started
    and the pages played onto it. Not every printer system can call a job off once it's started (Qt can't on
    Linux), so a cancel while drawing leaves nothing sent; once sending starts it's quick and isn't stopped."""
    pages = _record(j, 0, progress, cancelled)
    if pages is None or cancelled():
        return False
    if progress:
        progress(j.count)   # every page drawn: now they go to the printer
    p = QPainter()
    if not p.begin(printer):
        return False
    try:
        for i, pic in enumerate(pages):
            if i and not printer.newPage():
                return False
            _play(p, printer, j.geometry, pic)
        return True
    finally:
        p.end()


def _draw(j, device, progress=None, cancelled=lambda: False):
    """Draw every page of the job straight onto a PDF (a QPdfWriter). cancelled() is asked before each page:
    when it says so, False is returned and the half-written PDF is left for the caller to delete."""
    p = QPainter()
    if not p.begin(device):
        return False
    try:
        g = j.geometry
        for i in range(j.count):
            if cancelled():
                return False
            if i and not device.newPage():
                return False
            if progress:
                progress(i)
            p.save()
            _page_window(p, g)
            j.draw(QtCanvas(p, g.W, g.H), i)
            p.restore()
        return True
    finally:
        p.end()


def _shown(state):
    """The settings and page the preview shows, with a class set's copy (its designs and name) when it shows one;
    and what to add to the file name for it ("-copy2")."""
    s, v = state.settings, view(state)
    c = shown_copy(state)
    if c is not None:
        s = c[0]
    spec = v.pages[v.index] if v.pages and v.kind != "fold" else single_page(s, state.photo)
    if c is not None and not v.pages and c[1]:
        spec = replace(spec, filled_name=c[1])
    return s, v, spec, (f"-copy{c[2] + 1}" if c is not None and c[2] else "")


def _shown_name(state):
    c = shown_copy(state)
    return c[1] if c is not None else ""


def svg(state):
    """The page shown as SVG (a poster: the whole poster), and the file name to suggest."""
    s, v, spec, more = _shown(state)
    if v.kind in ("fold", "testpage"):
        raise ValueError("fold-and-staple sides and the test page don't save as SVG")
    suffix = "-poster" if v.kind == "poster" else f"-page{v.index + 1}" if v.pages else ""
    return output.svg_text(s, spec), base_name(state) + more + suffix


def png(state):
    """The page shown, at full resolution, and the file name to suggest."""
    s, v, spec, more = _shown(state)
    if v.kind == "testpage":
        j = job(state)
        return output_image(j, 0), j.name
    if v.kind == "fold":   # the side shown, of the copy shown (its designs)
        names = [c_name] if (c_name := _shown_name(state)) else []
        return output_image(job(replace(state, settings=s, class_set=None), names=names), v.index), base_name(state) + more
    return output.render_image(s, spec), base_name(state) + more   # 2.x's PNG name, whichever page is shown


def output_image(j, i):
    from PySide6.QtGui import QColor, QImage
    g = j.geometry
    img = QImage(g.W, g.H, QImage.Format.Format_RGB32)
    img.fill(QColor("#fff"))
    img.setDotsPerMeterX(round(g.dpi / 0.0254))
    img.setDotsPerMeterY(round(g.dpi / 0.0254))
    p = QPainter(img)
    j.draw(QtCanvas(p, g.W, g.H), i)
    p.end()
    return img
