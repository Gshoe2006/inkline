"""What Futoshiki and Skyscrapers share: a random Latin square (each number 1 to n once in every row and column), and
taking clues away while the puzzle still has exactly one solution. Each has its own solver, for its own clues."""

from .calcudoku import _shuffle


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
