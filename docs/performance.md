# Performance

How long Inkline takes to start, draw a page and convert a photo, how to measure it, and what a trial with Rust
showed. Written for deciding what 8.0 should do about speed.

## Run the benchmark

```sh
python3 inkline.py --benchmark                      # prints a table, slowest first
python3 inkline.py --benchmark out.json --runs 5    # also writes the numbers and the machine's details as JSON
python3 inkline.py --benchmark --patterns contour,maze --no-startup --dpi 150
python3 inkline.py --benchmark --bulk               # also class sets, 40-page booklets and worksheet packs
python3 inkline.py --benchmark --only-bulk          # only those (about 1-2 minutes at --runs 3)
python3 inkline.py --benchmark --only-bulk --engine 1   # puzzles made as projects saved before 7.0 make them
INKLINE_NO_FAST=1 python3 inkline.py --benchmark    # without the Rust module, even if it's installed
```

No window is shown. It times:

- **start-up:** importing PySide6's widgets, importing `inkengine` and `inkapp.window`, and building the window
  (offscreen). Each run starts a fresh Python, because imports are only slow the first time.
- **page: _pattern_:** every pattern as one US Letter page at 300 dpi (default settings, a fixed seed, complexity 5),
  drawn onto an image and saved as PNG in memory. This is what a PNG save costs.
- **page: blank sheet:** filling a blank Letter page and saving it as PNG. Every page above includes this cost, so a
  pattern's own drawing is its time minus this one.
- **pdf: _pattern_:** the same page written as a vector PDF.
- **photo: _style_:** six photo styles on a made-up 2000 × 1500 picture (a gradient, a soft circle and noise), on a
  Letter page, with the conversion cache cleared each run.
- **booklet:** a 30-page sudoku booklet as one PDF.
- with `--bulk`, the big jobs in [Bulk work](#bulk-work) below: class sets, 40-page booklets, worksheet packs, and
  contour and spot split into their Python and their Qt time.

Each item is the median of `--runs` runs (3 by default), in seconds. Puzzles remembered from an earlier run are
forgotten before each run, so every run makes them afresh. The code is `inkapp/benchmark.py`.

## In CI

`.github/workflows/benchmark.yml` runs the benchmark on ubuntu-latest (x86-64), ubuntu-24.04-arm, windows-latest and
macos-15, by hand (Actions → Benchmark → Run workflow) and on every push to main that changes `inkengine/`. Each
machine's JSON is kept as an artifact `benchmark-<os>` for 30 days, and the run's summary page shows one table with
every machine side by side (`packaging/benchmark_summary.py`). Every run includes `--bulk`; the bulk items get a
second table of their own ("Bulk work"), left out of the first table's total.

Each machine builds the Rust module for itself and times Inkline with it, as every release package ships it (before
Inkengine 1.1 they timed it without, which showed atkinson at 2.3 s where people got 0.4 s). The `rust` job still times
one machine without and then with the module, to show what it's worth.

Android isn't timed in CI. To time it by hand: install the Android build on a phone, and with a stopwatch time
three times each from tapping the icon to the first preview, saving a contour page as PNG, and saving a photo in the
smooth dither style. Note the phone's model next to the numbers.

## Numbers from this container

These are 6.1's numbers, before the photo work below (which has its own table). Measured on the Linux container this work was done in: 4 CPUs (Intel Xeon, 2.10 GHz), Python 3.13, Qt 6.12.0,
numpy 2.5, offscreen Qt. A shared cloud machine: runs vary by about 10–15%. Median of 3 runs, seconds.

| item | seconds |
|---|---:|
| photo: stipple | 3.80 |
| photo: atkinson | 1.81 |
| photo: cbn | 1.80 |
| photo: engrave | 1.65 |
| photo: fs (smooth dither) | 1.40 |
| build the window | 1.02 |
| page: truchet | 0.75 |
| photo: halftone | 0.67 |
| page: contour | 0.64 |
| photo: line | 0.55 |
| page: spot | 0.44 |
| page: mandala | 0.39 |
| page: flow | 0.35 |
| page: maze | 0.29 |
| booklet: 30 pages of sudoku (PDF) | 0.29 |
| page: blank sheet (fill + PNG only) | 0.22 |
| other 20 patterns, each | 0.16–0.25 |
| import inkengine + inkapp.window | 0.20 |
| pdf: contour | 0.19 |
| pdf: spot | 0.13 |
| import PySide6.QtWidgets | 0.09 |
| pdf: every other pattern | under 0.06 |

What the numbers say:

- **Most pattern pages are fast, and most of their time is the PNG.** A blank page costs 0.22 s to fill and save;
  20 of the 25 patterns take 0.16–0.25 s in all, so their own drawing is a few hundredths of a second. PDFs are
  vector and take under 0.06 s for all but contour and spot.
- **The slowest pattern is slow in Qt, not in Python.** Truchet (0.75 s) spends 0.44 s in one `QPainter.drawPath`
  call. Spot (0.44 s) has about 0.2 s of its own, mostly numpy working out the regions to colour. Contour (0.64 s): 0.22 s PNG, about 0.14 s Qt drawing its lines,
  and about 0.2 s of Python (the noise grid, marching squares, and one canvas call per segment).
- **Photos were the slow part.** The two dithers spent about 1 s in one pixel-by-pixel Python loop. Stipple spent
  2.2 s in Qt filling its dots and 1 s in Python placing them; engrave 0.7 s in Qt and 1.5 s in Python. The next two
  sections say what changed.
- **Start-up** was about 1.3 s here: 0.1 s importing Qt, 0.2 s importing Inkline, 1 s building the window. It's
  now about 0.65 s; see Start-up below.

## Start-up

Profiled with cProfile and timers round each part of `Window(...)`, and `python -X importtime` for the imports.
Before (median of 5 fresh processes, offscreen, this container): import PySide6 0.09 s, import Inkline 0.23 s,
build the window 0.85 s. The window's 0.85 s was:

| part | seconds |
|---|---:|
| the stylesheet set a second time, once every widget existed (`set_touch` → `theme.apply`) | ~0.45 |
| the sidebar put into the central widget: Qt polishes its ~1,000 widgets against the stylesheet | ~0.11 |
| building the sidebar's controls (`Sidebar._build`, mostly Qt creating and polishing widgets) | ~0.13 |
| the central widget put into the window: the same polish, all over again | ~0.05 |
| `Sidebar.load()`, events waiting, everything else | ~0.10 |

The gallery's six pictures and the first preview were already drawn on worker threads; the window doesn't wait for
them. What changed:

- `theme.apply` does nothing when asked for the look the application already has (same style, palette and
  stylesheet; the desktop's style likewise). `main()` styles the application before building the window, and the
  window's touch set-up asked for the same look again: Qt then restyled every widget for nothing.
- The window sets its (empty) central widget first and fills it after, so the widgets are polished once, not twice.
- `inkapp/updater.py` imports `urllib` and `ssl` when it goes online, not at start-up (about 0.02 s).

After, same machine, median of 5: import PySide6 0.09 s, import Inkline 0.21 s, **build the window 0.33 s**
(0.79–0.99 s before, 0.28–0.39 s after): about 60% less, and the whole start about 1.2 s → 0.65 s. Showing the
window and its first paint takes about 0.06 s more either way. Screenshots of every rail page, in light, dark and
touch, are pixel-for-pixel the same before and after. `tests/test_startup.py` checks that building the window
restyles nothing and that the central widget goes in empty.

### Each pattern's options, built when first wanted

About half the window's widgets were the options of patterns not chosen (each combo box alone brings nine of Qt's own
widgets for its popup). Since 6.3 each pattern's own options (`PATTERN_PANELS` in `inkapp/sidebar.py`: 22 panels, from
the word search's words to the calendar's month and year) are built the first time that pattern is chosen, in their
place between Age and Complexity, with the settings as they are. Everything that reads a control by name still works:
reading one of a panel's attributes builds that panel first (`Sidebar.__getattr__`), `load()` fills in only what's
built, `sync()` builds and shows the chosen pattern's panel, and tests that walk every control call
`sidebar.build_all()`. `tests/test_lazy_panels.py` checks the table against what each panel makes.

The window starts with 658 widgets instead of 1,167 (a mandala, the first pattern, has no options of its own).
Building the window, median of 20 fresh processes each, run alternately with and without the change, offscreen, this
container: **0.41 s before (0.37–0.44), 0.27 s after (0.23–0.33)**, about 0.14 s less. Choosing a pattern for the
first time then builds its options once: 5–20 ms for most, 49 ms for the times-table speed test (all 22 together
about 0.2 s).

Most of Inkline's import time is numpy (0.05 s, used by the engine everywhere) and PySide6 binding its types.

## The Rust module

`rust/inkline_fast` is a small Rust module (PyO3, built with maturin) with the slowest loops of the photo styles,
one of contour's, and (from 7.0) the puzzle makers of puzzle engine 2:

| function | what it does | used by |
|---|---|---|
| `error_diffusion` | the Floyd–Steinberg and Atkinson dithers | photo: fs, atkinson |
| `stipple_sites` | which work pixels get a dot (error diffusion with a wobble) | photo: stipple |
| `engrave_band` | one engraving line's stretches (darkness per column, the wave) | photo: engrave |
| `gauss_blur` | separable Gaussian blur | photo: line, cbn |
| `despeckle` | clearing away black blobs too small to colour | photo: line |
| `chamfer` | the two passes of a region's distance map | photo: cbn, page: spot |
| `mode_filter` | one pass of the 3x3 majority vote that smooths region edges | photo: cbn |
| `cbn_channels` | the photo's red, green and blue after contrast and brightness | photo: cbn |
| `cbn_components` | regions of equal value, numbered in scan order | photo: cbn |
| `cbn_region_stats` | each region's value, area, sums, edge, depth and deepest cell | photo: cbn |
| `contour_level` | marching squares for one contour level | page: contour |
| `sudoku_count` | how many solutions a sudoku has, up to a limit (only the count matters) | sudoku (see Bulk work) |
| `kakuro_make` | a whole kakuro, puzzle engine 2 | kakuro (see Puzzle engine 2) |
| `sudoku_make` | a whole sudoku | sudoku |
| `nonogram_make`, `nonogram_solve` | a whole nonogram; the line solver | nonogram, photo: nono |
| `logic_search`, `logic_deduce` | a logic puzzle's answer and clues; the grid solver | logic |
| `maze_carve` | a maze's depth-first walk | maze |
| `mulberry32_draws` | the random numbers (for the tests) | |

`inkengine/photo.py`, `cbn.py` and the patterns use it when `import inkline_fast` works (`inkengine/fast.py`; set
`INKLINE_NO_FAST=1` to leave it out), and otherwise run the Python code. Each pattern asks for its functions by name,
so a module built before a function existed (an older Android build, say) still loads and the Python does the rest.
The output is identical, not just close (sudoku's counter only has to give the same count, and does; each puzzle
maker draws the same random numbers and makes the same puzzle: see Puzzle engine 2): the Rust does the same operations in the same order with
the same 32-bit rounding (and calls the same C library `sin` as Python's `math.sin`), so every dot, line, region and
pixel is the same, and so is every PNG, PDF and SVG. `tests/test_inkline_fast.py` compares both paths on several
seeds and sizes (odd sizes, one-pixel strips, holes in the picture, inverted tones): each function's numbers, every
drawing call of a whole photo page, and the dithered bytes (skipped when the module isn't installed). The
JavaScript-recording tests for contour and photos pass with it too.

It's an abi3 wheel (any CPython 3.9 or newer), so one wheel per processor serves every package. To build and try it:

```sh
python3 packaging/build_fast.py --install     # needs Rust (https://rustup.rs); fetches maturin if it isn't there
```

The benchmark's JSON says whether it was loaded (`inkline_fast: true`), and so does the self-test
(`inkline-fast.txt` in its folder).

### Stipple's dots in Qt

Stipple drew each row of dots as one filled path (one `<path>` per row keeps the SVG small), and Qt's raster painter
fills one long path of a few hundred circles about ten times slower than the same circles a few at a time: 2.2 s of
the page was `fillPath`. On the raster painter (PNG, the preview) `QtCanvas.fill` now splits a path made only of
whole circles into groups that share no pixel column and fills each group on its own. The pixels are exactly the
same (circles filled with the nonzero rule only interact where they overlap, and groups with a free pixel column
between them touch no common pixel), checked pixel for pixel by `tests/test_stipple_fill.py`; PDFs and SVGs still
get one vector path per row, as before. Stipple's dot centres are also worked out with numpy in one go (the same
32-bit hash, the same order of operations, so the same numbers). Both help with or without the Rust module.

Other ways were tried and left: drawing each dot with `drawEllipse` is as fast but shades the overlap of two dots'
edges differently (up to 64 levels on 0.5% of pixels); Engrave's `fillPath` (0.65 s for 486 long, thin polygons)
didn't get faster with `drawPolygon`, the odd-even rule or without the clip, and splitting its polygons would
change the antialiased pixels at the seams.

### Results

The benchmark's photo items on the same container (made-up 2000 × 1500 photo, Letter at 300 dpi, PNG; median of 5
runs, seconds; runs vary by about 10%):

| photo style | 6.1 | now, Python only | now, with Rust | faster than 6.1 |
|---|---:|---:|---:|---:|
| stipple | 3.34 | 1.41 | 0.97 | 3.4× |
| atkinson | 1.58 | 1.58 | 0.40 | 4.0× |
| fs (smooth dither) | 1.31 | 1.29 | 0.35 | 3.7× |
| cbn | 1.52 | 1.55 | 1.21 | 1.25× |
| engrave | 1.53 | 1.38 | 1.13 | 1.35× |
| line | 0.48 | 0.49 | 0.31 | 1.55× |
| halftone | 0.63 | 0.60 | 0.66 | (unchanged) |

Each loop on its own (Python, then Rust):

| loop | Python | Rust | faster |
|---|---:|---:|---:|
| the dither loop, 1125 × 1500 pixels, Floyd–Steinberg | 1.75 s | 0.018 s | ~95× |
| the dither loop, Atkinson | 2.31 s | 0.025 s | ~90× |
| stipple dot placement, 563 × 750 sites | 0.49 s | 0.008 s | ~60× |
| engraving: building the lines and the canvas calls (no painting) | 0.42 s | 0.12 s | 3.6× |
| despeckle, 1125 × 1500 | 0.58 s | 0.027 s | ~20× |
| Gaussian blur, 1125 × 1500 (numpy before) | 0.08 s | 0.012 s | 6.6× |
| chamfer distance map, 1125 × 1462 (numpy before) | 0.12 s | 0.05 s | 2.5× |
| contour drawing, no painting (noise, squares, canvas calls) | 0.087 s | 0.058 s | 1.5× |

What's left in each page is mostly Qt and PNG: about 0.2–0.3 s of every photo page is the PNG save; stipple has
0.2 s of Qt filling and 0.3 s of canvas calls (82,000 dots); engrave 0.65 s of Qt filling its lines and 0.25 s of
canvas calls; colour by number a dozen numpy passes over the regions (merging, region details, tracing borders),
each already vectorised. Halftone has no loop worth moving: it's one canvas call per dot and the PNG.

### Which packages ship it

The release (`.github/workflows/release.yml`) builds the module for each package's processor with
`packaging/build_fast.py`, which checks the wheel is abi3 and, on Linux, needs no newer glibc than the package
already does. Each package's self-test runs with `INKLINE_EXPECT_FAST=1`, which fails it unless the module loads
and gives the Python code's answer.

| package | Python | how it's built and installed |
|---|---|---|
| Windows installer and portable zip | 3.12 (setup-python) | wheel built on the runner, pip-installed, bundled by PyInstaller |
| macOS arm64 / Intel | 3.12 (setup-python) | wheel built natively on each runner, bundled by PyInstaller |
| macOS universal | 3.12 universal2 (python.org) | a universal2 wheel (`--target universal2-apple-darwin`) |
| .deb amd64 / arm64 | the system's (3.10+) | wheel unpacked into `/usr/lib/inkline/vendor` beside PySide6 (glibc 2.34 / 2.39 at most) |
| .rpm x86_64 / aarch64 | the system's (3.10+) | the same, built with Fedora's Rust (glibc 2.34 / 2.39 at most) |
| AppImage x86_64 / aarch64 | 3.12 (uv's standalone) | wheel pip-installed beside numpy |
| Snap amd64 / arm64 | core24's 3.12 | its own part: Rust from rustup, `cargo build`, the library put in the venv's site-packages |
| Flatpak | the freedesktop 26.08 SDK's | built offline with the SDK's Rust extension from the crates in Cargo.lock, listed in the manifest by `packaging/flatpak/cargo_sources.py` |
| Android APK / Play bundle (arm64-v8a, x86_64) | python-for-android's 3.14 | a local python-for-android recipe (`packaging/android/inkline_fast_recipe.py`): `cargo build --locked` for `aarch64-linux-android` or `x86_64-linux-android`, linked by the NDK's clang (API 28) against python-for-android's libpython3.14, put in site-packages as `inkline_fast.abi3.so` |

On Android the module travels inside `libpybundle.so` (python-for-android's tar of the Python files, unpacked on the
device) rather than in the APK's `lib/<abi>/`, so the recipe checks its 16 KB page alignment as it builds, and the
workflows check it again in the APK and the bundle (`check_16kb.py --bundled inkline_fast.abi3.so`). The emulator
self-test runs with `INKLINE_EXPECT_FAST=1` (`emulator-test.sh` leaves an `inkline-expect-fast` file beside
`inkline-selftest`, which main.py turns into the variable), and the workflow checks its `inkline-fast.txt` says
yes. Only the x86_64 build runs on the emulator; the arm64 one is built the same way, from the same crate, but is
proved to load only on a real phone.

Not shipped, and why:

- **The `.run` installer and the Arch package** run on the system's own Python and numpy, which differ from machine
  to machine, and they carry no compiled code at all (the .run works on any processor). They use the Python code:
  the same pages, slower photos. (An Arch user can still `pip install` the module from `rust/inkline_fast`.)
- **Running from source** uses it if it's installed (`packaging/build_fast.py --install`).

## Bulk work

One page of a puzzle is quick; what a teacher waits for is 30 of them. `--bulk` times the big jobs as Print and Save
PDF make them (`inkapp/jobs.py`), each item three ways where it makes sense:

- **class set: 30 _puzzle_ c5 / c10:** 30 copies, "each its own design", of sudoku, kakuro, nonogram, logic grid,
  crossword (its built-in theme), word search and maze, at complexity 5 and 10: as one PDF (`job(state, copies=30,
  vary=True)` written onto a `QPdfWriter`); **unpainted**, the same 30 pages drawn on a canvas that keeps paths and
  measures text but paints nothing (the Python: making each puzzle and laying it out); and the **preview of one
  copy** (`render_view` with a class set, showing copy 8).
- **booklet: 40 mixed puzzles c10 + answers / 40 sudoku c10 + answers:** a cover, 40 pages (the seven puzzles in
  turn, or all sudoku) and the answer pages, as PDF and unpainted.
- **pack: ages 4-6 / 7-9 / 10+:** a worksheet pack (`inkengine/pack.py`, the animals theme) as PDF and unpainted.
- **split: contour / spot:** the page's Python (unpainted) and the rest, Qt's painting and the PNG, worked out as the
  whole PNG page's time less the Python's.

The PDF's time less the unpainted time is Qt's painting and PDF writing.

### Where the time went

cProfile of each class set at complexity 10 (the summaries are kept with this work, not in the repository):

| job | Python (unpainted) | where |
|---|---:|---|
| 30 kakuro c10 | 5.8 s of 6.7 s | 99% in the uniqueness search (`_Puzzle.count_from`): 808 searches (27 a puzzle, as starters are added and taken back), 617,000 guesses, 6.9 million times working out a square's digits from its runs |
| 30 sudoku c10 | nearly all of 1.8 s | 93% in `count_solutions`: 1,592 searches, 196,000 guesses, each scanning all 81 cells for the one with fewest candidates |
| 30 logic c10 | 0.85 s of 1.0 s | 70% in `deduce` (2,210 calls, 2.3 million `Grid.get`); most of the rest measuring the clues' words to wrap them (a `QFont` made for each measure) |
| 30 maze c10 | 0.5 s of 1.0 s | the walk (`_carve`) and path building; the PDF's painting is the rest. In the preview, one `drawPath` of every wall takes 0.3-0.5 s |
| 30 nonogram c10 | 0.34 s of 0.49 s | the line solver that checks the clues give one picture |
| 30 crossword c10 | 0.28 s of 0.34 s | fitting the words (`layout`, `_fits`) |
| 30 word search c10 | 0.05 s of 0.36 s | Qt drawing the letters |

The 40-page mixed booklet (6.9 s) was mostly its kakuro and sudoku pages, made twice: once for the page and again for
the answer page. A pack of any age takes 0.05-0.15 s. Contour's Python is 0.07 s of its page and spot's 0.07-0.09 s
(with the Rust module): the rest, 0.6-0.7 s and 0.4-0.5 s, is Qt's painting and the PNG (0.22 s of PNG alone). PDF
writing itself (`newPage`, the file) is a few hundredths of a second per job. py-spy, sampling without
cProfile's overhead, put the same share in the searches (98% of kakuro's samples, 94% of sudoku's).

### What changed

Every change makes exactly the same puzzles: the same seed gives the same puzzle, and the random numbers drawn after
it are the same, so saved projects look as they did. `tests/test_puzzle_speed.py` checks digests of what the makers
gave in 6.5.0 over runs of seeds at every complexity (kakuro, sudoku with and without the Rust module, logic and
`deduce` on many clue lists).

- **Kakuro's search** keeps each run's possible digits up to date as squares are filled, so a square's digits are two
  masks ANDed instead of two cached lookups and a bit count, every time it's looked at. The search visits the same
  squares in the same order (it must: see below), counts the same guesses and finds the same fillings: about 3.5×
  faster.
- **Sudoku's solution counter** only has to give the count, so it's free to search however is quickest: it scans only
  the cells still empty and stops at a cell with one candidate (about 3× faster in Python), and with the Rust module
  `inkline_fast.sudoku_count` counts instead (about 40× faster than 6.5.0). `tests/test_inkline_fast.py` compares the
  two on about 1,000 grids (puzzles as they're made, emptied ones with many answers, clashing givens, none possible).
- **Logic's `deduce`** applies the same rules in the same order to the grid's lists directly (no `Grid.get`/`set`
  per box, no lists of lines built each pass): about 2.5× faster.
- **A puzzle made again is remembered** (`rng.remembered` on `make_kakuro`, `make_sudoku` and logic's
  `make_puzzle`): the last 64 are kept under the random function's state when they were made, so an answer page, or
  the preview drawn again after a change that doesn't touch the puzzle, gets a copy of the same puzzle and leaves the
  random function where making it would have. This halves booklets and class sets with answers. The benchmark forgets
  them before each run.

### Results

The same container, alternating 6.5.0 and now, while other work was running on it (load 5-10 on 4 CPUs): each
figure is the lower of two rounds' medians of 3, in seconds. Items nothing changed moved by up to ±30% between runs,
so read small differences as noise.

| item | 6.5.0 | now, Python only | now, with Rust | faster |
|---|---:|---:|---:|---:|
| class set: 30 kakuro c10 (PDF) | 6.71 | 1.60 | 1.69 | 4.0× |
| class set: 30 kakuro c10, unpainted | 5.79 | 1.51 | 1.71 | 3.4× |
| class set: 30 kakuro c5 (PDF) | 0.45 | 0.19 | 0.18 | 2.5× |
| class set: 30 sudoku c10 (PDF) | 1.83 | 0.62 | 0.08 | 22× |
| class set: 30 sudoku c10, unpainted | 2.03 | 0.52 | 0.05 | 40× |
| class set: 30 sudoku c5 (PDF) | 0.26 | 0.11 | 0.08 | 3.4× |
| class set: 30 logic c10 (PDF) | 1.00 | 0.57 | 0.47 | 2.1× |
| class set: 30 logic c10, unpainted | 0.85 | 0.46 | 0.36 | 2.4× |
| class set: 30 logic c5 (PDF) | 0.41 | 0.27 | 0.28 | 1.5× |
| class set: 30 maze c10 (PDF) | 0.97 | 0.86 | 0.70 | (unchanged) |
| class set: 30 nonogram c10 (PDF) | 0.49 | 0.45 | 0.42 | (unchanged) |
| class set: 30 word search c10 (PDF) | 0.36 | 0.32 | 0.29 | (unchanged) |
| class set: 30 crossword c10 (PDF) | 0.34 | 0.27 | 0.32 | (unchanged) |
| class set: maze c10, preview of one copy | 0.33 | 0.29 | 0.28 | (unchanged) |
| class set: any other, preview of one copy | 0.03-0.08 | 0.03-0.06 | 0.03-0.05 | |
| booklet: 40 mixed puzzles c10 + answers (PDF) | 6.90 | 1.68 | 1.60 | 4.3× |
| booklet: 40 sudoku c10 + answers (PDF) | 0.93 | 0.38 | 0.25 | 3.7× |
| pack: ages 4-6 / 7-9 / 10+ (PDF) | 0.05 / 0.07 / 0.14 | 0.05 / 0.09 / 0.14 | 0.06 / 0.07 / 0.10 | (unchanged) |
| split: contour, Python / Qt painting + PNG | 0.07 / 0.74 | 0.07 / 0.61 | 0.06 / 0.58 | (unchanged) |
| split: spot, Python / Qt painting + PNG | 0.07 / 0.47 | 0.08 / 0.40 | 0.09 / 0.36 | (unchanged) |

(Measured first under a heavier load, 6.5.0's 30 kakuros at complexity 10 took 10.9 s and the mixed booklet 10.2 s.)

### What was left, and why

- **Kakuro in Rust: not without changing every kakuro.** The search picks the open square with the fewest digits,
  and on a tie the first one in the order Python's `set` happens to hold them, an order that follows the set's hash
  table as squares are taken out and put back. Rust can't follow that order, and any other order finds other fillings
  first and counts guesses differently (a search gives up after 20,000), so other starters get printed: every saved
  kakuro would come out different. 7.0 did this, keeping the old way for old projects: see Puzzle engine 2 below.
- **Maze, nonogram, crossword and word search** take under 1 s for 30 copies at complexity 10, and much of that is
  Qt drawing lines and letters, which Rust wouldn't touch.
- **The maze preview at complexity 10** (0.3-0.5 s) is one `drawPath` of every wall: the outer wall is a polyline,
  so the walls don't take `QtCanvas.stroke`'s faster `drawLines` path. Drawing it in two parts would shade the
  antialiased pixels where walls meet the outer wall differently, and change the drawing calls the recordings check;
  left. A PDF isn't affected.
- **Measuring text** (`Canvas.measure_text` makes a `QFont` and `QFontMetricsF` for every word) is the rest of a logic
  grid's time and some of the word pages'; a cache of metrics per font would help, but it's shared drawing code
  that the text-wrapping work is changing, so it's left for after that.
- **Contour and spot** spend 0.07 s each in Python now; the rest is Qt's painting and the PNG.

## Puzzle engine 2

7.0 changes how kakuros are made, once, so that every puzzle search runs in a fixed, documented order, makes the same
puzzle in Rust and in Python, and stays the same across machines and Python versions from now on. Projects made
before keep the old way (versioning, below). The code is `inkengine/engine.py`, the makers in `inkengine/patterns/`,
and their Rust twins in `rust/inkline_fast/src/` (`kakuro.rs`, `sudoku.rs`, `nonogram.rs`, `logic.rs`, `maze.rs`,
`rng.rs`).

### What each puzzle's search depended on

Every generator was read for what could make a seed give a different puzzle on another machine or Python: iterating
a set or a dict, `hash()`, float formatting, maths that a platform could round differently, sorting with ties.

| puzzle | its order | engine 2 |
|---|---|---|
| kakuro | the uniqueness search fills the open square with the fewest digits left, and on a tie the first in the order a Python `set` holds the squares: that follows the set's hash table and the history of squares taken out and put back, so it's an accident of CPython | the first in reading order; the same layout, filling and way of choosing starters, so the clues stay and the starters change (for 5-18% of seeds at complexity 1-5 they come out the same, from 7 up none do) |
| sudoku | the fill takes the first cell in index order with fewest candidates; the counter only has to give a count | unchanged (the JavaScript recordings still pass); the whole maker in Rust |
| nonogram | the line solver's result is the same in any order (each line gives all it forces, and what's known only grows) | unchanged; the maker and the solver in Rust (photo nonograms use the solver too) |
| logic | clues sorted by a drawn number (a stable sort), the solver's rules in a fixed order | unchanged; the clue search and the solver in Rust |
| maze | the walk looks at neighbours left, right, up, down | unchanged; the walk in Rust. A shaped or word maze's outline is drawn by Qt (and a word in the fonts installed), so its cells can differ between machines; that's the picture, not a search, and the guide says so |
| crossword, word search | dicts in the order filled, choices sorted before a pick | unchanged, in Python: they're placements with a few tries, not searches, and quick |
| the others (cryptogram, word ladder, bingo, sound sort, ...) | sets only asked "is it in?", sorted before use | unchanged |

Nothing uses `hash()` or formats a float into a puzzle. The floats are draws (exact), products and sums compared with
constants, the same in IEEE doubles everywhere; Python's `round()` (half to even) is `round_ties_even` in Rust.
Word puzzles take accents off with Python's `unicodedata`, whose tables can change in a new Python for rare letters;
the themes' words don't use any.

### The random numbers

The Rust has the same generator, mulberry32 (`rng.rs`), rather than being handed draws from Python: a maker can't know
beforehand how many it will draw. The Python random function's state (`rng.state`) goes in, the Rust draws exactly the
numbers the Python would (the same 32-bit sums; a draw is the 32-bit result over 2³², exact in a double; a pick is
the same multiply and truncation), and the state it ends on comes back (`rng.set_state`), so the numbers drawn after
the puzzle are the same too. `mulberry32_draws` exists for the test that compares the two. A random function that
isn't mulberry32's (none in the app) always uses the Python.

### Versioning

- Settings, projects and templates have `engine`: 2 for 7.0. `Settings()` is engine 2, so a new design, the window's
  first design and the starter templates are; **New design** and **More designs…** move a design to engine 2.
- Anything saved without it (a 6.x project, template, or the remembered settings) reads as engine 1, and draws exactly
  the puzzles it did. Engine 1 is 6.6's code, kept in Python.
- A booklet, its answer pages, a sheet of several designs and a class set's copies all use the design's engine (it's
  one setting for the whole design, not a page's). A booklet built page by page keeps its engine when one page gets a
  new design, so its other pages don't change.
- A template keeps its engine when exported and imported (an old one imports as 1, for fidelity: it's the teacher's
  design as they saw it); an engine newer than this Inkline's is brought down to its newest. Presets never hold an
  engine (they don't hold the design number either), so applying one leaves it as it is.
- The project format stays 1: a 6.x Inkline opens a 7.0 project and draws it the same except its kakuros, made the
  6.x way. Refusing the whole file seemed worse.
- Rust functions are only ever added: the Python asks for each by name (`inkengine/fast.py`), so an older build of the
  module still loads.

### Results

The same container as above, `--bulk --patterns ... --no-startup`, median of 3, seconds, while other work was running
(load 5-6 on 4 CPUs, so items nothing changed moved by up to ±40%: read small differences as noise). "6.6" is the
release (its Rust module had only the sudoku counter); "engine 1" is this version with `--engine 1`, as an old
project draws.

| item | 6.6, Python | 6.6, Rust | now, Python | now, Rust | now, Rust, engine 1 |
|---|---:|---:|---:|---:|---:|
| class set: 30 kakuro c10 (PDF) | 1.58 | 1.64 | 1.67 | **0.17** | 1.45 |
| class set: 30 kakuro c10, unpainted | 1.89 | 1.28 | 1.38 | **0.060** | 1.41 |
| class set: 30 kakuro c5, unpainted | 0.20 | 0.19 | 0.16 | 0.011 | 0.13 |
| class set: 30 sudoku c10, unpainted | 0.52 | 0.065 | 0.71 | 0.032 | 0.014 |
| class set: 30 nonogram c10, unpainted | 0.32 | 0.22 | 0.35 | 0.032 | 0.015 |
| class set: 30 nonogram c10 (PDF) | 0.44 | 0.35 | 0.47 | 0.15 | 0.16 |
| class set: 30 logic c10, unpainted | 0.58 | 0.44 | 0.49 | 0.36 | 0.46 |
| class set: 30 maze c10, unpainted | 0.44 | 0.38 | 0.40 | 0.22 | 0.12 |
| class set: 30 crossword c10, unpainted | 0.27 | 0.28 | 0.22 | 0.36 | 0.21 |
| booklet: 40 mixed puzzles c10 + answers (PDF) | 2.14 | 1.85 | 1.17 | **0.74** | 1.26 |
| booklet: 40 mixed puzzles c10 + answers, unpainted | 1.50 | 1.28 | 1.18 | **0.37** | 0.63 |
| booklet: 40 sudoku c10 + answers, unpainted | 0.22 | 0.078 | 0.15 | 0.025 | 0.012 |
| page: kakuro (PNG) | 0.35 | 0.33 | 0.27 | 0.26 | 0.28 |
| page: sudoku / nonogram / logic / maze (PNG) | 0.26-0.45 | 0.34-0.52 | 0.26-0.42 | 0.21-0.49 | 0.19-0.33 |

Timed alone, without the page around it (`make_kakuro`, 30 seeds at complexity 10, best of 3): engine 1 1.54 s,
engine 2 in Python 1.21 s, engine 2 in Rust **0.055 s** (28× faster than engine 1); at complexity 5, 0.074, 0.064 and
0.003 s. Rust and Python made the same 300 puzzles over every complexity, 2.8 s in Python and 0.14 s in Rust.

What the numbers say:

- **Kakuro** was the one slow puzzle left; 30 of the hardest are now a few hundredths of a second of Python time and
  0.17 s as a PDF, the rest being Qt's painting. Without the module, engine 2 is a little quicker than engine 1.
- **Every other maker** in Rust leaves its class set mostly Qt: the puzzles themselves take a few hundredths of a
  second. Logic's time is measuring the clues' words to wrap them; crossword and word search weren't moved.
- **Single pages** don't change: a page is 0.2-0.5 s of drawing and PNG, of which the puzzle was already a small part.
- **The mixed booklet** with answers, 2.1 s in 6.6 (1.85 s with its module), is 0.74 s.

### Tests

`tests/test_puzzle_engine.py`: golden digests of engine 2 (kakuro at every complexity, nonograms, maze walks), checked
in Python and in Rust, and in another Python process with another hash seed; Rust against Python on many seeds at
every complexity for each maker (kakuro, sudoku, nonogram, logic in two languages), the nonogram solver on solvable,
unsolvable and contradictory clues with squares known to start, the logic solver on clue lists as made, cut short,
wrong and random, the maze walk in random shapes, and the random numbers themselves; the engine field in settings,
projects, templates and presets, New design, and that a booklet's pages, answers and a class set use one engine; and
a loose speed guard. `tests/test_puzzle_speed.py` still checks engine 1's kakuros and every sudoku and logic puzzle
against 6.5's digests, with and without Rust. Tests that need the module skip without it; `INKLINE_NO_FAST=1` runs
the rest on the Python alone.

## Recommendation for 8.0

- **Don't rewrite the engine in Rust.** Patterns are already fast in Python; where they're slow, the time is in Qt's
  painting and PNG encoding, which Rust in the engine wouldn't touch. A rewrite would also lose the line-for-line
  match with the recordings the tests check against.
- **Do move a few pixel loops to Rust, behind the same optional import.** Done for the dithers, stipple, engrave,
  line drawing and colour by number's blur and distances (above); each keeps its Python fallback and a test that
  both give the same output. What's left in the photo pages is mostly Qt painting and PNG encoding.
- **Look at Qt painting for engrave and truchet.** Stipple's 2.2 s of path filling is now 0.2 s (above); engrave's
  0.65 s and truchet's 0.44 s are still one `fillPath`/`drawPath` each.
- **Bulk work** (class sets, booklets with answers): the slow part was Python searches proving puzzles unique, now
  2-40× faster without changing a puzzle (Bulk work, above), and with puzzle engine 2 (7.0) every puzzle maker is in
  Rust as well, kakuro's included (Puzzle engine 2, above).
- **Shipping the module** is done for every package with its own Python, Android included (above).
- **Start-up**: profiled and roughly halved (Start-up, above), then each pattern's options built when first wanted
  (about 0.14 s less again). What's left is Qt polishing about 650 widgets.

## Inkengine 1.1: saving and drawing in Qt

Profiling 7.1.1 with the Rust module showed three costs left that were Qt's or the canvas's, not the patterns':

- **The PNG.** Most pages took longer to save than to draw (a mandala: 0.07 s to draw, 0.21 s to save). Every page
  Inkline draws is grey, so `output.save_png` saves one as an 8-bit greyscale PNG when `QImage.allGray()` says it
  is: the same pixels, about 40% faster to write and half the size. A picture with colour is saved as before. Saving
  a page from the window, `write_png`, the printer test page and the benchmark use it; so do photos embedded in an SVG.
- **One big stroke.** Qt's raster painter strokes one path of many separate pieces far slower than the same pieces a
  few at a time: truchet spent 0.39 s of its 0.41 s in one `drawPath`. `canvas._stroke_pieces` now strokes such a
  path eight commands at a time (whole pieces only, so every piece keeps its joins), for the raster painter (preview,
  PNG) and an opaque colour only: PDFs and SVGs keep the one path. Only antialiased edge pixels where two pieces
  meet change, by a shade (maze: 0.26% less ink, mostly 1-3 grey levels on wall edges; truchet 0.04%); mandala,
  contour, flow and spot draw exactly as before. It also makes a maze's preview about 4x faster.
- **The canvas's own Python.** `ctx.line_width` and the rest of the state were reached through `__getattr__` and
  `__setattr__`, which ran Python for every attribute the canvas set itself (a quarter of a million times for one
  engraving); they're plain properties now. A whole circle no longer works out its end point, and `lines_to(xs, ys)`
  adds a run of lines without a call per point (the engraving's outlines). Batching halftone's dots into one shape
  per row, as stipple does, made it slower (its dots touch, so the groups were large) and was left out.

Saving a Letter page as PNG at 300 dpi, before and after, with the Rust module (this container, median of 5, seconds):

| item | Inkengine 1.0 | 1.1 | faster |
|---|---:|---:|---:|
| page: truchet | 0.64 | 0.18 | 3.7× |
| page: maze | 0.23 | 0.11 | 2.2× |
| page: sudoku | 0.16 | 0.11 | 1.5× |
| page: maths | 0.17 | 0.11 | 1.5× |
| page: flow | 0.29 | 0.20 | 1.4× |
| page: mandala | 0.26 | 0.19 | 1.3× |
| page: contour | 0.41 | 0.33 | 1.3× |
| page: spot | 0.33 | 0.27 | 1.3× |
| photo: line | 0.30 | 0.20 | 1.5× |
| photo: halftone | 0.56 | 0.45 | 1.3× |
| photo: cbn | 1.34 | 1.04 | 1.3× |
| photo: fs | 0.33 | 0.27 | 1.2× |
| photo: atkinson | 0.31 | 0.26 | 1.2× |
| photo: stipple | 0.85 | 0.79 | 1.1× |
| photo: engrave | 1.01 | 0.89 | 1.1× |

## Inkengine 1.2: engraving and colour by number

- **Engraving.** Qt spent about 0.6 s filling the engraving's long thin outlines (one per stretch of line, about 800
  points each); a single polygon was slower still. Into pixels (`ctx.raster`), each stretch is now filled in pieces of
  about 32 points (`photo._engrave_pieces`), about 7x faster to fill. Pieces that simply share an end point leave a
  thin grey line across the black wherever the join falls inside a pixel, and overlapping them darkens the edges
  instead. So each piece ends, and the next starts, on a point added on the line's own edges at a boundary between
  device pixels (`ctx.pixel_edge`, which follows the painter's scale and offset): no pixel is shared, and the pieces
  cover the pixels the whole shape did. At Letter 300 dpi and 96 dpi the page is identical; at A4 sizes a few
  thousand pixels differ by at most 4 grey levels (Qt's rounding). PDFs, SVGs and rotated pages keep one shape a stretch.
- **Colour by number** must give exactly the regions, numbers and lines it gave before (its tests compare it with
  index.html's), so only changes with the same results were made: the nearest crayon kept as each crayon is tried
  instead of a k-by-N table searched afterwards; the 3x3 majority vote (three passes) in Rust (`mode_filter`), and in
  numpy without a k-by-N table of votes; each region's greatest depth by sorting instead of `np.maximum.at`. Pages are
  identical. The rest of its time is spread over many steps of a few hundredths of a second each (the colour
  conversion, finding and merging regions, tracing borders); going further would mean moving the region steps to Rust.

Saving the page as PNG, before and after, with the Rust module (this container, median of 5 or 9, seconds):

| item | Inkengine 1.1 | 1.2 | faster |
|---|---:|---:|---:|
| photo: engrave, Letter 300 dpi | 0.91 | 0.36 | 2.5× |
| photo: engrave, A4 150 dpi | 0.14 | 0.09 | 1.6× |
| photo: cbn, Letter 300 dpi (drawing only) | 1.04 | 0.91–0.98 | about 1.1× |

### Inkengine 1.2.1: colour by number's region steps in Rust

Three more of colour by number's steps moved to the Rust module, each giving exactly the numpy code's results (only
additions, multiplications and integer bookkeeping, in the same order): the colour channels before the blur
(`cbn_channels`), finding the regions (`cbn_components`, a union-find in scan order) and each region's figures
(`cbn_region_stats`). Pages are identical (the same nine pages, pixel by pixel), and the tests check each against the
pixel-by-pixel reference with and without the module. The colour conversion to Lab stays in numpy: its `** 2.4` could
round differently in Rust and change which crayon wins a tie.

| item (this container, drawing only, median of 9) | Inkengine 1.2.0 | 1.2.1 |
|---|---:|---:|
| photo: cbn, Letter 300 dpi | 0.91–0.98 s | 0.74–0.77 s |

Against 7.2.0 (Inkengine 1.1) that's about 1.4x. What's left is spread thin: the Lab conversion (0.1 s), tracing the
borders (0.1 s), choosing the palette (0.07 s) and the region steps themselves.
