"""Integration tests for the four-layer architecture contract."""

from __future__ import annotations

import pytest

import pennylane_cryptanalysis
from pennylane_cryptanalysis.lattice import bkz_driver, sampling


def test_base_install_no_compiled_extras():
    assert hasattr(pennylane_cryptanalysis, "ECDLP_attack")
    assert hasattr(bkz_driver, "RUST_AVAILABLE")
    assert hasattr(sampling, "MOJO_AVAILABLE")
    assert isinstance(bkz_driver.RUST_AVAILABLE, bool)
    assert isinstance(sampling.MOJO_AVAILABLE, bool)


def test_rust_fallback_message():
    if bkz_driver.RUST_AVAILABLE:
        pytest.skip("Rust engine is installed")
    with pytest.raises(RuntimeError, match="pip install pennylane-cryptanalysis\\[rust\\]"):
        bkz_driver.bkz_reduce([[1, 0], [0, 1]], 2)


def test_mojo_fallback_message():
    if sampling.MOJO_AVAILABLE:
        pytest.skip("Mojo engine is installed")
    with pytest.raises(RuntimeError, match="pip install pennylane-cryptanalysis\\[mojo\\]"):
        sampling.discrete_gaussian_sample(4)


def test_python_mediates_rust_and_mojo():
    if not (bkz_driver.RUST_AVAILABLE and sampling.MOJO_AVAILABLE):
        pytest.skip("Both Rust and Mojo extras are required for cross-layer mediation test")
    basis = [[1, 0], [0, 1]]
    reduced = bkz_driver.bkz_reduce(basis, 2)
    samples = sampling.discrete_gaussian_sample(len(reduced))
    assert len(samples) == len(reduced)
