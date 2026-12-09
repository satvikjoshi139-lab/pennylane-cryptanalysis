"""ECDLP (Shor-style) resource benchmark built on ``pennylane.estimator``."""

from __future__ import annotations

from typing import Iterable, List, Union

import pennylane.estimator as qre

from ..ec.curves import CURVES, CurveSpec, get_curve
from ..ec.point_add import ECPointAdd  # noqa: F401
from ..ec.windowed_mul import WindowedScalarMul

__all__ = ["ECDLP_attack", "window_sweep"]


def ECDLP_attack(
    curve_name: Union[str, CurveSpec],
    window_size: int = 4,
) -> qre.Resources:
    """Estimate quantum resources for a Shor-style ECDLP attack.

    Wraps ``pennylane.estimator.estimate`` on :class:`WindowedScalarMul`
    with no hardcoded resource counts.

    Parameters
    ----------
    curve_name : str or CurveSpec
        Built-in curve name (e.g. ``"secp256k1"``) or :class:`CurveSpec`.
    window_size : int, optional
        Window width in bits (default 4).

    Returns
    -------
    pennylane.estimator.Resources
        Native PennyLane resource estimate.
    """
    curve = get_curve(curve_name) if isinstance(curve_name, str) else curve_name
    if curve.name.lower() in CURVES and isinstance(curve_name, str):
        curve = CURVES[curve_name.lower()]
    mul_op = WindowedScalarMul(curve, window_size)
    return qre.estimate(mul_op)


def window_sweep(
    curve_name: Union[str, CurveSpec],
    windows: Iterable[int] = (1, 2, 4, 8),
) -> List[qre.Resources]:
    """Run :func:`ECDLP_attack` across a sequence of window sizes."""
    return [ECDLP_attack(curve_name, w) for w in windows]
