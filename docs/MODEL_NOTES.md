# Model notes: what is calibrated and what is assumed

## ECDLP (paper #49)

Source: Häner et al. (IonQ), arXiv:2609.05625, Sept 2026.

| Quantity | Value | Status |
|---|---|---|
| Window size | 16 | from paper |
| Windowed point additions | 28 = 2x16 windows - 3 dropped - 1 direct lookup | from paper |
| Toffolis per point addition (no lookups) | ~1.196e6 | from paper (largest of 100 runs) |
| Lookups per addition | 3, each 2^16 entries | from paper |
| Total Toffolis | 28(1.196e6 + 3*2^16) = 38,993,024 (~39.0M) | from paper |
| Logical qubits | 1,462 (incl. 16 window qubits) | from paper |

Extrapolations (everything outside secp256k1 at w = 16):

* additions = `2*ceil(n/w) - 4`, i.e. the paper's -3 / -1 savings assumed to carry over;
* per-addition Toffolis scale as `(n/256)^2`;
* lookup cost `2^w` Toffolis;
* qubits = `5n + 166 + w`: the 5n / 166 split is FITTED to hit 1,462 and is not
  stated in the paper.

The paper exploits secp256k1's pseudo-Mersenne prime, so other curves are
probably underestimated. Results carry `metadata["calibration"]`.

Only Toffolis are counted (as in the paper). No CNOTs, depth, magic-state or
physical-qubit costs are modelled.

Consequence for the brief: `window_size=4` does NOT give ~40M Toffolis; it
gives ~148M (extrapolated). The U-shaped curve has its minimum at w = 16 and
is visible over roughly w = 4..22, not 1..8.

## LWE (paper #50)

The uploaded paper ("Galactic quasi-polynomial quantum algorithms for integral
and module lattices") contains asymptotic bounds only and states its
algorithms are not practical for ML-KEM / ML-DSA. `LWE_hybrid_attack` is
therefore an ILLUSTRATIVE model: rounds of Gaussian state preparation plus
`dim^2` modular additions, with an assumed round count
`2^(0.25 log2(dim)^2)`. Do not quote its output as an attack cost.

## Rust engine

Self-contained LLL and BKZ (`i64` bases, `f64` Gram-Schmidt, unpruned
Schnorr-Euchner enumeration). Intended for small and moderate sizes; not a
replacement for fplll. Measured on one machine: dim 60 LLL ~2 s, BKZ-20
(10 tours) ~2.5 s on q-ary bases.
