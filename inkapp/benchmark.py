"""How long things take: `inkline.py --benchmark [OUT.json] [--runs N] [--dpi D] [--patterns a,b] [--no-startup] [--bulk]`.

No window is shown. It times:

  start-up   importing PySide6's widgets, importing inkengine and inkapp.window, building the window (offscreen),
             each in a fresh Python process, as a real start would be
  patterns   every pattern drawn as one US Letter page (default settings, a fixed seed, complexity 5), rasterised
             and saved as PNG in memory; and the same page written as a vector PDF
  photos     a few photo styles on a made-up 2000 x 1500 picture (a gradient with noise), uncached each run
  booklet    a 30-page booklet of one fast pattern, as a PDF

With --bulk (or --only-bulk) it also times the big jobs a teacher makes (docs/performance.md, "Bulk work"):

  class set  30 copies, each its own design, of each puzzle at complexity 5 and 10, as one PDF (the Print and
             Save PDF path, inkapp/jobs.py); the same pages drawn on a canvas that paints nothing (the Python:
             making each puzzle and laying it out); and the preview of one copy
  booklets   40 pages at complexity 10 with answer pages, mixed puzzles and all sudoku, as PDF and unpainted
  packs      a worksheet pack (inkengine/pack.py) for each age, as PDF and unpainted
  split      contour and spot pages: their Python (unpainted), and the rest (Qt painting and the PNG), worked out
             as the whole page's time less the Python's

--engine 1 makes the puzzles with puzzle engine 1 (projects saved before 7.0), to compare with today's; set
INKLINE_NO_FAST=1 to time without the Rust module (inkengine/fast.py). Each item is the median of N runs (3 by default),
in seconds. It prints a table, slowest first, and with OUT.json
also writes the numbers and what machine they came from. docs/performance.md says what the numbers mean.
"""

import argparse
import json
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = 20261117
PHOTO_STYLES = ["fs", "atkinson", "halftone", "engrave", "stipple", "line", "cbn"]
BOOKLET_GEN = "sudoku"   # fast, and every page different
BOOKLET_PAGES = 30
BULK_GENS = ["sudoku", "kakuro", "nonogram", "logic", "crossword", "words", "maze"]   # crossword: its built-in theme
BULK_COMPLEXITIES = (5, 10)
BULK_COPIES = 30
BULK_BOOK_PAGES = 40
BULK_AGES = ("4-6", "7-9", "10+")
BULK_SPLIT = ["contour", "spot"]
ENGINE = None   # the puzzle engine (inkengine/engine.py) the designs are made with: None for today's; --engine 1 times
                # puzzles as projects saved before 7.0 make them


def _settings(**kw):
    """Settings for a timed item, made by the puzzle engine chosen (ENGINE)."""
    from inkengine.page import Settings
    return Settings(**kw, **({"engine": ENGINE} if ENGINE else {}))

# One fresh interpreter per run: imports are only slow the first time in a process.
_STARTUP = r"""
import os, sys, time
sys.path.insert(0, sys.argv[1])
t = time.perf_counter()
from PySide6.QtWidgets import QApplication
t1 = time.perf_counter()
import inkengine.page, inkengine.output, inkengine.patterns
import inkapp.window
t2 = time.perf_counter()
app = QApplication([])
from inkapp import gcguard, theme
gcguard.install(app)   # as inkline.py does: collected on this thread, and finished workers' targets freed here
theme.apply(app, dark=False)
win = inkapp.window.Window("benchmark", remember=False)
app.processEvents()
t3 = time.perf_counter()
print("BENCH", t1 - t, t2 - t1, t3 - t2, flush=True)
# Let the first preview (drawn on a worker thread) finish and close the window before exiting: Python stopping a
# thread in the middle of Qt's drawing at exit aborts the process ("terminate called without an active exception",
# a busy CI runner, December 2026). Not timed.
end = time.monotonic() + 120
while time.monotonic() < end and not (win.preview_settled and (win.keeper is None or win.keeper.idle)):
    app.processEvents()
    time.sleep(0.01)
win.close()
app.processEvents()
"""
STARTUP_ITEMS = ["import PySide6.QtWidgets", "import inkengine + inkapp.window", "build the window"]


def median_time(fn, runs):
    """fn timed `runs` times: (median, every run), in seconds."""
    from inkengine.rng import forget_remembered
    times = []
    for _ in range(max(1, runs)):
        forget_remembered()   # each run makes its puzzles afresh, as the first time does
        t = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t)
    return statistics.median(times), times


def startup_times(runs):
    """{item: [seconds per run]} for the three start-up pieces, each run in a fresh process."""
    out = {k: [] for k in STARTUP_ITEMS}
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    with tempfile.TemporaryDirectory() as cfg:
        env["INKLINE_CONFIG_DIR"] = cfg   # never the person's own settings
        for _ in range(max(1, runs)):
            r = subprocess.run([sys.executable, "-c", _STARTUP, HERE], env=env, capture_output=True, text=True,
                               timeout=300)
            line = next((ln for ln in r.stdout.splitlines() if ln.startswith("BENCH ")), None)
            if r.returncode or line is None:
                raise RuntimeError(f"start-up run failed: {r.stderr.strip()[-500:]}")
            for k, v in zip(STARTUP_ITEMS, line.split()[1:]):
                out[k].append(float(v))
    return out


def made_up_photo(w=2000, h=1500, seed=SEED):
    """A made-up photo: a diagonal gradient, a soft circle and noise, so every style has something to do."""
    import numpy as np
    from PySide6.QtGui import QImage
    from inkengine import photo
    from inkengine.qt import ensure_app
    ensure_app()
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    v = 255 * (x / w * 0.6 + y / h * 0.4)
    v -= 90 * np.exp(-(((x - w * 0.6) / (w * 0.2)) ** 2 + ((y - h * 0.45) / (h * 0.25)) ** 2))
    v += rng.normal(0, 18, (h, w))
    g = np.clip(v, 0, 255).astype(np.uint8)
    argb = np.empty((h, w, 4), np.uint8)   # QImage ARGB32 is B, G, R, A in memory on little-endian machines
    argb[..., 0] = g
    argb[..., 1] = np.clip(g.astype(np.int16) + 20, 0, 255)
    argb[..., 2] = np.clip(g.astype(np.int16) - 20, 0, 255)
    argb[..., 3] = 255
    img = QImage(argb.data, w, h, w * 4, QImage.Format.Format_ARGB32).copy()   # copy: own the pixels
    return photo.Photo(img, name="benchmark")


def _png_bytes(img):
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice
    data = QByteArray()
    buf = QBuffer(data)
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    from inkengine.output import save_png
    if not save_png(img, buf):   # as Inkline saves a page (greyscale when it's all grey)
        raise RuntimeError("couldn't encode PNG")
    buf.close()
    return data.size()


_NULL_CANVAS = []


def null_canvas(w, h):
    """A canvas that keeps paths and state as any other does but paints nothing: a page drawn on it times the
    Python (making the puzzle, laying it out, measuring text) without Qt's painting or a file."""
    if not _NULL_CANVAS:
        from inkengine.canvas import Canvas

        class NullCanvas(Canvas):
            def _nothing(self, *_a, **_k):
                pass
            stroke = fill = fill_rect = stroke_rect = fill_text = stroke_text = clip = _nothing
            translate = transform = draw_image = _nothing
        _NULL_CANVAS.append(NullCanvas)
    return _NULL_CANVAS[0](w, h)


def job_pdf(j, s, path):
    """A job (inkapp/jobs.py) written as one PDF, as Save PDF writes it."""
    from PySide6.QtGui import QPdfWriter
    from inkapp import jobs
    dev = QPdfWriter(path)
    dev.setPageLayout(jobs.page_layout(s, j.orient))
    dev.setResolution(j.geometry.dpi)
    dev.setCreator("Inkline")
    if not jobs.run(j, dev):
        raise RuntimeError(f"couldn't write {path}")


def job_unpainted(j):
    """Every page of a job drawn on a canvas that paints nothing."""
    g = j.geometry
    for i in range(j.count):
        j.draw(null_canvas(g.W, g.H), i)


def bulk_jobs(dpi=300, gens=None, complexities=BULK_COMPLEXITIES, copies=BULK_COPIES, book_pages=BULK_BOOK_PAGES,
              ages=BULK_AGES):
    """[(name, group, settings, job, state)] for --bulk: class sets, booklets and worksheet packs as Print and Save
    PDF make them. state is a class set's state showing one of its copies (for the preview), else None."""
    from inkapp import jobs
    from inkapp.classset import ClassSet
    from inkapp.state import State
    from inkengine import pack
    from inkengine.page import Settings
    out = []
    for gen in (BULK_GENS if gens is None else gens):
        for c in complexities:
            s = _settings(gen=gen, seed=SEED, complexity=c, paper="letter", dpi=dpi)
            shown = State(s, class_set=ClassSet(count=copies, vary=True), copy=copies // 4)
            out.append((f"class set: {copies} {gen} c{c}", "classset", s, jobs.job(State(s), copies=copies, vary=True),
                        shown))
    if book_pages:
        mixed = [{"gen": BULK_GENS[i % len(BULK_GENS)], "seed": (SEED + i * 7919) & 0xFFFFFFFF, "complexity": 10}
                 for i in range(book_pages)]
        for name, s in ((f"booklet: {book_pages} mixed puzzles c10 + answers",
                         _settings(gen=BULK_GENS[0], seed=SEED, complexity=10, paper="letter", dpi=dpi, booklet=True,
                                  pages=book_pages, page_list=mixed, key=True)),
                        (f"booklet: {book_pages} sudoku c10 + answers",
                         _settings(gen="sudoku", seed=SEED, complexity=10, paper="letter", dpi=dpi, booklet=True,
                                  pages=book_pages, key=True))):
            out.append((name, "bulkbook", s, jobs.job(State(s)), None))
    for age in ages:
        base = _settings(age=age, seed=SEED, paper="letter", dpi=dpi)
        s = Settings.from_dict({**base.to_dict(), **pack.week(base, [SEED + k for k in range(5)])})
        out.append((f"pack: ages {age}", "pack", s, jobs.job(State(s)), None))
    return out


def run_bulk(add, tmp, runs=3, dpi=300, gens=None, complexities=BULK_COMPLEXITIES, copies=BULK_COPIES,
             book_pages=BULK_BOOK_PAGES, ages=BULK_AGES, split=BULK_SPLIT):
    """Time the --bulk items, each passed to add(name, group, median, runs); tmp is a folder for the PDFs."""
    from inkapp.render import render_view
    from inkengine import output
    from inkengine.page import draw_page, geometry, single_page
    path = os.path.join(tmp, "bulk.pdf")
    for name, group, s, j, shown in bulk_jobs(dpi, gens, complexities, copies, book_pages, ages):
        med, times = median_time(lambda: job_pdf(j, s, path), runs)
        add(f"{name} (PDF)", group, med, times)
        med, times = median_time(lambda: job_unpainted(j), runs)
        add(f"{name}, unpainted", group, med, times)
        if shown is not None:
            med, times = median_time(lambda: render_view(shown), runs)
            add(f"{name}, preview of one copy", group, med, times)
    for gen in split:
        s = _settings(gen=gen, seed=SEED, complexity=5, paper="letter", dpi=dpi)
        g = geometry(s)
        whole, wt = median_time(lambda: _png_bytes(output.render_image(s)), runs)
        py, pt = median_time(lambda: draw_page(null_canvas(g.W, g.H), g, single_page(s), s), runs)
        add(f"split: {gen}, Python (unpainted)", "split", py, pt)
        add(f"split: {gen}, Qt painting + PNG (page less Python)", "split", max(0.0, whole - py),
            [max(0.0, a - b) for a, b in zip(wt, pt)])


def run(runs=3, dpi=300, patterns=None, photo_styles=None, booklet_pages=BOOKLET_PAGES, startup=True, pdf=True,
        log=print, bulk=False, bulk_options=None):
    """Time everything; returns {"machine": {...}, "settings": {...}, "results": [{name, group, seconds, runs}]}.
    patterns None means every pattern; photo_styles None means PHOTO_STYLES ([] for none); booklet_pages 0 skips it.
    bulk adds the --bulk items (run_bulk, given bulk_options as keyword arguments)."""
    from inkengine import output, photo
    from PySide6.QtGui import QImage
    from inkengine.page import Settings, geometry, single_page
    from inkengine.patterns import GENERATORS
    from inkengine.qt import ensure_app
    ensure_app()
    results = []

    def add(name, group, med, times):
        results.append({"name": name, "group": group, "seconds": round(med, 4), "runs": [round(t, 4) for t in times]})
        log(f"  {med:8.3f} s  {name}")

    if startup:
        if getattr(sys, "frozen", False):
            log("start-up: skipped (a packaged copy can't start a plain Python)")
        else:
            for k, times in startup_times(runs).items():
                add(k, "startup", statistics.median(times), times)

    with tempfile.TemporaryDirectory(prefix="inkline-bench-") as tmp:
        if patterns is None or patterns:   # the floor under every page: a blank sheet, filled and saved as PNG
            g = geometry(Settings(paper="letter", dpi=dpi))

            def blank():
                img = QImage(g.W, g.H, QImage.Format.Format_RGB32)
                img.fill(0xFFFFFF)
                _png_bytes(img)
            med, times = median_time(blank, runs)
            add("page: blank sheet (fill + PNG only)", "pattern", med, times)
        for gen in (patterns if patterns is not None else list(GENERATORS)):
            s = _settings(gen=gen, seed=SEED, complexity=5, paper="letter", dpi=dpi)
            med, times = median_time(lambda: _png_bytes(output.render_image(s)), runs)
            add(f"page: {gen}", "pattern", med, times)
            if pdf:
                path = os.path.join(tmp, f"{gen}.pdf")
                med, times = median_time(lambda: output.write_pdf(path, s), runs)
                add(f"pdf: {gen}", "pdf", med, times)

        styles = PHOTO_STYLES if photo_styles is None else photo_styles
        if styles:
            pic = made_up_photo()
            for style in styles:
                s = Settings(mode="convert", style=style, paper="letter", dpi=dpi)

                def once():
                    photo.clear_cache()   # the real conversion every time, not the cached one
                    _png_bytes(output.render_image(s, single_page(s, pic)))
                med, times = median_time(once, runs)
                add(f"photo: {style}", "photo", med, times)
            photo.clear_cache()

        if booklet_pages:
            s = _settings(gen=BOOKLET_GEN, seed=SEED, complexity=5, paper="letter", dpi=dpi, pages=booklet_pages)
            path = os.path.join(tmp, "booklet.pdf")
            med, times = median_time(lambda: output.write_book_pdf(path, s), runs)
            add(f"booklet: {booklet_pages} pages of {BOOKLET_GEN} (PDF)", "booklet", med, times)
        if bulk:
            run_bulk(add, tmp, runs, dpi, **(bulk_options or {}))
    return {"machine": machine(), "settings": {"runs": runs, "dpi": dpi, "seed": SEED, "complexity": 5,
                                               "paper": "letter", "bulk": bool(bulk)}, "results": results}


def machine():
    import numpy
    import PySide6
    from PySide6.QtCore import qVersion
    try:
        with open(os.path.join(HERE, "VERSION"), encoding="utf-8") as f:
            version = f.read().strip()
    except OSError:
        version = "dev"
    from inkengine import __version__ as inkengine_version, engine, fast
    from inkengine.patterns import contour
    return {"inkline": version, "inkengine": inkengine_version, "platform": platform.platform(), "system": platform.system(),
            "machine": platform.machine(), "processor": platform.processor(), "python": platform.python_version(),
            "pyside6": PySide6.__version__, "qt": qVersion(), "numpy": numpy.__version__, "cpu_count": os.cpu_count(),
            "inkline_fast": getattr(contour, "inkline_fast", None) is not None,
            "inkline_fast_puzzles": fast.fn("kakuro_make") is not None, "puzzle_engine": ENGINE or engine.CURRENT}


def table(report):
    """The results as a plain-text table, slowest first."""
    rows = sorted(report["results"], key=lambda r: -r["seconds"])
    width = max([len(r["name"]) for r in rows] + [4])
    lines = [f"{'item':<{width}}  {'median s':>9}  runs", "-" * (width + 24)]
    lines += [f"{r['name']:<{width}}  {r['seconds']:9.3f}  {' '.join(f'{t:.3f}' for t in r['runs'])}" for r in rows]
    total = sum(r["seconds"] for r in rows)
    lines.append("-" * (width + 24))
    lines.append(f"{'total of medians':<{width}}  {total:9.3f}")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="inkline.py --benchmark", description="Time start-up, every pattern and photos.")
    ap.add_argument("out", nargs="?", help="write the results as JSON here")
    ap.add_argument("--runs", type=int, default=3, help="runs per item; the median is reported (default 3)")
    ap.add_argument("--dpi", type=int, default=300, help="page resolution (default 300)")
    ap.add_argument("--patterns", help="comma-separated patterns to time (default: all)")
    ap.add_argument("--no-startup", action="store_true", help="skip the start-up timings")
    ap.add_argument("--bulk", action="store_true", help="also time class sets, 40-page booklets and worksheet packs")
    ap.add_argument("--only-bulk", action="store_true", help="time only the --bulk items")
    ap.add_argument("--engine", type=int, choices=(1, 2), help="the puzzle engine to make puzzles with (default: today's)")
    a = ap.parse_args(argv)
    global ENGINE
    ENGINE = a.engine
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pats = [p.strip() for p in a.patterns.split(",") if p.strip()] if a.patterns else None
    from inkengine.patterns import GENERATORS
    bad = [p for p in pats or [] if p not in GENERATORS]
    if bad:
        ap.error(f"unknown pattern(s): {', '.join(bad)}")
    m = machine()
    print(f"Inkline {m['inkline']} (Inkengine {m.get('inkengine', '?')}) benchmark: {m['platform']}, {m['cpu_count']} CPUs, Python {m['python']}, "
          f"Qt {m['qt']}, inkline_fast {'on' if m['inkline_fast'] else 'off'}, puzzle engine {m['puzzle_engine']}; "
          f"median of {a.runs} run(s) at {a.dpi} dpi"
          f"{', with the bulk jobs' if a.bulk or a.only_bulk else ''}")
    if a.only_bulk:
        report = run(runs=a.runs, dpi=a.dpi, patterns=[], photo_styles=[], booklet_pages=0, startup=False, bulk=True)
    else:
        report = run(runs=a.runs, dpi=a.dpi, patterns=pats, startup=not a.no_startup, bulk=a.bulk)
    print()
    print(table(report))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=1)
        print(f"\nwrote {a.out}")
    return 0
