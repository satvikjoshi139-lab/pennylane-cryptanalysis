"""PennyLane plugin for post-quantum cryptanalysis resource benchmarking."""

from .ec import point_add, windowed_mul
from .benchmark import ECDLP_attack, LWE_hybrid_attack

__version__ = "0.1.0"

__all__ = ["point_add", "windowed_mul", "ECDLP_attack", "LWE_hybrid_attack"]
