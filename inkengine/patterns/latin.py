"""What Futoshiki and Skyscrapers share: a random Latin square (each number 1 to n once in every row and column), and
taking clues away while the puzzle still has exactly one solution. Each has its own solver, for its own clues. And
what the number puzzles share: Page text → Say how hard each puzzle is, a level before the rule."""

from ..i18n import tr
from ..linebreak import wrap
from .calcudoku import _shuffle

LEVELS = ("Easy", "Medium", "Hard", "Expert")


def level(c, guesses=0, many=None):
    """How hard a number puzzle is: its complexity's band (the grid and the help it gives), one step harder when
    its solver had to guess more than many times to prove it has one solution."""
    i = 0 if c <= 3 else 1 if c <= 6 else 2 if c <= 8 else 3
    if many is not None and guesses > many:
        i = min(i + 1, len(LEVELS) - 1)
    return LEVELS[i]


def guesses(solver, *args):
    """How many guesses solver(*args) makes proving the puzzle has one solution."""
    stats = {}
    solver(*args, stats=stats)
    return stats.get("guesses", 0)


def rule(text, settings, c, guesses=None, many=None):
    """The puzzle's rule, with its level before it when Page text → Say how hard each puzzle is is on. guesses is
    a function counting the solver's guesses, called only then (so pages without the level never pay for it)."""
    if not getattr(settings, "show_level", False):
        return text
    return tr("{level} · {rule}").format(level=tr(level(c, guesses() if guesses else 0, many)), rule=text)


def draw_rule(ctx, text, box, rule_h):
    """The rule above a number puzzle, on one line squeezed to the width as it always was. In large print (where the
    canvas keeps text from shrinking, ctx.min_font) a rule that would be squeezed under SQUEEZE of its width goes on
    two or more lines instead, spread over the rule's space."""
    x, w = box.x + box.w / 2, box.w
    if not getattr(ctx, "min_font", 0) or ctx.measure_text(text) * SQUEEZE <= w:
        ctx.fill_text(text, x, box.y + rule_h * 0.4, w)
        return
    lines = wrap(ctx.measure_text, text, w)
    step = min(ctx.st.font_size * 1.15, rule_h * 0.9 / len(lines))
    for i, line in enumerate(lines):
        ctx.fill_text(line, x, box.y + rule_h * 0.4 + (i - (len(lines) - 1) / 2) * step, w)


SQUEEZE = 0.85


def square(rnd, n):
    """A Latin square filled in at random, square by square, as a flat list. (Calcudoku's squares are one row
    shifted along, so many of them share every bigger-or-smaller between neighbours, and too few clues would do.)"""
    grid = [0] * (n * n)

    def go(cell):
        if cell == n * n:
            return True
        r, k = divmod(cell, n)
        used = {grid[r * n + j] for j in range(k)} | {grid[i * n + k] for i in range(r)}
        for v in _shuffle(rnd, range(1, n + 1)):
            if v not in used:
                grid[cell] = v
                if go(cell + 1):
                    return True
        grid[cell] = 0
        return False
    go(0)
    return grid


def thin_out(rnd, clues, unique, keep):
    """Clues taken away one at a time in a random order, each only if unique(the clues left) still holds, until
    keep are left or none can go: the clues left, in their first order."""
    left = list(clues)
    for clue in _shuffle(rnd, clues):
        if len(left) <= keep:
            break
        trial = [x for x in left if x != clue]
        if unique(trial):
            left = trial
    return left
