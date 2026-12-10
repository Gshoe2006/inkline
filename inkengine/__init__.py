"""Inkline's drawing engine in plain Python and Qt (no HTML or JavaScript): every pattern, puzzle, photo style and
output format the app has, usable without the app's window. What's in it:

- noise.py     smooth value noise (contours, flow lines), matching index.html's makeNoise
- rng.py       mulberry32, the same seeded generator as index.html, so a seed draws the same design
- shapes.py    outlines and details for dot-to-dots and shaped mazes
- canvas.py    one drawing API with two back ends: QPainter (screen, PNG, PDF, printer) and SVG
- page.py      paper sizes, settings and page layout (title, name line, page number, border)
- patterns/    the generators ported so far: maze.py, mandala.py, truchet.py (woven tiles),
               contour.py, flow.py, dots.py (dot-to-dot), sudoku.py,
               words.py (word search), nonogram.py, name.py (name pages)
- book.py      booklets and photo books: covers, pages, answer pages, fold-and-staple sheets
- photo.py     photos to black & white: dithers, line drawing, halftone, engraving, stippling, nonograms
- cbn.py       colour by number, for photos and patterns
- testpage.py  the printer test page
- poster.py    posters: one design across several sheets, with trim marks and labels
- output.py    write a page as PNG, PDF or SVG, a booklet or poster as PDF
"""

__all__ = ["rng", "canvas", "page", "output", "__version__"]

# Inkengine's own version, apart from Inkline's (VERSION). Bump it in the pull request that changes the engine:
#   major  the same settings and seed draw a different page (a saved project, template or class set would come
#          out differently), or something that uses the engine has to change how it calls it
#   minor  something new (a pattern, an option, a language, an output format) with old pages drawn as before
#   patch  a fix or speed-up that leaves every page as it was
# The "puzzle engine" setting (1 or 2, page.Settings) is separate: it picks how kakuro puzzles are made, and old
# saves keep engine 1. CHANGELOG.md names the Inkengine version a release ships.
__version__ = "3.0.0"
