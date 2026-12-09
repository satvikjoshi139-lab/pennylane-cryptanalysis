"""Resource estimation tests for ECDLP_attack using pennylane.estimator."""

from __future__ import annotations

import pennylane.estimator as qre
import pytest

from pennylane_cryptanalysis.benchmark import ECDLP_attack


@pytest.mark.parametrize("window_size", [1, 2, 4, 8])
def test_ecdlp_returns_valid_resources(window_size: int):
    res = ECDLP_attack("secp256k1", window_size)
    assert isinstance(res, qre.Resources)
    assert res.total_wires > 0
    assert res.total_gates > 0

    breakdown = res.gate_counts
    assert len(breakdown) > 0
    toffoli = breakdown.get("Toffoli", 0)
    assert isinstance(toffoli, int)
    assert toffoli > 0


def test_ecdlp_window_sweep_monotonic_and_distinct():
    # In WindowedScalarMul, ceil(256 / w) * (6*n^2 + 3*2^w) is monotonically
    # non-increasing across w in {1, 2, 4, 8} because the window count drops
    # from 256 -> 128 -> 64 -> 32 while 3*2^w remains << 6*n^2.
    toffolis = [ECDLP_attack("secp256k1", w).gate_counts["Toffoli"] for w in (1, 2, 4, 8)]
    assert all(toffolis[i] >= toffolis[i + 1] for i in range(len(toffolis) - 1))
    assert len(set(toffolis)) == 4


def test_ecdlp_not_cached_literal():
    r1 = ECDLP_attack("secp256k1", 4)
    r2 = ECDLP_attack("secp256k1", 4)
    assert r1 is not r2
