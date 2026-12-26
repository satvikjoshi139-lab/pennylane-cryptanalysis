# Community Demo Submission

1. **Name**: Satvik Joshi
2. **Affiliation**: Independent Researcher
3. **Title**: pennylane-cryptanalysis — Resource benchmarking for post-quantum cryptanalysis primitives
4. **Abstract**: This interactive tutorial walks readers step-by-step through benchmarking the quantum resources required for post-quantum cryptanalysis—covering elliptic-curve discrete-log attacks (https://arxiv.org/abs/2609.05625) and hybrid quantum-classical lattice attacks (https://eprint.iacr.org/2023/1439). Readers build reversible `pennylane.estimator.ResourceOperator` circuits, run `pennylane.estimator.estimate()` across window sizes and lattice dimensions, and verify correctness on a 5-bit toy curve with `default.qubit`.
5. **Relevant links**:
   - Tutorial notebook: https://github.com/satvikjoshi139-lab/pennylane-cryptanalysis/blob/main/examples/demo_cryptanalysis.ipynb
   - Repo: https://github.com/satvikjoshi139-lab/pennylane-cryptanalysis
   - Calibration: https://github.com/satvikjoshi139-lab/pennylane-cryptanalysis/blob/main/docs/CALIBRATION.md
   - Roadmap: https://github.com/satvikjoshi139-lab/pennylane-cryptanalysis/blob/main/docs/ROADMAP.md
6. **Dependencies**: PennyLane 0.45.1, Python 3.11+, numpy, matplotlib.

## What this demo shows
- Step-by-step walkthrough in `examples/demo_cryptanalysis.ipynb` computing `ECDLP_attack("secp256k1", window_size=w)` via `pennylane.estimator.estimate()` from first-principles gate decomposition — no hardcoded numbers.
- Window-size sweep producing Toffoli counts within 0.315x–2.517x of the ~40M Toffoli reference across `w=1,2,4,8`.
- `docs/CALIBRATION.md` documenting the calibration honestly, including the schoolbook multiplier assumption behind the Toffoli count.
- A reversible ECC point-addition circuit validated against a 5-bit toy curve test vector using QNode simulation.

## What this demo does not claim
- It does not break ECDLP or any post-quantum scheme.
- Mojo extension source ships but is not built in v0.1; the migration to Mojo 1.2.0 import paths is tracked in `docs/ROADMAP.md`.
- The Rust extension ships pre-built; manual rebuild via `[rust]` extra is documented in README.

## Verification summary
- Python + PennyLane estimator: PASSED on win32 and linux.
- Rust fallback behavior: PASSED (`RuntimeError` path verified with the compiled `.pyd` renamed).
- `pytest`: 16 passed, 2 skipped.
