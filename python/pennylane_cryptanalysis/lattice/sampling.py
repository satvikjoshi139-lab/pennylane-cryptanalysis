"""Discrete-Gaussian state-preparation kernels as ``pennylane.estimator`` operators.

The gate counts come from :class:`~.costs.LWECostModel` and are ILLUSTRATIVE
assumptions; see that module.
"""

from __future__ import annotations

import pennylane.estimator as qre
from pennylane.estimator import ResourceOperator

from .costs import DEFAULT_LWE_MODEL, LWECostModel, gate_counts_from_toffoli

try:
    import mojo.importer  # must come first
    import sampling_kernel

    MOJO_AVAILABLE = True
except ImportError:
    sampling_kernel = None
    MOJO_AVAILABLE = False

__all__ = [
    "DISTRIBUTIONS",
    "MOJO_AVAILABLE",
    "GaussianPrep",
    "ModularAdd",
    "discrete_gaussian_sample",
]


def discrete_gaussian_sample(dim: int) -> list[float]:
    """Sample a ``dim``-dimensional discrete Gaussian vector via Mojo."""
    if not MOJO_AVAILABLE:
        raise RuntimeError("Install with: pip install pennylane-cryptanalysis[mojo]")
    return list(sampling_kernel.discrete_gaussian_sample(dim))


DISTRIBUTIONS = ("gaussian", "binary", "ternary")


def check_dist(dist: str) -> str:
    """Validate a distribution name."""
    if dist not in DISTRIBUTIONS:
        raise ValueError(f"dist must be one of {DISTRIBUTIONS}, got {dist!r}")
    return dist


class ModularAdd(ResourceOperator):
    """Reversible ``num_bits``-bit modular addition (``add_coeff * n`` Toffolis)."""

    resource_keys = {"num_bits", "model"}

    def __init__(self, num_bits: int, model: LWECostModel = DEFAULT_LWE_MODEL, wires=None):
        self.num_bits = int(num_bits)
        self.model = model
        self.num_wires = 2 * self.num_bits
        super().__init__(wires=wires)

    @property
    def resource_params(self) -> dict:
        return {"num_bits": self.num_bits, "model": self.model}

    @classmethod
    def resource_rep(cls, num_bits: int, model: LWECostModel = DEFAULT_LWE_MODEL):
        return qre.CompressedResourceOp(cls, 2 * num_bits, {"num_bits": num_bits, "model": model})

    @classmethod
    def resource_decomp(cls, num_bits: int, model: LWECostModel = DEFAULT_LWE_MODEL, **kwargs):
        return gate_counts_from_toffoli(int(round(model.add_coeff * num_bits)), model)


class GaussianPrep(ResourceOperator):
    """Per-coefficient noise/secret state preparation into a ``b``-bit register.

    ``gaussian``: ``gauss_coeff * b**2`` Toffolis plus ``b`` Hadamards.
    ``binary`` / ``ternary``: 1 / 2 Hadamards (uniform preparation).

    Parameters
    ----------
    num_bits : int
        Register width ``b = ceil(log2(modulus))``.
    dist : str
        ``"gaussian"``, ``"binary"`` or ``"ternary"``.
    model : LWECostModel, optional
        Illustrative coefficients.
    wires : optional
        Wire labels.
    """

    resource_keys = {"num_bits", "dist", "model"}

    def __init__(
        self,
        num_bits: int,
        dist: str = "gaussian",
        model: LWECostModel = DEFAULT_LWE_MODEL,
        wires=None,
    ):
        self.num_bits = int(num_bits)
        self.dist = check_dist(dist)
        self.model = model
        self.num_wires = self.num_bits
        super().__init__(wires=wires)

    @property
    def resource_params(self) -> dict:
        return {"num_bits": self.num_bits, "dist": self.dist, "model": self.model}

    @classmethod
    def resource_rep(
        cls, num_bits: int, dist: str = "gaussian", model: LWECostModel = DEFAULT_LWE_MODEL
    ):
        return qre.CompressedResourceOp(
            cls, num_bits, {"num_bits": num_bits, "dist": dist, "model": model}
        )

    @classmethod
    def resource_decomp(
        cls,
        num_bits: int,
        dist: str = "gaussian",
        model: LWECostModel = DEFAULT_LWE_MODEL,
        **kwargs,
    ):
        h = qre.Hadamard.resource_rep()
        if dist == "gaussian":
            toff = int(round(model.gauss_coeff * num_bits**2))
            return gate_counts_from_toffoli(toff, model) + [qre.GateCount(h, num_bits)]
        return [qre.GateCount(h, 1 if dist == "binary" else 2)]
