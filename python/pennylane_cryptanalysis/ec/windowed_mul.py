"""Windowed elliptic-curve scalar multiplication as a ``pennylane.estimator`` ResourceOperator."""

from __future__ import annotations

import math

import pennylane.estimator as qre
from pennylane.estimator import ResourceOperator

from .curves import CurveSpec
from .point_add import ECPointAdd

__all__ = ["WindowedScalarMul", "windowed_mul"]


class WindowedScalarMul(ResourceOperator):
    """Windowed scalar multiplication ``[k]P`` composing :class:`ECPointAdd`.

    Decomposes a ``curve.order_bits``-bit scalar multiplication into
    ``ceil(curve.order_bits / window_size)`` sequential windowed point additions.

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
        # 5*n + 2 working wires for ECPointAdd plus window_size address wires
        self.num_wires = 5 * curve.bits + 2 + self.window_size
        super().__init__(wires=wires)

    @property
    def resource_params(self) -> dict:
        return {"curve": self.curve, "window_size": self.window_size}

    @classmethod
    def resource_rep(cls, curve: CurveSpec, window_size: int = 4):
        num_wires = 5 * curve.bits + 2 + int(window_size)
        return qre.CompressedResourceOp(
            cls,
            num_wires,
            {"curve": curve, "window_size": int(window_size)},
        )

    @classmethod
    def resource_decomp(cls, curve: CurveSpec, window_size: int = 4, **kwargs):
        num_windows = math.ceil(curve.order_bits / int(window_size))
        return [qre.GateCount(ECPointAdd.resource_rep(curve, int(window_size)), num_windows)]


def windowed_mul(curve: CurveSpec, window_size: int = 4, wires=None) -> WindowedScalarMul:
    """Construct a :class:`WindowedScalarMul` resource operator."""
    return WindowedScalarMul(curve=curve, window_size=window_size, wires=wires)
