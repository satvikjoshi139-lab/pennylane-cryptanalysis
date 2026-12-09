"""ILLUSTRATIVE cost coefficients for the LWE benchmark.

These are modelling assumptions, not numbers reproduced from any paper. The
uploaded "Galactic quasi-polynomial quantum algorithms for integral and module
lattices" gives only asymptotic step/qubit bounds and states that its
algorithms are not practical for ML-KEM / ML-DSA parameters, so no concrete
Toffoli formula can be taken from it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

import pennylane.estimator as qre

__all__ = ["LWECostModel", "DEFAULT_LWE_MODEL", "gate_counts_from_toffoli"]


@dataclass(frozen=True)
class LWECostModel:
    """Tunable, illustrative coefficients.

    Attributes
    ----------
    add_coeff : float
        Toffolis of an n-bit modular addition: ``add_coeff * n``.
    gauss_coeff : float
        Toffolis of Gaussian state preparation: ``gauss_coeff * b**2``.
    cnot_per_toffoli : float
        CNOTs emitted per Toffoli.
    qpoly_coeff : float
        Round count ``ceil(2**(qpoly_coeff * log2(dim)**2))`` (an ASSUMED
        quasi-polynomial law; plots built on it reflect this assumption).
    """

    add_coeff: float = 4.0
    gauss_coeff: float = 4.0
    cnot_per_toffoli: float = 2.0
    qpoly_coeff: float = 0.25


DEFAULT_LWE_MODEL = LWECostModel()


def gate_counts_from_toffoli(toffoli: int, model: LWECostModel) -> List[qre.GateCount]:
    """Build the ``GateCount`` list for a Toffoli-dominated primitive."""
    gates: List[qre.GateCount] = []
    if toffoli > 0:
        gates.append(qre.GateCount(qre.Toffoli.resource_rep(), int(toffoli)))
    cnot = int(round(toffoli * model.cnot_per_toffoli))
    if cnot > 0:
        gates.append(qre.GateCount(qre.CNOT.resource_rep(), cnot))
    return gates
