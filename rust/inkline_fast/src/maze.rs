//! Mazes: the depth-first walk that carves one, step for step as inkengine/patterns/maze.py's _carve, drawing the same
//! random numbers (the neighbours looked at in the same order: left, right, up, down).

use crate::rng::Mulberry32;
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;

type Carved = (Vec<u8>, Vec<u8>, Vec<u8>, Vec<i64>);

fn carve(
    rnd: &mut Mulberry32,
    cols: usize,
    rows: usize,
    start: usize,
    mask: Option<&[u8]>,
) -> Carved {
    let n = cols * rows;
    let inside = |i: i64| i >= 0 && (i as usize) < n && mask.map_or(true, |m| m[i as usize] != 0);
    let (mut e, mut s, mut seen, mut parent) =
        (vec![1u8; n], vec![1u8; n], vec![0u8; n], vec![-1i64; n]);
    let mut stack = vec![start];
    seen[start] = 1;
    let c = cols as i64;
    let mut nb: Vec<usize> = Vec::with_capacity(4);
    while let Some(&cur) = stack.last() {
        let x = cur % cols;
        let ci = cur as i64;
        nb.clear();
        if x > 0 && inside(ci - 1) && seen[cur - 1] == 0 {
            nb.push(cur - 1);
        }
        if x < cols - 1 && inside(ci + 1) && seen[cur + 1] == 0 {
            nb.push(cur + 1);
        }
        if inside(ci - c) && seen[cur - cols] == 0 {
            nb.push(cur - cols);
        }
        if inside(ci + c) && seen[cur + cols] == 0 {
            nb.push(cur + cols);
        }
        if nb.is_empty() {
            stack.pop();
            continue;
        }
        let nx = nb[rnd.pick(nb.len())];
        if nx == cur + 1 {
            e[cur] = 0;
        } else if nx + 1 == cur {
            e[nx] = 0;
        } else if nx == cur + cols {
            s[cur] = 0;
        } else {
            s[nx] = 0;
        }
        seen[nx] = 1;
        parent[nx] = ci;
        stack.push(nx);
    }
    (e, s, seen, parent)
}

/// maze_carve(state, cols, rows, start, mask=None) -> (state after, east walls, south walls, seen, parent):
/// maze.py's _carve over a cols x rows grid from cell start, inside the mask (a byte per cell, 0 outside) or the
/// whole rectangle, drawing from mulberry32 at state. Walls and seen are a byte per cell (1 = a wall, or seen);
/// parent leads back to start (-1 there and for cells never reached).
#[pyfunction]
#[pyo3(signature = (state, cols, rows, start, mask=None))]
pub fn maze_carve(
    py: Python<'_>,
    state: u32,
    cols: usize,
    rows: usize,
    start: usize,
    mask: Option<Vec<u8>>,
) -> PyResult<(u32, Vec<u8>, Vec<u8>, Vec<u8>, Vec<i64>)> {
    if cols == 0 || start >= cols * rows || mask.as_ref().is_some_and(|m| m.len() != cols * rows) {
        return Err(PyValueError::new_err(
            "start must be a cell, and mask needs a byte per cell",
        ));
    }
    Ok(py.allow_threads(|| {
        let mut rnd = Mulberry32::new(state);
        let (e, s, seen, parent) = carve(&mut rnd, cols, rows, start, mask.as_deref());
        (rnd.state, e, s, seen, parent)
    }))
}
