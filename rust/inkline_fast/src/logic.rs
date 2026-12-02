//! Logic grid puzzles: the solver (deduce) and the search for clues, step for step as
//! inkengine/patterns/logic.py's deduce and make_puzzle (from the answer's shuffles on), drawing the same random
//! numbers. A clue is (yes, x, i, y, j): item i of kind x goes (yes) or doesn't go with item j of kind y; kind 0 is
//! the children.

use crate::rng::Mulberry32;
use pyo3::prelude::*;

type Clue = (bool, usize, usize, usize, usize);

/// The three parts of the grid, (0, 1), (0, 2) and (1, 2), each n x n: 1 a tick, 0 a cross, -1 empty.
struct Grid {
    n: usize,
    p: [Vec<i8>; 3],
}

fn part(x: usize, y: usize) -> usize {
    match (x.min(y), x.max(y)) {
        (0, 1) => 0,
        (0, 2) => 1,
        _ => 2,
    }
}

impl Grid {
    fn new(n: usize) -> Grid {
        Grid {
            n,
            p: [vec![-1; n * n], vec![-1; n * n], vec![-1; n * n]],
        }
    }

    /// Grid.set: false if it disagrees with what's there.
    fn set(&mut self, x: usize, i: usize, y: usize, j: usize, v: bool) -> bool {
        let n = self.n;
        let k = if x < y { i * n + j } else { j * n + i };
        let cell = &mut self.p[part(x, y)][k];
        let v = v as i8;
        if *cell >= 0 {
            return *cell == v;
        }
        *cell = v;
        true
    }

    fn solved(&self) -> bool {
        self.p.iter().all(|m| m.iter().all(|&v| v >= 0))
    }
}

/// logic.py's deduce: the grid the simple rules fill from the clues, or None if the clues disagree.
fn deduce(n: usize, clues: &[Clue]) -> Option<Grid> {
    let mut g = Grid::new(n);
    for &(yes, x, i, y, j) in clues {
        if x > 2 || y > 2 || x == y || i >= n || j >= n || !g.set(x, i, y, j, yes) {
            return None;
        }
    }
    let mut changed = true;
    while changed {
        changed = false;
        for t in 0..3 {
            let m = &mut g.p[t];
            for i in 0..n {
                // a tick rules out its row and column; one box left in a row or column is a tick
                let row = &mut m[i * n..i * n + n];
                if row.contains(&1) {
                    for v in row.iter_mut() {
                        if *v < 0 {
                            *v = 0;
                            changed = true;
                        }
                    }
                } else {
                    let no = row.iter().filter(|&&v| v == 0).count();
                    if no == n - 1 && row.contains(&-1) {
                        let at = row.iter().position(|&v| v < 0).unwrap();
                        row[at] = 1;
                        changed = true;
                    } else if no == n {
                        return None;
                    }
                }
                let col: Vec<i8> = (0..n).map(|a| m[a * n + i]).collect();
                if col.contains(&1) {
                    for a in 0..n {
                        if col[a] < 0 {
                            m[a * n + i] = 0;
                            changed = true;
                        }
                    }
                } else {
                    let no = col.iter().filter(|&&v| v == 0).count();
                    if no == n - 1 && col.contains(&-1) {
                        let at = col.iter().position(|&v| v < 0).unwrap();
                        m[at * n + i] = 1;
                        changed = true;
                    } else if no == n {
                        return None;
                    }
                }
            }
        }
        // what a third part says: box (i, j) of one part from the other two parts' boxes against each k
        for t in 0..3 {
            for i in 0..n {
                for j in 0..n {
                    if g.p[t][i * n + j] >= 0 {
                        continue;
                    }
                    for k in 0..n {
                        let (a, b) = match t {
                            0 => (g.p[1][i * n + k], g.p[2][j * n + k]), // (0, 1) from (0, 2) and (1, 2)
                            1 => (g.p[0][i * n + k], g.p[2][k * n + j]), // (0, 2) from (0, 1) and (2, 1)
                            _ => (g.p[0][k * n + i], g.p[1][k * n + j]), // (1, 2) from (1, 0) and (2, 0)
                        };
                        if a == 1 && b == 1 {
                            g.p[t][i * n + j] = 1;
                            changed = true;
                            break;
                        }
                        if (a == 1 && b == 0) || (b == 1 && a == 0) {
                            g.p[t][i * n + j] = 0;
                            changed = true;
                            break;
                        }
                    }
                }
            }
        }
    }
    Some(g)
}

fn solves(n: usize, clues: &[Clue]) -> bool {
    deduce(n, clues).is_some_and(|g| g.solved())
}

/// make_puzzle from the answer's shuffles on: (a, b, the clues as printed, in order).
fn search(rnd: &mut Mulberry32, n: usize, c: i64) -> (Vec<usize>, Vec<usize>, Vec<Clue>) {
    let mut a: Vec<usize> = (0..n).collect();
    rnd.shuffle(&mut a);
    let mut b: Vec<usize> = (0..n).collect();
    rnd.shuffle(&mut b);
    let pos = |v: &[usize], j: usize| v.iter().position(|&x| x == j).unwrap();
    let owner: [Vec<usize>; 3] = [
        (0..n).collect(),
        (0..n).map(|j| pos(&a, j)).collect(),
        (0..n).map(|j| pos(&b, j)).collect(),
    ];
    let mut candidates: Vec<(f64, Clue)> = Vec::new();
    for (x, y) in [(0, 1), (0, 2), (1, 2), (2, 1), (1, 0), (2, 0)] {
        for i in 0..n {
            for j in 0..n {
                let yes = owner[x][i] == owner[y][j];
                let late = if yes && c >= 4 { 0.3 } else { 0.0 };
                candidates.push((rnd.next() + late, (yes, x, i, y, j)));
            }
        }
    }
    candidates.sort_by(|p, q| p.0.partial_cmp(&q.0).unwrap()); // stable, as Python's sort
    let mut clues: Vec<Clue> = Vec::new();
    for &(_k, clue) in &candidates {
        let (_yes, x, i, y, j) = clue;
        if clues
            .iter()
            .any(|q| (x, i, y, j) == (q.3, q.4, q.1, q.2) || (x, i, y, j) == (q.1, q.2, q.3, q.4))
        {
            continue; // the same pair said the other way round
        }
        clues.push(clue);
        if solves(n, &clues) {
            break;
        }
    }
    let mut order = clues.clone();
    rnd.shuffle(&mut order);
    for clue in order {
        // each clue the rest can do without goes (clues never repeat, so a clue is its value)
        let rest: Vec<Clue> = clues.iter().copied().filter(|q| *q != clue).collect();
        if solves(n, &rest) {
            clues = rest;
        }
    }
    rnd.shuffle(&mut clues);
    (a, b, clues)
}

/// logic_search(state, n, c) -> (state after, a, b, clues): make_puzzle's work after the items are chosen, drawing
/// from mulberry32 at state: the answer (child i has item a[i] of the first kind and b[i] of the second) and the
/// clues as printed, each (yes, x, i, y, j).
#[pyfunction]
pub fn logic_search(
    py: Python<'_>,
    state: u32,
    n: usize,
    c: i64,
) -> (u32, Vec<usize>, Vec<usize>, Vec<Clue>) {
    py.allow_threads(|| {
        let mut rnd = Mulberry32::new(state);
        let (a, b, clues) = search(&mut rnd, n, c);
        (rnd.state, a, b, clues)
    })
}

/// logic_deduce(n, clues) -> None or (solved, [part (0, 1), part (0, 2), part (1, 2)]), each part n * n values row
/// by row (1 tick, 0 cross, -1 empty): logic.py's deduce, for the tests that compare the two.
#[pyfunction]
pub fn logic_deduce(n: usize, clues: Vec<Clue>) -> Option<(bool, Vec<Vec<i8>>)> {
    deduce(n, &clues).map(|g| (g.solved(), g.p.to_vec()))
}
