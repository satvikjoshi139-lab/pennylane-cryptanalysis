# Community Demo Submission

1. **Name**: Satvik Joshi
2. **Affiliation**: Independent Researcher
3. **Title**: pennylane-cryptanalysis — Resource benchmarking for post-quantum cryptanalysis primitives
4. **Abstract**: A standalone PennyLane plugin that provides reproducible resource estimates for the circuits underlying two active areas of post-quantum cryptanalysis research: elliptic-curve discrete-log attacks (paper #49) and hybrid quantum-classical lattice attacks (paper #50). Circuits are expressed as native `ResourceOperator` subclasses and estimated through `pennylane.estimator`.
5. **Relevant links**:
   - Repo: https://github.com/satvikjoshi139-lab/pennylane-cryptanalysis
   - Calibration: `docs/CALIBRATION.md`
   - Roadmap: `docs/ROADMAP.md`
6. **Dependencies**: PennyLane 0.45.1, Python 3.10+, numpy.

## What this demo shows
- `ECDLP_attack("secp256k1", window_size=w)` returns a `pennylane.estimator.Resources` object derived from first-principles gate decomposition — no hardcoded numbers.
- Window-size sweep produces Toffoli counts within 0.315x–2.517x of the paper #49 reference (~40M Toffolis) across `w=1,2,4,8`.
- `docs/CALIBRATION.md` documents the calibration honestly, including the schoolbook multiplier assumption behind the Toffoli count.
- A reversible ECC point-addition circuit is validated against a 5-bit toy curve test vector using QNode simulation.

## What this demo does not claim
- It does not break ECDLP or any post-quantum scheme.
- Mojo extension source ships but is not built in v0.1; the migration to Mojo 1.2.0 import paths is tracked in `docs/ROADMAP.md`.
- The Rust extension ships pre-built; manual rebuild via `[rust]` extra is documented in README.

## Verification summary
- Python + PennyLane estimator: PASSED on win32 and linux.
- Rust fallback behavior: PASSED (`RuntimeError` path verified with the compiled `.pyd` renamed).
- `pytest`: 16 passed, 2 skipped.
