//! Kakuro, engine 2: the whole maker (layout, filling, starters and the uniqueness search), step for step as
//! inkengine/patterns/kakuro.py's engine-2 Python (_make2_py, _Puzzle2), drawing the same random numbers.
//!
//! Squares are numbered in reading order (row by row, left to right) on the (n+1) x (n+1) grid whose first row and
//! column are clue squares; runs are listed across first (top to bottom), then down (left to right). The search
//! fills the open square with the fewest digits left, the first in reading order on a tie, trying its digits
//! smallest first, and gives up after 20,000 guesses (saying "more than one way"), as the Python does.

use crate::rng::Mulberry32;
use pyo3::exceptions::PyRuntimeError;
use pyo3::prelude::*;
use std::sync::OnceLock;

const BUDGET: i64 = 20000;

/// allowed[(k * 46 + rest) * 1024 + used]: the digits that can go in a run with k squares left adding up to rest,
/// given the digits already in it (used): kakuro.py's _allowed.
fn allowed_table() -> &'static Vec<u16> {
    static T: OnceLock<Vec<u16>> = OnceLock::new();
    T.get_or_init(|| {
        let mut combos: Vec<Vec<u16>> = vec![Vec::new(); 10 * 46];
        for m in 1u16..512 {
            let mask = m << 1; // bits 1..9
            let k = mask.count_ones() as usize;
            let s: usize = (1..10).filter(|d| mask & (1 << d) != 0).sum();
            combos[k * 46 + s].push(mask);
        }
        let mut t = vec![0u16; 10 * 46 * 1024];
        for k in 0..10 {
            for rest in 0..46 {
                let list = &combos[k * 46 + rest];
                if list.is_empty() {
                    continue;
                }
                for used in 0..1024usize {
                    let mut out = 0u16;
                    for &m in list {
                        if m & used as u16 == 0 {
                            out |= m;
                        }
                    }
                    t[(k * 46 + rest) * 1024 + used] = out;
                }
            }
        }
        t
    })
}

/// kakuro.py's _open: the digits a run can still take.
#[inline]
fn open(k: i32, rest: i32, used: u16) -> u16 {
    if !(0..10).contains(&k) || !(0..46).contains(&rest) {
        return 0;
    }
    allowed_table()[((k as usize) * 46 + rest as usize) * 1024 + (used as usize & 1023)] & !used
}

fn size(c: i64) -> usize {
    let c = c.clamp(1, 10);
    4 + (((c - 1) * 4) as f64 / 9.0).round_ties_even() as usize
}

/// kakuro.py's _runs: (across, squares) for every run of two or more.
fn runs(white: &[Vec<bool>], n_grid: usize) -> Vec<(bool, Vec<(usize, usize)>)> {
    let mut out = Vec::new();
    for across in [true, false] {
        for a in 0..n_grid {
            let mut run = Vec::new();
            for b in 0..=n_grid {
                let (r, c) = if across { (a, b) } else { (b, a) };
                if b < n_grid && white[r][c] {
                    run.push((r, c));
                } else {
                    if run.len() >= 2 {
                        out.push((across, run.clone()));
                    }
                    run.clear();
                }
            }
        }
    }
    out
}

/// kakuro.py's _tidy (least = 0.45).
fn tidy(white: &mut [Vec<bool>], n: usize) -> bool {
    let ng = n + 1;
    let mut changed = true;
    while changed {
        changed = false;
        for r in 1..ng {
            for c in 1..ng {
                if !white[r][c] {
                    continue;
                }
                let h = (c > 1 && white[r][c - 1]) || (c < n && white[r][c + 1]);
                let v = (r > 1 && white[r - 1][c]) || (r < n && white[r + 1][c]);
                if !(h && v) {
                    white[r][c] = false;
                    white[ng - r][ng - c] = false;
                    changed = true;
                }
            }
        }
    }
    let cells: Vec<(usize, usize)> = (0..ng)
        .flat_map(|r| (0..ng).map(move |c| (r, c)))
        .filter(|&(r, c)| white[r][c])
        .collect();
    if (cells.len() as f64) < (n * n) as f64 * 0.45 {
        return false;
    }
    let mut seen = vec![vec![false; ng]; ng];
    let mut todo = vec![cells[0]];
    seen[cells[0].0][cells[0].1] = true;
    let mut reached = 1;
    while let Some((r, c)) = todo.pop() {
        let near = [
            (r as i64 - 1, c as i64),
            (r as i64 + 1, c as i64),
            (r as i64, c as i64 - 1),
            (r as i64, c as i64 + 1),
        ];
        for (y, x) in near {
            if y >= 0 && x >= 0 && (y as usize) < ng && (x as usize) < ng {
                let (y, x) = (y as usize, x as usize);
                if white[y][x] && !seen[y][x] {
                    seen[y][x] = true;
                    reached += 1;
                    todo.push((y, x));
                }
            }
        }
    }
    reached == cells.len() && runs(white, ng).iter().all(|(_a, run)| run.len() <= 9)
}

/// kakuro.py's _layout.
fn layout(rnd: &mut Mulberry32, n: usize) -> Option<Vec<Vec<bool>>> {
    let ng = n + 1;
    for _attempt in 0..200 {
        let mut white: Vec<Vec<bool>> = (0..ng)
            .map(|r| (0..ng).map(|c| r > 0 && c > 0).collect())
            .collect();
        for r in 1..ng {
            for c in 1..ng {
                let (rr, cc) = (ng - r, ng - c);
                if (r, c) <= (rr, cc) && rnd.next() < 0.22 {
                    white[r][c] = false;
                    white[rr][cc] = false;
                }
            }
        }
        if tidy(&mut white, n) {
            let count: usize = white
                .iter()
                .map(|row| row.iter().filter(|&&w| w).count())
                .sum();
            if count as f64 >= (n * n) as f64 * 0.6 {
                return Some(white);
            }
        }
    }
    None
}

struct Puzzle {
    a: Vec<usize>, // each square's across run
    b: Vec<usize>, // and down run
    len: Vec<i32>, // each run's length
    nruns: usize,
}

impl Puzzle {
    fn new(white: &[Vec<bool>], ng: usize) -> PyResult<(Puzzle, Vec<(bool, Vec<(usize, usize)>)>)> {
        let rs = runs(white, ng);
        let mut index = vec![vec![usize::MAX; ng]; ng];
        let mut m = 0;
        for r in 0..ng {
            for c in 0..ng {
                if white[r][c] {
                    index[r][c] = m;
                    m += 1;
                }
            }
        }
        let mut of: Vec<Vec<usize>> = vec![Vec::new(); m];
        for (k, (_across, run)) in rs.iter().enumerate() {
            for &(r, c) in run {
                of[index[r][c]].push(k);
            }
        }
        if of.iter().any(|ks| ks.len() != 2) {
            return Err(PyRuntimeError::new_err(
                "every white square needs an across run and a down run",
            ));
        }
        let p = Puzzle {
            a: of.iter().map(|ks| ks[0]).collect(),
            b: of.iter().map(|ks| ks[1]).collect(),
            len: rs.iter().map(|(_a, run)| run.len() as i32).collect(),
            nruns: rs.len(),
        };
        Ok((p, rs))
    }

    fn cells(&self) -> usize {
        self.a.len()
    }

    /// Digits with no repeat in any run, chosen at random (backtracking): kakuro.py's fill.
    fn fill(&self, rnd: &mut Mulberry32) -> Option<Vec<u8>> {
        let mut val = vec![0u8; self.cells()];
        let mut used = vec![0u16; self.nruns];
        if self.fill_from(0, rnd, &mut val, &mut used) {
            Some(val)
        } else {
            None
        }
    }

    fn fill_from(&self, i: usize, rnd: &mut Mulberry32, val: &mut [u8], used: &mut [u16]) -> bool {
        if i == self.cells() {
            return true;
        }
        let (a, b) = (self.a[i], self.b[i]);
        let u = used[a] | used[b];
        let mut free: Vec<u8> = (1u8..10).filter(|&d| u & (1 << d) == 0).collect();
        rnd.shuffle(&mut free);
        for d in free {
            let bit = 1u16 << d;
            val[i] = d;
            used[a] |= bit;
            used[b] |= bit;
            if self.fill_from(i + 1, rnd, val, used) {
                return true;
            }
            used[a] &= !bit;
            used[b] &= !bit;
        }
        val[i] = 0;
        false
    }

    /// How many fillings fit the run sums (no further than limit), with the given squares filled in from val, and
    /// the first two fillings found: kakuro.py's _Puzzle2.count.
    fn count(&self, sums: &[i32], given: &[bool], val: &[u8], limit: u32) -> (u32, Vec<Vec<u8>>) {
        let mut left = self.len.clone();
        let mut rest = sums.to_vec();
        let mut used = vec![0u16; self.nruns];
        for q in 0..self.cells() {
            if given[q] {
                let d = val[q] as i32;
                for k in [self.a[q], self.b[q]] {
                    left[k] -= 1;
                    rest[k] -= d;
                    used[k] |= 1 << d;
                }
            }
        }
        let avail = (0..self.nruns)
            .map(|k| open(left[k], rest[k], used[k]))
            .collect();
        let mut s = Search {
            p: self,
            left,
            rest,
            used,
            avail,
            open: (0..self.cells()).filter(|&q| !given[q]).collect(),
            val: vec![0u8; self.cells()],
            found: 0,
            steps: BUDGET,
            limit,
            solutions: Vec::new(),
        };
        s.go();
        (s.found, s.solutions)
    }
}

struct Search<'a> {
    p: &'a Puzzle,
    left: Vec<i32>,
    rest: Vec<i32>,
    used: Vec<u16>,
    avail: Vec<u16>,
    open: Vec<usize>, // the open squares, in reading order
    val: Vec<u8>,
    found: u32,
    steps: i64,
    limit: u32,
    solutions: Vec<Vec<u8>>,
}

impl Search<'_> {
    fn go(&mut self) -> bool {
        if self.open.is_empty() {
            self.found += 1;
            self.solutions.push(self.val.clone());
            return self.found >= self.limit;
        }
        let (mut best, mut at, mut bm, mut bn) = (0usize, 0usize, 0u16, 10u32);
        for (pos, &q) in self.open.iter().enumerate() {
            // the square with the fewest digits left; the first in reading order on a tie
            let m = self.avail[self.p.a[q]] & self.avail[self.p.b[q]];
            let n = m.count_ones();
            if n < bn {
                best = q;
                at = pos;
                bm = m;
                bn = n;
                if n <= 1 {
                    break;
                }
            }
        }
        if bn == 0 {
            return false;
        }
        self.steps -= 1;
        if self.steps < 0 {
            self.found = self.limit;
            return true;
        }
        self.open.remove(at);
        let (a, b) = (self.p.a[best], self.p.b[best]);
        let (la, lb) = (self.left[a] - 1, self.left[b] - 1);
        let (ra, rb, ua, ub, sa, sb) = (
            self.rest[a],
            self.rest[b],
            self.used[a],
            self.used[b],
            self.avail[a],
            self.avail[b],
        );
        self.left[a] = la;
        self.left[b] = lb;
        let mut stop = false;
        for d in 1..10i32 {
            let bit = 1u16 << d;
            if bm & bit == 0 {
                continue;
            }
            self.rest[a] = ra - d;
            self.rest[b] = rb - d;
            self.used[a] = ua | bit;
            self.used[b] = ub | bit;
            self.avail[a] = open(la, ra - d, ua | bit);
            self.avail[b] = open(lb, rb - d, ub | bit);
            self.val[best] = d as u8;
            stop = self.go();
            if stop {
                break;
            }
        }
        self.left[a] = la + 1;
        self.left[b] = lb + 1;
        self.rest[a] = ra;
        self.rest[b] = rb;
        self.used[a] = ua;
        self.used[b] = ub;
        self.avail[a] = sa;
        self.avail[b] = sb;
        self.open.insert(at, best);
        stop
    }
}

type Made = (usize, Vec<bool>, Vec<i32>, Vec<u8>, Vec<usize>);

/// kakuro.py's _make2_py: (N, white row by row, each run's sum, each square's digit, the starters in the order
/// they were chosen).
fn make(rnd: &mut Mulberry32, c: i64) -> PyResult<Made> {
    let n = size(c);
    let ng = n + 1;
    loop {
        let white = layout(rnd, n).ok_or_else(|| PyRuntimeError::new_err("no kakuro layout"))?;
        let (p, rs) = Puzzle::new(&white, ng)?;
        let val = match p.fill(rnd) {
            Some(v) => v,
            None => continue,
        };
        let mut index = vec![vec![0usize; ng]; ng];
        let mut m = 0;
        for r in 0..ng {
            for c2 in 0..ng {
                if white[r][c2] {
                    index[r][c2] = m;
                    m += 1;
                }
            }
        }
        let sums: Vec<i32> = rs
            .iter()
            .map(|(_a, run)| run.iter().map(|&(r, c2)| val[index[r][c2]] as i32).sum())
            .collect();
        let cells = p.cells();
        let mut given: Vec<usize> = Vec::new();
        let mut is_given = vec![false; cells];
        loop {
            let (count, sols) = p.count(&sums, &is_given, &val, 2);
            if count == 1 {
                break;
            }
            let mut open_: Vec<usize> = (0..cells).filter(|&q| !is_given[q]).collect();
            if sols.len() >= 2 {
                // a square the two fillings disagree on
                open_.retain(|&q| sols[0][q] != sols[1][q]);
            }
            let q = open_[rnd.pick(open_.len())];
            given.push(q);
            is_given[q] = true;
        }
        // take back the ones it doesn't need, in an order drawn at random (a number for each, in the order chosen)
        let mut order: Vec<(f64, usize)> = given.iter().map(|&q| (rnd.next(), q)).collect();
        order.sort_by(|x, y| x.partial_cmp(y).unwrap());
        for (_k, q) in order {
            let pos = given.iter().position(|&g| g == q).unwrap();
            given.remove(pos);
            is_given[q] = false;
            if p.count(&sums, &is_given, &val, 2).0 != 1 {
                given.push(q);
                is_given[q] = true;
            }
        }
        // easier settings get a little more help
        let extra = ((cells as f64 * 0.12) * ((10 - c) as f64) / 9.0).round_ties_even();
        let mut spare: Vec<usize> = (0..cells).filter(|&q| !is_given[q]).collect();
        let times = if extra > 0.0 {
            (extra as usize).min(spare.len())
        } else {
            0
        };
        for _ in 0..times {
            let q = spare.remove(rnd.pick(spare.len()));
            given.push(q);
            is_given[q] = true;
        }
        let flat = white.iter().flat_map(|row| row.iter().copied()).collect();
        return Ok((ng, flat, sums, val, given));
    }
}

/// kakuro_make(state, c) -> (state after, N, white (N*N, row by row), each run's sum, each white square's digit
/// in reading order, the starters (square numbers in reading order) in the order chosen): engine 2's
/// make_kakuro, drawing from mulberry32 at state.
#[pyfunction]
pub fn kakuro_make(
    py: Python<'_>,
    state: u32,
    c: i64,
) -> PyResult<(u32, usize, Vec<bool>, Vec<i32>, Vec<u8>, Vec<usize>)> {
    let (st, made) = py.allow_threads(|| {
        let mut rnd = Mulberry32::new(state);
        let made = make(&mut rnd, c);
        (rnd.state, made)
    });
    let (ng, white, sums, val, given) = made?;
    Ok((st, ng, white, sums, val, given))
}
