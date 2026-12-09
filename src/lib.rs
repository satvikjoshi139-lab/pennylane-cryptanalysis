//! Self-contained LLL / BKZ lattice reduction for `pennylane-cryptanalysis`.
//!
//! Pure Rust, no external C/C++ libraries (no fplll), so `maturin build`
//! works on Windows and Linux with only a Rust toolchain.
//!
//! Scope and limits (read before relying on this):
//! * Integer bases (`i64`); every arithmetic step is overflow-checked and an
//!   overflow is reported as a `ValueError` instead of wrapping.
//! * Gram-Schmidt is recomputed in `f64`. This is fine for small and moderate
//!   dimensions and block sizes; it is NOT a replacement for fplll on large or
//!   ill-conditioned bases.
//! * BKZ uses plain Schnorr-Euchner enumeration with no pruning, so the
//!   practical block size is roughly <= 25.

use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;

type Basis = Vec<Vec<i64>>;

fn err<T>(msg: &str) -> Result<T, String> {
    Err(msg.to_string())
}

fn dot_f(a: &[i64], b: &[i64]) -> f64 {
    a.iter().zip(b).map(|(x, y)| (*x as f64) * (*y as f64)).sum()
}

/// Gram-Schmidt data: `mu[i][j]` (j < i) and squared norms `bb[i]` of b*_i.
fn gso(b: &Basis) -> Result<(Vec<Vec<f64>>, Vec<f64>), String> {
    let n = b.len();
    let mut mu = vec![vec![0.0f64; n]; n];
    let mut bb = vec![0.0f64; n];
    // r[i][j] = <b_i, b*_j>
    let mut r = vec![vec![0.0f64; n]; n];
    for i in 0..n {
        for j in 0..=i {
            let mut s = dot_f(&b[i], &b[j]);
            for k in 0..j {
                s -= mu[j][k] * r[i][k];
            }
            r[i][j] = s;
            if j < i {
                mu[i][j] = s / bb[j];
            } else {
                bb[i] = s;
            }
        }
        if !(bb[i] > 1e-9) {
            return err("basis vectors are linearly dependent (or numerically degenerate)");
        }
    }
    Ok((mu, bb))
}

fn sub_scaled(dst: &mut [i64], src: &[i64], q: i64) -> Result<(), String> {
    for (d, s) in dst.iter_mut().zip(src) {
        let t = s.checked_mul(q).ok_or("integer overflow in lattice reduction")?;
        *d = d.checked_sub(t).ok_or("integer overflow in lattice reduction")?;
    }
    Ok(())
}

/// Textbook LLL (size reduction + Lovasz condition), floating-point GSO.
fn lll(b: &mut Basis, delta: f64) -> Result<(), String> {
    let n = b.len();
    if n < 2 {
        return Ok(());
    }
    let (mut mu, mut bb) = gso(b)?;
    let mut k = 1usize;
    let mut iters: u64 = 0;
    while k < n {
        iters += 1;
        if iters > 50_000_000 {
            return err("LLL did not converge (iteration cap reached)");
        }
        for j in (0..k).rev() {
            let q = mu[k][j].round();
            if q != 0.0 {
                let qi = q as i64;
                let bj = b[j].clone();
                sub_scaled(&mut b[k], &bj, qi)?;
                for i in 0..j {
                    let m = mu[j][i];
                    mu[k][i] -= q * m;
                }
                mu[k][j] -= q;
            }
        }
        if bb[k] >= (delta - mu[k][k - 1] * mu[k][k - 1]) * bb[k - 1] {
            k += 1;
        } else {
            b.swap(k, k - 1);
            let g = gso(b)?;
            mu = g.0;
            bb = g.1;
            k = if k > 1 { k - 1 } else { 1 };
        }
    }
    Ok(())
}

/// Schnorr-Euchner enumeration for a shortest nonzero vector of the projected
/// block lattice with Gram-Schmidt data (`mu`, `bb`). Returns integer
/// coefficients if a vector with squared norm < `radius2` exists.
struct Enumerator<'a> {
    mu: &'a [Vec<f64>],
    bb: &'a [f64],
    x: Vec<i64>,
    best: Option<Vec<i64>>,
    r2: f64,
    nodes: u64,
}

impl<'a> Enumerator<'a> {
    fn rec(&mut self, j: usize, partial: f64) {
        self.nodes += 1;
        let n = self.bb.len();
        let mut c = 0.0f64;
        for i in (j + 1)..n {
            c -= (self.x[i] as f64) * self.mu[i][j];
        }
        let cr = c.round();
        let s: f64 = if c >= cr { 1.0 } else { -1.0 };
        let mut t: i64 = 0;
        loop {
            // zig-zag order around the centre: cr, cr+s, cr-s, cr+2s, ...
            let off = if t == 0 {
                0.0
            } else if t % 2 == 1 {
                s * (((t + 1) / 2) as f64)
            } else {
                -s * ((t / 2) as f64)
            };
            let xv = cr + off;
            let d = (xv - c) * (xv - c) * self.bb[j];
            if partial + d >= self.r2 {
                break;
            }
            self.x[j] = xv as i64;
            if j == 0 {
                if self.x.iter().any(|&v| v != 0) {
                    self.r2 = partial + d;
                    self.best = Some(self.x.clone());
                }
            } else {
                self.rec(j - 1, partial + d);
            }
            t += 1;
            if t > 100_000_000 {
                break;
            }
        }
        self.x[j] = 0;
    }
}

fn enum_svp(mu: &[Vec<f64>], bb: &[f64], radius2: f64) -> Option<Vec<i64>> {
    let n = bb.len();
    let mut e = Enumerator { mu, bb, x: vec![0; n], best: None, r2: radius2, nodes: 0 };
    e.rec(n - 1, 0.0);
    e.best
}

fn gcd(a: i64, b: i64) -> i64 {
    let (mut a, mut b) = (a.abs(), b.abs());
    while b != 0 {
        let t = a % b;
        a = b;
        b = t;
    }
    a
}

/// Make `v = sum c_i b_{k+i}` a basis vector via unimodular (Euclid-style)
/// operations on the block, then rotate it to position `k`.
fn insert_vector(b: &mut Basis, k: usize, mut c: Vec<i64>) -> Result<(), String> {
    let g = c.iter().fold(0i64, |acc, &v| gcd(acc, v));
    if g > 1 {
        for v in c.iter_mut() {
            *v /= g;
        }
    }
    loop {
        let nz: Vec<usize> = (0..c.len()).filter(|&i| c[i] != 0).collect();
        if nz.len() <= 1 {
            break;
        }
        let &i = nz.iter().min_by_key(|&&i| c[i].abs()).unwrap();
        for &j in &nz {
            if j == i {
                continue;
            }
            let q = c[j].div_euclid(c[i]);
            if q != 0 {
                // b_i += q * b_j ; c_j -= q * c_i
                let bj = b[k + j].clone();
                sub_scaled(&mut b[k + i], &bj, -q)?;
                c[j] -= q * c[i];
            }
        }
    }
    let i = c.iter().position(|&v| v != 0).ok_or("enumeration returned a zero vector")?;
    if c[i] < 0 {
        for v in b[k + i].iter_mut() {
            *v = -*v;
        }
    }
    let row = b.remove(k + i);
    b.insert(k, row);
    Ok(())
}

fn bkz(b: &mut Basis, beta: usize, delta: f64, max_tours: usize) -> Result<(), String> {
    lll(b, delta)?;
    let n = b.len();
    let beta = beta.min(n);
    if beta <= 2 || n < 3 {
        return Ok(());
    }
    for _ in 0..max_tours {
        let mut changed = false;
        for k in 0..(n - 1) {
            let end = (k + beta).min(n);
            if end - k < 2 {
                continue;
            }
            let (mu, bb) = gso(b)?;
            let mu_sub: Vec<Vec<f64>> =
                (k..end).map(|i| (k..end).map(|j| mu[i][j]).collect()).collect();
            let bb_sub: Vec<f64> = (k..end).map(|i| bb[i]).collect();
            if let Some(x) = enum_svp(&mu_sub, &bb_sub, delta * bb_sub[0]) {
                insert_vector(b, k, x)?;
                lll(b, delta)?;
                changed = true;
            }
        }
        if !changed {
            break;
        }
    }
    Ok(())
}

fn validate(b: &Basis, delta: f64) -> Result<(), String> {
    if b.is_empty() {
        return err("basis must contain at least one vector");
    }
    let d = b[0].len();
    if d == 0 || b.iter().any(|r| r.len() != d) {
        return err("all basis vectors must have the same positive length");
    }
    if b.len() > d {
        return err("basis has more vectors than coordinates (linearly dependent)");
    }
    if !(delta > 0.25 && delta < 1.0) {
        return err("delta must satisfy 0.25 < delta < 1");
    }
    Ok(())
}

/// LLL-reduce a basis (rows are vectors).
#[pyfunction]
#[pyo3(signature = (basis, delta=0.99))]
fn lll_reduce(basis: Basis, delta: f64) -> PyResult<Basis> {
    validate(&basis, delta).map_err(PyValueError::new_err)?;
    let mut b = basis;
    lll(&mut b, delta).map_err(PyValueError::new_err)?;
    Ok(b)
}

/// BKZ-reduce a basis (rows are vectors) with the given block size.
#[pyfunction]
#[pyo3(signature = (basis, block_size, delta=0.99, max_tours=100))]
fn bkz_reduce(basis: Basis, block_size: usize, delta: f64, max_tours: usize) -> PyResult<Basis> {
    validate(&basis, delta).map_err(PyValueError::new_err)?;
    if block_size < 2 {
        return Err(PyValueError::new_err("block_size must be >= 2"));
    }
    let mut b = basis;
    bkz(&mut b, block_size, delta, max_tours).map_err(PyValueError::new_err)?;
    Ok(b)
}

#[pymodule]
fn _rust_engine(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(lll_reduce, m)?)?;
    m.add_function(wrap_pyfunction!(bkz_reduce, m)?)?;
    m.add("__version__", "0.1.0")?;
    Ok(())
}
