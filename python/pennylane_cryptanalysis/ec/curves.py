"""Curve parameters and exact classical reference arithmetic.

The classical ``add`` / ``mul`` methods are *reference implementations* used to
generate test vectors for toy curves; they are not part of resource estimation.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache
from typing import Optional, Tuple

Point = Optional[Tuple[int, int]]  # ``None`` is the point at infinity.

__all__ = [
    "Curve",
    "CurveSpec",
    "CURVES",
    "SECP256K1",
    "CURVE25519",
    "P256",
    "get_curve",
    "toy_curve",
]


@dataclass(frozen=True)
class Curve:
    """Elliptic-curve domain parameters.

    Parameters
    ----------
    name : str
        Human-readable curve name.
    p : int
        Field prime.
    a, b : int
        Curve coefficients. Weierstrass: ``y^2 = x^3 + a x + b``.
        Montgomery: ``b y^2 = x^3 + a x^2 + x``.
    n : int
        Order of the base point (0 if unknown).
    gx, gy : int
        Base point coordinates.
    form : str
        ``"weierstrass"`` or ``"montgomery"``.
    """

    name: str
    p: int
    a: int
    b: int
    n: int
    gx: int
    gy: int
    form: str = "weierstrass"

    @property
    def bits(self) -> int:
        """Bit length of the field prime."""
        return self.p.bit_length()

    @property
    def order_bits(self) -> int:
        """Bit length of the base-point order (scalar size)."""
        return self.n.bit_length()

    @property
    def G(self) -> Tuple[int, int]:
        """Base point."""
        return (self.gx, self.gy)

    def is_on_curve(self, P: Point) -> bool:
        """Return True if ``P`` satisfies the curve equation."""
        if P is None:
            return True
        x, y = P
        if self.form == "weierstrass":
            return (y * y - (x**3 + self.a * x + self.b)) % self.p == 0
        if self.form == "montgomery":
            return (self.b * y * y - (x**3 + self.a * x * x + x)) % self.p == 0
        raise ValueError(f"Unknown curve form {self.form!r}")

    def _require_weierstrass(self) -> None:
        if self.form != "weierstrass":
            raise NotImplementedError(
                "Classical reference arithmetic is only implemented for Weierstrass curves."
            )

    def neg(self, P: Point) -> Point:
        """Return ``-P``."""
        self._require_weierstrass()
        return None if P is None else (P[0], (-P[1]) % self.p)

    def add(self, P: Point, Q: Point) -> Point:
        """Affine point addition (handles doubling and infinity)."""
        self._require_weierstrass()
        if P is None:
            return Q
        if Q is None:
            return P
        p = self.p
        x1, y1 = P
        x2, y2 = Q
        if x1 == x2 and (y1 + y2) % p == 0:
            return None
        if P == Q:
            lam = (3 * x1 * x1 + self.a) * pow(2 * y1, -1, p) % p
        else:
            lam = (y2 - y1) * pow(x2 - x1, -1, p) % p
        x3 = (lam * lam - x1 - x2) % p
        y3 = (lam * (x1 - x3) - y1) % p
        return (x3, y3)

    def mul(self, k: int, P: Point = None) -> Point:
        """Scalar multiplication ``k * P`` (defaults to the base point)."""
        P = self.G if P is None else P
        if k < 0:
            return self.mul(-k, self.neg(P))
        R: Point = None
        Q: Point = P
        while k:
            if k & 1:
                R = self.add(R, Q)
            Q = self.add(Q, Q)
            k >>= 1
        return R


SECP256K1 = Curve(
    name="secp256k1",
    p=2**256 - 2**32 - 977,
    a=0,
    b=7,
    n=0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141,
    gx=0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
    gy=0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8,
)

P256 = Curve(
    name="P-256",
    p=2**256 - 2**224 + 2**192 + 2**96 - 1,
    a=2**256 - 2**224 + 2**192 + 2**96 - 1 - 3,
    b=0x5AC635D8AA3A93E7B3EBBD55769886BC651D06B0CC53B0F63BCE3C3E27D2604B,
    n=0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551,
    gx=0x6B17D1F2E12C4247F8BCE6E563A440F277037D812DEB33A0F4A13945D898C296,
    gy=0x4FE342E2FE1A7F9B8EE7EB4A7C0F9E162BCE33576B315ECECBB6406837BF51F5,
)

# Montgomery form: y^2 = x^3 + 486662 x^2 + x over GF(2^255 - 19).
# Used for resource estimation (bit sizes) only; tests assert is_on_curve.
CURVE25519 = Curve(
    name="Curve25519",
    p=2**255 - 19,
    a=486662,
    b=1,
    n=2**252 + 27742317777372353535851937790883648493,
    gx=9,
    gy=14781619447589544791020593568409986887264606134616475288964881837755586237401,
    form="montgomery",
)

_REGISTRY = {
    "secp256k1": SECP256K1,
    "p-256": P256,
    "p256": P256,
    "curve25519": CURVE25519,
}


def get_curve(name: str) -> Curve:
    """Look up a built-in curve by (case-insensitive) name."""
    try:
        return _REGISTRY[name.lower()]
    except KeyError:
        raise ValueError(f"Unknown curve {name!r}; choose from {sorted(_REGISTRY)}") from None


def _is_prime(m: int) -> bool:
    if m < 2:
        return False
    i = 2
    while i * i <= m:
        if m % i == 0:
            return False
        i += 1
    return True


@lru_cache(maxsize=None)
def toy_curve(num_bits: int = 6, a: int = 0) -> Curve:
    """Deterministically build a small Weierstrass curve for exact simulation.

    Picks the smallest ``num_bits``-bit prime ``p``, the smallest ``b`` giving a
    non-singular ``y^2 = x^3 + a x + b``, and the point of maximal order as the
    base point (``n`` is that order; it need not be prime).

    Parameters
    ----------
    num_bits : int
        Bit length of the field prime (4 to 10).
    a : int
        Curve coefficient ``a``.

    Returns
    -------
    Curve
    """
    if not 4 <= num_bits <= 10:
        raise ValueError("num_bits must be between 4 and 10")
    p = 1 << (num_bits - 1)
    while not _is_prime(p):
        p += 1
    for b in range(1, p):
        if (4 * a**3 + 27 * b * b) % p == 0:
            continue
        roots: dict = {}
        for y in range(p):
            roots.setdefault(y * y % p, []).append(y)
        pts = [(x, y) for x in range(p) for y in roots.get((x**3 + a * x + b) % p, [])]
        if not pts:
            continue
        probe = Curve(f"toy{num_bits}", p, a, b, 0, *pts[0])
        best, best_order = pts[0], 0
        for pt in pts:
            k, Q = 1, pt
            while Q is not None:
                Q = probe.add(Q, pt)
                k += 1
            if k > best_order:
                best, best_order = pt, k
        if best_order >= 5:
            return replace(probe, n=best_order, gx=best[0], gy=best[1])
    raise RuntimeError("No suitable toy curve found")


CurveSpec = Curve
CURVES = {
    "secp256k1": SECP256K1,
    "p-256": P256,
    "p256": P256,
    "curve25519": CURVE25519,
}
