"""Benchmark entry points wrapping ``pennylane.estimator.estimate``."""

from .ecdlp import ECDLP_attack, window_sweep
from .lwe import LWE_hybrid_attack

__all__ = ["ECDLP_attack", "window_sweep", "LWE_hybrid_attack"]
