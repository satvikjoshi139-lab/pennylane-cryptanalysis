"""Optional classical lattice reduction (LLL / BKZ) backed by the Rust engine.

The Rust extension is OPTIONAL. Importing this module never fails without it,
and resource estimation (``LWE_hybrid_attack``) never needs it. A clear error
is raised only when a reduction is actually requested and the engine is
missing.

Build the engine from the repository root with a Rust toolchain::

    pip install maturin
    maturin develop --release
"""

from __future__ import annotations

import math
from typing import Sequence

import numpy as np

try:
    from .._rust_engine import bkz_reduce as _rust_bkz_reduce
    from .._rust_engine import lll_reduce as _rust_lll_reduce

    RUST_AVAILABLE = True
except ImportError:
    _rust_bkz_reduce = None
    _rust_lll_reduce = None
    RUST_AVAILABLE = False

__all__ = ["RUST_AVAILABLE", "bkz_reduce", "lll_reduce", "root_hermite_factor", "qary_basis"]

_MISSING = (
    "The optional Rust lattice-reduction engine (pennylane_cryptanalysis._rust_engine) "
    "is not installed, so classical LLL/BKZ cannot run. Install a Rust toolchain "
    "(https://rustup.rs) and run `pip install maturin && maturin develop --release` "
    "from the repository root. Resource estimation does not need it."
)


def _require_engine() -> None:
    if not RUST_AVAILABLE:
        raise RuntimeError("Install with: pip install pennylane-cryptanalysis[rust]")


def _as_rows(basis) -> "list[list[int]]":
    arr = np.asarray(basis)
    if arr.ndim != 2:
        raise ValueError("basis must be a 2-D array-like (one lattice vector per row)")
    if not np.issubdtype(arr.dtype, np.integer):
        if not np.all(np.equal(np.mod(arr, 1), 0)):
            raise ValueError("basis must contain integers")
    return [[int(v) for v in row] for row in arr]


def bkz_reduce(basis, block_size: int, delta: float = 0.99, max_tours: int = 100) -> np.ndarray:
    """BKZ-reduce an integer lattice basis (rows are vectors).

    Parameters
    ----------
    basis : array-like of int, shape (n, d)
        Linearly independent rows.
    block_size : int
        BKZ block size ``beta`` (>= 2). Enumeration is unpruned, so keep it
        below about 25.
    delta : float, optional
        Lovasz parameter, ``0.25 < delta < 1``.
    max_tours : int, optional
        Maximum number of BKZ tours.

    Returns
    -------
    numpy.ndarray
        Reduced basis (int64) spanning the same lattice.

    Raises
    ------
    ImportError
        If the Rust engine is not installed.
    """
    _require_engine()
    return np.array(
        _rust_bkz_reduce(_as_rows(basis), int(block_size), float(delta), int(max_tours)),
        dtype=np.int64,
    )


def lll_reduce(basis, delta: float = 0.99) -> np.ndarray:
    """LLL-reduce an integer lattice basis (rows are vectors). Needs the Rust engine."""
    _require_engine()
    return np.array(_rust_lll_reduce(_as_rows(basis), float(delta)), dtype=np.int64)


def root_hermite_factor(block_size: int) -> float:
    """Heuristic root Hermite factor of BKZ-``beta``.

    ``delta_0 = ((beta / (2 pi e)) * (pi beta)**(1/beta))**(1 / (2 (beta - 1)))``,
    valid for ``beta >= 2`` (the usual asymptotic heuristic; unreliable for
    small ``beta``). Pure Python; does not need the Rust engine.
    """
    b = int(block_size)
    if b < 2:
        raise ValueError("block_size must be >= 2")
    return ((b / (2 * math.pi * math.e)) * (math.pi * b) ** (1.0 / b)) ** (1.0 / (2 * (b - 1)))


def qary_basis(dim: int, modulus: int, rank: "int | None" = None, seed: int = 0) -> np.ndarray:
    """Random q-ary lattice basis ``[[q I_k, 0], [A, I]]`` (LWE-style) of dimension ``dim``.

    ``rank`` is ``k`` (default ``dim // 2``). Deterministic for a given ``seed``.
    """
    k = dim // 2 if rank is None else int(rank)
    if not 0 < k < dim:
        raise ValueError("rank must satisfy 0 < rank < dim")
    rng = np.random.default_rng(seed)
    B = np.zeros((dim, dim), dtype=np.int64)
    B[:k, :k] = modulus * np.eye(k, dtype=np.int64)
    B[k:, :k] = rng.integers(0, modulus, size=(dim - k, k))
    B[k:, k:] = np.eye(dim - k, dtype=np.int64)
    return B
