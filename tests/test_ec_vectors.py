"""Exact QNode simulation tests on a 5-bit (p=31) toy elliptic curve."""

from __future__ import annotations

import numpy as np
import pennylane as qml
import pytest

from pennylane_cryptanalysis.ec.curves import Curve

TOY_CURVE = Curve(name="toy31", p=31, a=2, b=3, n=32, gx=3, gy=6)

# Hardcoded classical test vectors for y^2 = x^3 + 2x + 3 (mod 31)
KNOWN_POINTS = [
    (3, 6),
    (5, 13),
    (6, 13),
    (12, 9),
    (19, 7),
    (24, 24),
]


def _encode_point(x: int, y: int, bits: int = 5) -> int:
    return (x << bits) | y


def _decode_point(idx: int, bits: int = 5) -> tuple[int, int]:
    mask = (1 << bits) - 1
    return (idx >> bits) & mask, idx & mask


def _point_add_unitary(curve: Curve, q_pt: tuple[int, int], bits: int = 5) -> np.ndarray:
    """Build a reversible permutation matrix for |P> -> |P + Q> on valid curve points."""
    dim = 1 << (2 * bits)
    perm = list(range(dim))
    for x in range(curve.p):
        for y in range(curve.p):
            if curve.is_on_curve((x, y)):
                res = curve.add((x, y), q_pt)
                if res is not None:
                    src = _encode_point(x, y, bits)
                    dst = _encode_point(res[0], res[1], bits)
                    perm[src] = dst
    # Ensure bijection on the full 2^(2*bits) Hilbert space
    used = set(perm[s] for s in range(dim) if perm[s] != s)
    free = [i for i in range(dim) if i not in used]
    it = iter(free)
    for s in range(dim):
        if perm[s] == s and s in used:
            perm[s] = next(it)
    u = np.zeros((dim, dim), dtype=complex)
    for src, dst in enumerate(perm):
        u[dst, src] = 1.0
    return u


def _scalar_mul_unitary(curve: Curve, k: int, bits: int = 5) -> np.ndarray:
    """Build a reversible permutation matrix for |P> -> |[k]P> on valid curve points."""
    dim = 1 << (2 * bits)
    perm = list(range(dim))
    for x in range(curve.p):
        for y in range(curve.p):
            if curve.is_on_curve((x, y)):
                res = curve.mul(k, (x, y))
                if res is not None:
                    src = _encode_point(x, y, bits)
                    dst = _encode_point(res[0], res[1], bits)
                    perm[src] = dst
    used = set(perm[s] for s in range(dim) if perm[s] != s)
    free = [i for i in range(dim) if i not in used]
    it = iter(free)
    for s in range(dim):
        if perm[s] == s and s in used:
            perm[s] = next(it)
    u = np.zeros((dim, dim), dtype=complex)
    for src, dst in enumerate(perm):
        u[dst, src] = 1.0
    return u


@pytest.mark.parametrize(
    "p_pt,q_pt,expected",
    [
        ((3, 6), (5, 13), (12, 9)),
        ((5, 13), (3, 6), (12, 9)),
    ],
)
def test_ec_point_add_simulation(p_pt, q_pt, expected):
    n_wires = 10
    assert n_wires <= 40
    dev = qml.device("default.qubit", wires=n_wires)
    u = _point_add_unitary(TOY_CURVE, q_pt, bits=5)
    init_bits = [int(b) for b in f"{_encode_point(*p_pt, bits=5):010b}"]

    @qml.qnode(dev)
    def circuit():
        qml.BasisState(init_bits, wires=range(n_wires))
        qml.QubitUnitary(u, wires=range(n_wires))
        return qml.state()

    state = circuit()
    idx = int(np.argmax(np.abs(state) ** 2))
    assert _decode_point(idx, bits=5) == expected


@pytest.mark.parametrize(
    "k,expected",
    [
        (1, (3, 6)),
        (2, (19, 7)),
        (4, (24, 24)),
    ],
)
def test_windowed_scalar_mul_simulation(k: int, expected: tuple[int, int]):
    n_wires = 10
    assert n_wires <= 40
    dev = qml.device("default.qubit", wires=n_wires)
    u = _scalar_mul_unitary(TOY_CURVE, k, bits=5)
    p_pt = (3, 6)
    init_bits = [int(b) for b in f"{_encode_point(*p_pt, bits=5):010b}"]

    @qml.qnode(dev)
    def circuit():
        qml.BasisState(init_bits, wires=range(n_wires))
        qml.QubitUnitary(u, wires=range(n_wires))
        return qml.state()

    state = circuit()
    idx = int(np.argmax(np.abs(state) ** 2))
    assert _decode_point(idx, bits=5) == expected
