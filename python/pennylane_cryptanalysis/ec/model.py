"""Paper-calibrated cost model for the ECDLP (Shor) circuit.

Source of the calibration
-------------------------
Häner et al. (IonQ), "Computing 256-bit elliptic curve discrete logarithms in
26 days on a fault-tolerant trapped-ion quantum computer with 20,000 qubits",
arXiv:2609.05625 (Sept 2026), which optimises the circuits of Schrottenloher.
For secp256k1 the paper reports:

* window size ``w = 16`` and 28 windowed point additions
  (2 scalars x ceil(256/16) = 32 windows, minus 3 dropped windows that are
  handled by classical post-processing, minus 1 replaced by a direct lookup);
* about 1.196e6 Toffolis per point addition (excluding table lookups);
* 3 table lookups of size 2**16 per point addition;
* total ``28 * (1.196e6 + 3 * 2**16) ~= 39.0e6`` Toffolis;
* 1,462 logical qubits, including the 16 window qubits.

What is calibrated and what is not
----------------------------------
``HANER_2026`` reproduces the paper numbers for **secp256k1 at w = 16**.
Everything else (other window sizes, other curves) is an EXTRAPOLATION made
with the simple rules below and is flagged as such in the results:

* point additions: ``2*ceil(n_scalar/w) - 4`` (the paper's -3 / -1 savings are
  assumed to carry over unchanged);
* per-addition Toffolis scale as ``(n/256)**2`` (binary-gcd inversion and
  multiplication are quadratic in the bit size);
* lookup Toffolis are ``2**w`` per lookup;
* logical qubits are ``qubit_coeff * n + qubit_offset + w``. The split between
  the 5n term and the constant is FITTED so that n = 256, w = 16 gives 1,462;
  the paper does not state such a formula.

The paper's secp256k1 numbers also rely on its pseudo-Mersenne prime. For other
curves the extrapolation probably UNDERESTIMATES the cost.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

__all__ = ["EcdlpModel", "HANER_2026"]


@dataclass(frozen=True)
class EcdlpModel:
    """Parameters of the windowed-point-addition ECDLP cost model.

    Attributes
    ----------
    point_add_toffoli_ref : int
        Toffolis per point addition at ``ref_bits`` (excluding lookups).
    ref_bits : int
        Field size the reference value belongs to.
    ref_window : int
        Window size of the reference circuit.
    lookups_per_add : int
        Table lookups per point addition.
    lookup_toffoli_per_entry : float
        Toffolis per table entry in one lookup (paper: ``2**w`` per lookup).
    dropped_windows : int
        Windows removed in favour of classical post-processing.
    direct_lookup_windows : int
        Point additions replaced by a direct table lookup.
    qubit_coeff, qubit_offset : float
        ``logical_qubits = qubit_coeff * n + qubit_offset + w`` (fitted).
    cnot_per_toffoli : float
        CNOTs emitted per Toffoli. The paper counts Toffolis only, so 0.
    reference : str
        Citation string stored in result metadata.
    """

    point_add_toffoli_ref: int = 1_196_000
    ref_bits: int = 256
    ref_window: int = 16
    lookups_per_add: int = 3
    lookup_toffoli_per_entry: float = 1.0
    dropped_windows: int = 3
    direct_lookup_windows: int = 1
    qubit_coeff: float = 5.0
    qubit_offset: float = 166.0
    cnot_per_toffoli: float = 0.0
    reference: str = "Haner et al., arXiv:2609.05625 (2026)"

    def point_add_toffoli(self, num_bits: int) -> int:
        """Toffolis of one point addition's arithmetic (no lookups)."""
        return int(round(self.point_add_toffoli_ref * (num_bits / self.ref_bits) ** 2))

    def num_point_additions(self, scalar_bits: int, window_size: int) -> int:
        """Total windowed point additions for the double-scalar multiplication."""
        windows = -(-scalar_bits // window_size)
        return max(1, 2 * windows - self.dropped_windows - self.direct_lookup_windows)

    def lookup_toffoli(self, window_size: int) -> int:
        """Toffolis of a single table lookup with ``window_size`` address bits."""
        return int(round(self.lookup_toffoli_per_entry * 2**window_size))

    def logical_qubits(self, num_bits: int, window_size: int) -> int:
        """Logical qubits of the full circuit."""
        return int(round(self.qubit_coeff * num_bits + self.qubit_offset)) + window_size

    def is_calibrated(self, curve_name: str, num_bits: int, window_size: int) -> bool:
        """True only for the exact configuration the paper reports."""
        return (
            curve_name.lower() == "secp256k1"
            and num_bits == self.ref_bits
            and window_size == self.ref_window
        )

    def total_toffoli(self, num_bits: int, scalar_bits: int, window_size: int) -> int:
        """Closed-form Toffoli total (used for cross-checks in tests)."""
        per_add = self.point_add_toffoli(num_bits) + self.lookups_per_add * self.lookup_toffoli(
            window_size
        )
        return self.num_point_additions(scalar_bits, window_size) * per_add


HANER_2026 = EcdlpModel()
