//! Nonograms: the line solver and the maker, step for step as inkengine/patterns/nonogram.py (solve_line, solve,
//! make_nonogram), drawing the same random numbers. What the solver works out doesn't depend on the order lines are
//! taken in (every line gives all it forces, and what's known only grows), and it takes them in the same order
//! anyway: rows top to bottom, then columns left to right, until nothing changes.

use crate::rng::Mulberry32;
use pyo3::prelude::*;

/// Everything one line's clue forces, given what's known (1 shaded, 0 blank, -1 unknown); None if impossible.
fn solve_line(clue: &[usize], line: &[i8]) -> Option<Vec<i8>> {
    let (n, m) = (line.len(), clue.len());
    let w = n + 1;
    let mut can = vec![false; (m + 1) * w]; // can[j * w + i]: runs j.. fit in cells i..
    can[m * w + n] = true;
    for i in (0..n).rev() {
        can[m * w + i] = can[m * w + i + 1] && line[i] != 1;
    }
    let fits = |i: usize, l: usize| i + l <= n && !line[i..i + l].contains(&0);
    for j in (0..m).rev() {
        let l = clue[j];
        for i in (0..n).rev() {
            let after = if j == m - 1 {
                i + l <= n && can[m * w + i + l]
            } else {
                i + l < n && line[i + l] != 1 && can[(j + 1) * w + i + l + 1]
            };
            can[j * w + i] = (line[i] != 1 && can[j * w + i + 1]) || (fits(i, l) && after);
        }
    }
    if !can[0] {
        return None;
    }
    let after = |j: usize, i: usize, l: usize| -> bool {
        if j == m - 1 {
            can[m * w + i + l]
        } else {
            i + l < n && line[i + l] != 1 && can[(j + 1) * w + i + l + 1]
        }
    };
    let (mut shade, mut blank) = (vec![false; n], vec![false; n]);
    let mut seen = vec![false; (m + 1) * (n + 2)];
    let mut todo = vec![(0usize, 0usize)];
    while let Some((j, i)) = todo.pop() {
        let key = j * (n + 2) + i;
        if seen[key] {
            continue;
        }
        seen[key] = true;
        if j == m {
            for b in blank.iter_mut().skip(i) {
                *b = true;
            }
            continue;
        }
        if i >= n {
            continue;
        }
        if line[i] != 1 && can[j * w + i + 1] {
            blank[i] = true;
            todo.push((j, i + 1));
        }
        let l = clue[j];
        if fits(i, l) && after(j, i, l) {
            for s in shade.iter_mut().skip(i).take(l) {
                *s = true;
            }
            if j == m - 1 {
                todo.push((m, i + l));
            } else {
                blank[i + l] = true;
                todo.push((j + 1, i + l + 1));
            }
        }
    }
    Some(
        (0..n)
            .map(|k| {
                if shade[k] && blank[k] {
                    -1
                } else if shade[k] {
                    1
                } else {
                    0
                }
            })
            .collect(),
    )
}

/// nonogram.py's solve: the grid (-1 where logic can't decide), or None.
fn solve(rows: &[Vec<usize>], cols: &[Vec<usize>], start: Option<&[i8]>) -> Option<Vec<i8>> {
    let (h, w) = (rows.len(), cols.len());
    let mut g: Vec<i8> = match start {
        Some(s) => s.to_vec(),
        None => vec![-1; w * h],
    };
    let mut changed = true;
    while changed {
        changed = false;
        for r in 0..h {
            let line = &g[r * w..r * w + w];
            let out = solve_line(&rows[r], line)?;
            if out != line {
                g[r * w..r * w + w].copy_from_slice(&out);
                changed = true;
            }
        }
        for c in 0..w {
            let line: Vec<i8> = (0..h).map(|r| g[r * w + c]).collect();
            let out = solve_line(&cols[c], &line)?;
            if out != line {
                for r in 0..h {
                    g[r * w + c] = out[r];
                }
                changed = true;
            }
        }
    }
    Some(g)
}

fn runs<I: Iterator<Item = u8>>(line: I) -> Vec<usize> {
    let (mut out, mut k) = (Vec::new(), 0);
    for x in line {
        if x != 0 {
            k += 1;
        } else if k > 0 {
            out.push(k);
            k = 0;
        }
    }
    if k > 0 {
        out.push(k);
    }
    out
}

fn make(rnd: &mut Mulberry32, c: i64) -> (usize, Option<(Vec<u8>, usize)>) {
    let n = (5 + ((((c - 1) * 15) as f64 / 9.0 + 0.5).floor() as i64)).max(0) as usize; // size_for
    let half = n.div_ceil(2);
    for attempt in 0..2000 {
        let mut noise = vec![0u8; n * n];
        for r in 0..n {
            for col in 0..half {
                let v = if rnd.next() < 0.5 { 1 } else { 0 };
                noise[r * n + col] = v;
                noise[r * n + n - 1 - col] = v;
            }
        }
        let mut pic = vec![0u8; n * n];
        for i in 0..n * n {
            let (r, col) = ((i / n) as i64, (i % n) as i64);
            let mut k = 0;
            for dr in -1..=1i64 {
                for dc in -1..=1i64 {
                    let (rr, cc) = (r + dr, col + dc);
                    if rr >= 0 && rr < n as i64 && cc >= 0 && cc < n as i64 {
                        k += noise[(rr * n as i64 + cc) as usize];
                    }
                }
            }
            pic[i] = if k >= 5 { 1 } else { 0 };
        }
        let ink = pic.iter().map(|&x| x as usize).sum::<usize>() as f64 / (n * n) as f64;
        if !(0.4..=0.65).contains(&ink) {
            continue;
        }
        let rows: Vec<Vec<usize>> = (0..n)
            .map(|r| runs(pic[r * n..r * n + n].iter().copied()))
            .collect();
        let cols: Vec<Vec<usize>> = (0..n)
            .map(|c| runs((0..n).map(|r| pic[r * n + c])))
            .collect();
        if let Some(solved) = solve(&rows, &cols, None) {
            if solved.iter().zip(pic.iter()).all(|(&s, &p)| s == p as i8) {
                return (n, Some((pic, attempt + 1)));
            }
        }
    }
    (n, None)
}

/// nonogram_solve(rows, cols, start) -> list or None: nonogram.py's solve (start: the squares already known, -1
/// elsewhere, or None for none).
#[pyfunction]
#[pyo3(signature = (rows, cols, start=None))]
pub fn nonogram_solve(
    py: Python<'_>,
    rows: Vec<Vec<usize>>,
    cols: Vec<Vec<usize>>,
    start: Option<Vec<i8>>,
) -> PyResult<Option<Vec<i8>>> {
    if let Some(s) = &start {
        if s.len() != rows.len() * cols.len() {
            return Err(pyo3::exceptions::PyValueError::new_err(
                "start needs a value for every square",
            ));
        }
    }
    Ok(py.allow_threads(|| solve(&rows, &cols, start.as_deref())))
}

/// nonogram_make(state, c) -> (state after, size, picture or None, attempts): make_nonogram for complexity c (an
/// int), drawing from mulberry32 at state; the picture is size * size squares row by row, 1 shaded.
#[pyfunction]
pub fn nonogram_make(py: Python<'_>, state: u32, c: i64) -> (u32, usize, Option<Vec<u8>>, usize) {
    py.allow_threads(|| {
        let mut rnd = Mulberry32::new(state);
        let (n, made) = make(&mut rnd, c);
        match made {
            Some((pic, attempts)) => (rnd.state, n, Some(pic), attempts),
            None => (rnd.state, n, None, 0),
        }
    })
}
