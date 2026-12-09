"""LWE hybrid-attack resource benchmark: an ILLUSTRATIVE model.

This is NOT a reproduction of paper #50. The uploaded paper ("Galactic
quasi-polynomial quantum algorithms for integral and module lattices") gives
asymptotic bounds only and says its algorithms are impractical for ML-KEM /
ML-DSA parameters. The structure here (rounds of Gaussian state preparation
followed by ``dim**2`` modular additions, with a ``2**(c * log2(dim)**2)``
round count) is an assumption, so absolute numbers and the scaling shape mostly
reflect those assumptions. Do not quote them as attack costs.
"""

from __future__ import annotations

import math

import pennylane.estimator as qre
from pennylane.estimator import ResourceOperator

from ..lattice.bkz_driver import root_hermite_factor
from ..lattice.costs import DEFAULT_LWE_MODEL, LWECostModel
from ..lattice.sampling import GaussianPrep, ModularAdd, check_dist
from .results import CryptoResources

__all__ = ["LWEIteration", "LWEHybridCircuit", "LWE_hybrid_attack", "quasi_poly_iterations"]


def quasi_poly_iterations(dim: int, model: LWECostModel = DEFAULT_LWE_MODEL) -> int:
    """Assumed round count ``ceil(2**(c * log2(dim)**2))``."""
    return int(math.ceil(2 ** (model.qpoly_coeff * math.log2(dim) ** 2)))


class LWEIteration(ResourceOperator):
    """One round: prepare ``dim`` coefficients, then ``dim**2`` modular additions."""

    resource_keys = {"dim", "num_bits", "dist", "model"}

    @staticmethod
    def _wires(dim: int, num_bits: int) -> int:
        return (dim + 1) * num_bits

    def __init__(
        self,
        dim: int,
        num_bits: int,
        dist: str = "gaussian",
        model: LWECostModel = DEFAULT_LWE_MODEL,
        wires=None,
    ):
        self.dim = int(dim)
        self.num_bits = int(num_bits)
        self.dist = check_dist(dist)
        self.model = model
        self.num_wires = self._wires(self.dim, self.num_bits)
        super().__init__(wires=wires)

    @property
    def resource_params(self) -> dict:
        return {"dim": self.dim, "num_bits": self.num_bits, "dist": self.dist, "model": self.model}

    @classmethod
    def resource_rep(
        cls,
        dim: int,
        num_bits: int,
        dist: str = "gaussian",
        model: LWECostModel = DEFAULT_LWE_MODEL,
    ):
        return qre.CompressedResourceOp(
            cls,
            cls._wires(dim, num_bits),
            {"dim": dim, "num_bits": num_bits, "dist": dist, "model": model},
        )

    @classmethod
    def resource_decomp(
        cls,
        dim: int,
        num_bits: int,
        dist: str = "gaussian",
        model: LWECostModel = DEFAULT_LWE_MODEL,
        **kwargs,
    ):
        return [
            qre.GateCount(GaussianPrep.resource_rep(num_bits, dist, model), dim),
            qre.GateCount(ModularAdd.resource_rep(num_bits, model), dim * dim),
        ]


class LWEHybridCircuit(ResourceOperator):
    """Hybrid pipeline: ``num_iterations`` rounds of :class:`LWEIteration`."""

    resource_keys = {"dim", "modulus", "dist", "num_iterations", "model"}

    def __init__(
        self,
        dim: int,
        modulus: int,
        dist: str = "gaussian",
        num_iterations: int = 1,
        model: LWECostModel = DEFAULT_LWE_MODEL,
        wires=None,
    ):
        self.dim = int(dim)
        self.modulus = int(modulus)
        self.dist = check_dist(dist)
        self.num_iterations = int(num_iterations)
        self.model = model
        bits = max(1, (self.modulus - 1).bit_length())
        self.num_wires = LWEIteration._wires(self.dim, bits)
        super().__init__(wires=wires)

    @property
    def resource_params(self) -> dict:
        return {
            "dim": self.dim,
            "modulus": self.modulus,
            "dist": self.dist,
            "num_iterations": self.num_iterations,
            "model": self.model,
        }

    @classmethod
    def resource_rep(
        cls,
        dim: int,
        modulus: int,
        dist: str = "gaussian",
        num_iterations: int = 1,
        model: LWECostModel = DEFAULT_LWE_MODEL,
    ):
        bits = max(1, (modulus - 1).bit_length())
        return qre.CompressedResourceOp(
            cls,
            LWEIteration._wires(dim, bits),
            {
                "dim": dim,
                "modulus": modulus,
                "dist": dist,
                "num_iterations": num_iterations,
                "model": model,
            },
        )

    @classmethod
    def resource_decomp(
        cls,
        dim: int,
        modulus: int,
        dist: str = "gaussian",
        num_iterations: int = 1,
        model: LWECostModel = DEFAULT_LWE_MODEL,
        **kwargs,
    ):
        bits = max(1, (modulus - 1).bit_length())
        it = LWEIteration.resource_rep(dim, bits, dist, model)
        return [qre.GateCount(it, num_iterations)]


def LWE_hybrid_attack(
    dim: int,
    modulus: int,
    dist: str = "gaussian",
    cost_model: "LWECostModel | None" = None,
    bkz_block_size: "int | None" = None,
) -> CryptoResources:
    """Estimate resources of an ILLUSTRATIVE hybrid quantum-classical LWE pipeline.

    Runs end-to-end on CPU without Rust. Wraps ``pennylane.estimator.estimate``
    around :class:`LWEHybridCircuit`. See the module docstring: this is an
    assumed model, not a reproduction of paper #50.

    Parameters
    ----------
    dim : int
        LWE dimension (e.g. 256, 512, 768).
    modulus : int
        LWE modulus (e.g. 3329).
    dist : str, optional
        ``"gaussian"``, ``"binary"`` or ``"ternary"``.
    cost_model : LWECostModel, optional
        Illustrative coefficients.
    bkz_block_size : int, optional
        If given, the heuristic root Hermite factor of the classical BKZ
        preprocessing is stored in ``metadata["root_hermite_factor"]``
        (informational only; it does not change the quantum counts).

    Returns
    -------
    CryptoResources
        ``metadata["calibration"] == "illustrative"``.
    """
    if dim < 2 or modulus < 2:
        raise ValueError("dim and modulus must be >= 2")
    cm = cost_model if cost_model is not None else DEFAULT_LWE_MODEL
    iters = quasi_poly_iterations(dim, cm)
    op = LWEHybridCircuit(dim, modulus, dist, iters, cm)
    native = qre.estimate(op)
    meta = {
        "dim": dim,
        "modulus": modulus,
        "dist": dist,
        "num_iterations": iters,
        "calibration": "illustrative",
        "note": "Assumed model; not a reproduction of paper #50 and not an attack cost.",
    }
    if bkz_block_size is not None:
        meta["bkz_block_size"] = int(bkz_block_size)
        meta["root_hermite_factor"] = root_hermite_factor(bkz_block_size)
    return CryptoResources(native, meta)
