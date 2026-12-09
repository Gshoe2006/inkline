"""Pattern generators. Each one draws into a box on a Canvas from a seeded random function.

GENERATORS maps a pattern name to draw(ctx, box, rnd, complexity, settings, lw=, seed=, dpi=, **opts):
the line width, the design's seed (some patterns seed their noise with it) and the page's dpi. Patterns not yet
ported from index.html aren't listed.
"""

from . import blanks, bonds, bingo, calcudoku, charts, clock, column, coords, early, loopcards, contour, crossword, cryptogram, dots, drawread, flow, fractions, frames, futoshiki, killer, numberpath, skyscrapers, glass, gridcopy, ladder, logic, lscwc, memory, phonics, planner, reward, ruled, kakuro, mandala, maths, maze, name, nonogram, reading, scramble, speed, spelltest, spot, symmetry, sudoku, trace, truchet, vocab, wordday, words

GENERATORS = {
    "contour": contour.draw,
    "dots": dots.draw,
    "flow": flow.draw,
    "kakuro": kakuro.draw,
    "mandala": mandala.draw,
    "maze": maze.draw,
    "name": name.draw,
    "nonogram": nonogram.draw,
    "spot": spot.draw,
    "sudoku": sudoku.draw,
    "truchet": truchet.draw,
    "words": words.draw,
    "maths": maths.draw,
    "trace": trace.draw,
    "crossword": crossword.draw,
    "clock": clock.draw,
    "scramble": scramble.draw,
    "spelltest": spelltest.draw,
    "fractions": fractions.draw,
    "symmetry": symmetry.draw,
    "ruled": ruled.draw,
    "reward": reward.draw,
    "reading": reading.draw,
    "bingo": bingo.draw,
    "early": early.draw,
    "logic": logic.draw,
    "cryptogram": cryptogram.draw,
    "ladder": ladder.draw,
    "calendar": planner.draw,
    "lscwc": lscwc.draw,
    "speed": speed.draw,
    "drawread": drawread.draw,
    "coords": coords.draw,
    "memory": memory.draw,
    "bonds": bonds.draw,
    "phonics": phonics.draw,
    "wordday": wordday.draw,
    "vocab": vocab.draw,
    "blanks": blanks.draw,
    "gridcopy": gridcopy.draw,
    "frames": frames.draw,
    "glass": glass.draw,
    "calcudoku": calcudoku.draw,
    "column": column.draw,
    "charts": charts.draw,
    "loopcards": loopcards.draw,
    "futoshiki": futoshiki.draw,
    "skyscrapers": skyscrapers.draw,
    "killer": killer.draw,
    "numberpath": numberpath.draw,
}

NAMES = {"vocab": "Vocabulary", "contour": "Contours", "dots": "Dot-to-dot", "flow": "Flow lines", "kakuro": "Kakuro", "mandala": "Mandala", "maze": "Maze", "name": "Name page", "nonogram": "Nonogram", "spot": "Spot the difference", "sudoku": "Sudoku", "truchet": "Woven tiles", "words": "Word search", "maths": "Maths drill", "trace": "Handwriting", "crossword": "Crossword", "clock": "Telling the time", "scramble": "Unscramble", "spelltest": "Spelling test", "fractions": "Fractions and number lines", "symmetry": "Symmetry", "ruled": "Graph and lined paper", "reward": "Reward chart", "reading": "Reading comprehension", "bingo": "Bingo", "early": "Early maths", "logic": "Logic puzzle", "cryptogram": "Cryptogram", "ladder": "Word ladder", "calendar": "Calendar", "lscwc": "Look, say, cover, write, check", "speed": "Times-table speed test", "drawread": "Draw what you read", "coords": "Coordinate grid", "memory": "Memory cards", "bonds": "Number bonds", "phonics": "Sound sort", "wordday": "Word of the day", "blanks": "Fill in the blanks", "gridcopy": "Copy the grid", "frames": "Comic and story frames", "glass": "Stained glass", "calcudoku": "Calcudoku", "futoshiki": "Futoshiki", "skyscrapers": "Skyscrapers", "killer": "Killer sudoku", "numberpath": "Number path", "column": "Written methods", "charts": "Charts and data", "loopcards": "Loop cards"}

# Patterns that write the child's name on a line of their own (a sticker chart's "Name", a certificate's "This
# certificate is for"): the page's "Name ____" line would ask for it twice, so they go without it.
WRITES_NAME = {"reward"}

# Pages made of lines of text, laid out from the right in languages written from right to left (Arabic, Hebrew):
# draw_design() draws them mirrored, each piece of text the right way round in its mirrored place, so text columns,
# numbered lines and word lists start at the right, a crossword's across answers and a cryptogram's letters run from
# right to left, calendars and charts put their first column on the right and handwriting rows start at the right.
# Everything else stays as it is: maths (sums, number lines, clocks, coordinates and money keep left to right, as
# Hebrew writes them and as Arabic does with Western digits; docs/rtl-notes.md), pictures and puzzles with no direction.
RTL_MIRRORED = {"frames", "reading", "logic", "crossword", "words", "drawread", "phonics", "blanks", "wordday", "vocab", "spelltest",
                "lscwc", "trace", "scramble", "cryptogram", "calendar", "reward"}   # (ladder.py mirrors itself)

# Puzzles that have a solution to show on answer pages.
HAS_ANSWER = {"calcudoku", "futoshiki", "skyscrapers", "killer", "numberpath", "column", "charts", "gridcopy", "maze", "dots", "sudoku", "words", "nonogram", "spot", "kakuro", "maths", "crossword", "clock", "scramble", "spelltest", "fractions", "symmetry", "reading", "bingo", "early", "logic", "cryptogram", "ladder", "speed", "coords", "bonds", "phonics", "blanks", "vocab"}
