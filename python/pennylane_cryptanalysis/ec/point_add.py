"""Windowed elliptic-curve point addition as a ``pennylane.estimator`` ResourceOperator."""

from __future__ import annotations

import pennylane.estimator as qre
from pennylane.estimator import ResourceOperator

from .curves import CurveSpec

__all__ = ["ECPointAdd", "point_add"]


class ECPointAdd(ResourceOperator):
    """Reversible affine elliptic-curve point addition.

    Estimates gate resources from first principles using the curve's field
    bit-length ``n = curve.bits`` and lookup window width ``w = window_size``:
    - Schoolbook modular multiplication: ``4 * n**2`` Toffolis, ``8 * n**2`` CNOTs
      (four field multiplications per affine point addition).
    - Binary extended Euclidean modular inversion: ``2 * n**2`` Toffolis,
      ``4 * n**2`` CNOTs, ``2 * n`` X gates.
    - Windowed QROM table lookup: ``3 * (2**w)`` Toffolis and
      ``3 * n * (2**w)`` CNOTs (three lookups per point addition).

    Parameters
    ----------
    curve : CurveSpec
        Elliptic-curve domain parameters.
    window_size : int, optional
        Window width in bits (default 4).
    wires : optional
        Wire labels.
    """

    resource_keys = {"curve", "window_size"}

    def __init__(self, curve: CurveSpec, window_size: int = 4, wires=None):
        if window_size < 1:
            raise ValueError("window_size must be >= 1")
        self.curve = curve
        self.window_size = int(window_size)
        # 5 registers of n bits (x1, y1, x2, y2, ancilla) + 2 carry/flag qubits
        self.num_wires = 5 * curve.bits + 2
        super().__init__(wires=wires)

    @property
    def resource_params(self) -> dict:
        return {"curve": self.curve, "window_size": self.window_size}

    @classmethod
    def resource_rep(cls, curve: CurveSpec, window_size: int = 4):
        num_wires = 5 * curve.bits + 2
        return qre.CompressedResourceOp(
            cls,
            num_wires,
            {"curve": curve, "window_size": int(window_size)},
        )

    @classmethod
    def resource_decomp(cls, curve: CurveSpec, window_size: int = 4, **kwargs):
        n = curve.bits
        w = int(window_size)

        # Schoolbook modular multiplication (4 muls per affine addition): 4 * n^2 Toffolis
        mul_toffoli = 4 * n * n
        mul_cnot = 8 * n * n

        # Binary EEA modular inversion: 2 * n^2 Toffolis, 4 * n^2 CNOTs, 2 * n X gates
        inv_toffoli = 2 * n * n
        inv_cnot = 4 * n * n
        inv_x = 2 * n

        # Windowed QROM table lookup (3 lookups per addition): 3 * 2^w Toffolis
        lookup_toffoli = 3 * (1 << w)
        lookup_cnot = 3 * n * (1 << w)

        total_toffoli = mul_toffoli + inv_toffoli + lookup_toffoli
        total_cnot = mul_cnot + inv_cnot + lookup_cnot

        return [
            qre.GateCount(qre.Toffoli.resource_rep(), total_toffoli),
            qre.GateCount(qre.CNOT.resource_rep(), total_cnot),
            qre.GateCount(qre.X.resource_rep(), inv_x),
        ]


def point_add(curve: CurveSpec, window_size: int = 4, wires=None) -> ECPointAdd:
    """Construct an :class:`ECPointAdd` resource operator."""
    return ECPointAdd(curve=curve, window_size=window_size, wires=wires)
