"""Result wrapper shared by the benchmark entry points."""

from __future__ import annotations

from typing import Any, Dict

__all__ = ["CryptoResources"]


def _first_attr(obj: Any, names: tuple):
    for name in names:
        if hasattr(obj, name):
            val = getattr(obj, name)
            return val() if callable(val) else val
    raise AttributeError(f"{type(obj).__name__} has none of {names}")


class CryptoResources:
    """Thin wrapper around a native ``pennylane.estimator.Resources``.

    Preserves the native object (``.native``; unknown attributes are delegated
    to it, so ``.total_wires`` / ``.total_gates`` / ``.gate_counts`` work) and
    adds the aliases ``.wires``, ``.gates`` and ``.gate_breakdown`` (a dict).
    Use ``.native.gate_breakdown()`` for PennyLane's own formatted breakdown.

    ``metadata["calibration"]`` states how far the numbers can be trusted:

    * ``"haner2026"``: exact configuration reported by the paper;
    * ``"extrapolation"``: same model, outside the reported configuration;
    * ``"illustrative"``: assumed model, not reproduced from any paper.

    Parameters
    ----------
    native : pennylane.estimator.Resources
        Result of ``qre.estimate``.
    metadata : dict, optional
        Parameters of the benchmarked instance.
    """

    def __init__(self, native: Any, metadata: "Dict[str, Any] | None" = None):
        self.native = native
        self.metadata = dict(metadata or {})

    @property
    def wires(self) -> int:
        """Total logical wires (``native.total_wires``)."""
        return _first_attr(self.native, ("total_wires",))

    @property
    def gates(self) -> int:
        """Total gates (``native.total_gates``)."""
        return _first_attr(self.native, ("total_gates",))

    @property
    def gate_breakdown(self) -> Dict[str, int]:
        """Mapping of gate name to count (``native.gate_counts``)."""
        return dict(_first_attr(self.native, ("gate_counts", "gate_types")))

    @property
    def toffoli(self) -> int:
        """Total Toffoli count."""
        return sum(v for k, v in self.gate_breakdown.items() if "Toffoli" in str(k))

    @property
    def calibration(self) -> str:
        """``"haner2026"``, ``"extrapolation"`` or ``"illustrative"``."""
        return self.metadata.get("calibration", "unknown")

    def __getattr__(self, name: str):
        if name in ("native", "metadata") or name.startswith("__"):
            raise AttributeError(name)
        return getattr(self.native, name)

    def __str__(self) -> str:
        return str(self.native)

    def __repr__(self) -> str:
        return (
            f"CryptoResources(wires={self.wires}, gates={self.gates}, "
            f"toffoli={self.toffoli}, calibration={self.calibration!r})"
        )
