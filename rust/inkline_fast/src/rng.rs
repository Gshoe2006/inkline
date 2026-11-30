//! mulberry32, exactly as inkengine/rng.py (and index.html before it) has it.
//!
//! The puzzle makers in Rust are handed the Python random function's state (rng.state), draw the same numbers the
//! Python would, and hand back the state they ended on (rng.set_state), so the numbers drawn after a puzzle are the
//! same too. A draw is the 32-bit result over 2**32, which a double holds exactly; pick(n) is the same multiply and
//! truncation as rng.pick (JavaScript's (rnd() * n) | 0).

use pyo3::prelude::*;

pub struct Mulberry32 {
    pub state: u32,
}

impl Mulberry32 {
    pub fn new(state: u32) -> Self {
        Mulberry32 { state }
    }

    /// A float in [0, 1).
    pub fn next(&mut self) -> f64 {
        self.state = self.state.wrapping_add(0x6D2B_79F5);
        let a = self.state;
        let t = (a ^ (a >> 15)).wrapping_mul(1 | a);
        let t = t.wrapping_add((t ^ (t >> 7)).wrapping_mul(61 | t)) ^ t;
        ((t ^ (t >> 14)) as f64) / 4294967296.0
    }

    /// An index in 0..n (n > 0).
    pub fn pick(&mut self, n: usize) -> usize {
        (self.next() * n as f64) as usize
    }

    /// Fisher-Yates from the end, as every Python _shuffle in the engine does it.
    pub fn shuffle<T>(&mut self, items: &mut [T]) {
        let mut i = items.len();
        while i > 1 {
            i -= 1;
            let j = self.pick(i + 1);
            items.swap(i, j);
        }
    }
}

/// mulberry32_draws(state, n) -> (list of n floats, state after them): for the tests that check this generator
/// against inkengine/rng.py's.
#[pyfunction]
pub fn mulberry32_draws(state: u32, n: usize) -> (Vec<f64>, u32) {
    let mut r = Mulberry32::new(state);
    let out = (0..n).map(|_| r.next()).collect();
    (out, r.state)
}
