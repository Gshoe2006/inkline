//! Sudoku: the whole maker, step for step as inkengine/patterns/sudoku.py's make_sudoku (fill, shuffles, givens taken
//! away while the puzzle still has one solution), drawing the same random numbers; the solution counter is
//! lib.rs's (sudoku_count), which gives the same counts as the Python one. Sudoku's search order was already fixed
//! (cells in index order, the first on ties), so it's the same puzzle in both puzzle engines.

use crate::rng::Mulberry32;
use crate::Sudoku;
use pyo3::prelude::*;

const FULL: u16 = 0x3FE;

fn unit(i: usize) -> (usize, usize, usize) {
    (i / 9, i % 9, (i / 27) * 3 + (i % 9) / 3)
}

struct Grid {
    g: [u8; 81],
    rows: [u16; 9],
    cols: [u16; 9],
    boxes: [u16; 9],
}

impl Grid {
    fn set(&mut self, i: usize, d: u8) {
        let (r, c, x) = unit(i);
        self.g[i] = d;
        self.rows[r] |= 1 << d;
        self.cols[c] |= 1 << d;
        self.boxes[x] |= 1 << d;
    }

    fn clear(&mut self, i: usize) {
        let (r, c, x) = unit(i);
        let b = !(1u16 << self.g[i]);
        self.rows[r] &= b;
        self.cols[c] &= b;
        self.boxes[x] &= b;
        self.g[i] = 0;
    }

    /// sudoku.py's _Grid.pick: the empty cell with the fewest candidates (the first on ties, stopping at one with
    /// none), its mask and count; None when the grid is full.
    fn pick(&self) -> Option<(usize, u16)> {
        let (mut best, mut mask, mut n) = (usize::MAX, 0u16, 10u32);
        for i in 0..81 {
            if self.g[i] == 0 {
                let (r, c, x) = unit(i);
                let m = !(self.rows[r] | self.cols[c] | self.boxes[x]) & FULL;
                let k = m.count_ones();
                if k < n {
                    best = i;
                    mask = m;
                    n = k;
                    if n == 0 {
                        break;
                    }
                }
            }
        }
        if best == usize::MAX {
            None
        } else {
            Some((best, mask))
        }
    }

    /// sudoku.py's _fill.
    fn fill(&mut self, rnd: &mut Mulberry32) -> bool {
        let (best, mask) = match self.pick() {
            None => return true,
            Some(p) => p,
        };
        let mut ds: Vec<u8> = (1u8..10).filter(|&d| mask & (1 << d) != 0).collect();
        rnd.shuffle(&mut ds);
        for d in ds {
            self.set(best, d);
            if self.fill(rnd) {
                return true;
            }
            self.clear(best);
        }
        false
    }
}

fn count(cells: &[u8; 81], limit: u64) -> u64 {
    let mut s = Sudoku {
        rows: [0; 9],
        cols: [0; 9],
        boxes: [0; 9],
        empty: Vec::with_capacity(81),
    };
    for (i, &d) in cells.iter().enumerate() {
        let (r, c, x) = unit(i);
        if d == 0 {
            s.empty.push((r, c, x));
        } else {
            s.rows[r] |= 1 << d;
            s.cols[c] |= 1 << d;
            s.boxes[x] |= 1 << d;
        }
    }
    s.count(0, limit)
}

fn make(rnd: &mut Mulberry32, c: i64) -> ([u8; 81], [u8; 81], i64) {
    let mut grid = Grid {
        g: [0; 81],
        rows: [0; 9],
        cols: [0; 9],
        boxes: [0; 9],
    };
    grid.fill(rnd);
    let solution = grid.g;
    let mut puzzle = solution;
    let target = (48.0 - ((c - 1) as f64) * 2.6 + 0.5) as i64; // int(48 - (c - 1) * 2.6 + 0.5)
    let mut order: Vec<usize> = (0..41).collect(); // cell i pairs with 80 - i; 40 is the centre
    rnd.shuffle(&mut order);
    let mut clues: i64 = 81;
    for &i in &order {
        if clues <= target {
            break;
        }
        let cells: Vec<usize> = if i == 40 { vec![40] } else { vec![i, 80 - i] };
        let keep: Vec<u8> = cells.iter().map(|&k| puzzle[k]).collect();
        for &k in &cells {
            puzzle[k] = 0;
        }
        if count(&puzzle, 2) == 1 {
            clues -= cells.len() as i64;
        } else {
            for (&k, &d) in cells.iter().zip(keep.iter()) {
                puzzle[k] = d;
            }
        }
    }
    if clues > target {
        let mut singles: Vec<usize> = (0..81).filter(|&i| puzzle[i] != 0).collect();
        rnd.shuffle(&mut singles);
        for k in singles {
            if clues <= target {
                break;
            }
            let keep = puzzle[k];
            puzzle[k] = 0;
            if count(&puzzle, 2) == 1 {
                clues -= 1;
            } else {
                puzzle[k] = keep;
            }
        }
    }
    (puzzle, solution, clues)
}

/// sudoku_make(state, c) -> (state after, puzzle, solution, clues): make_sudoku for complexity c (an int), drawing
/// from mulberry32 at state; puzzle and solution are 81 digits row by row, 0 for an empty cell.
#[pyfunction]
pub fn sudoku_make(py: Python<'_>, state: u32, c: i64) -> (u32, Vec<u8>, Vec<u8>, i64) {
    py.allow_threads(|| {
        let mut rnd = Mulberry32::new(state);
        let (p, s, clues) = make(&mut rnd, c);
        (rnd.state, p.to_vec(), s.to_vec(), clues)
    })
}
