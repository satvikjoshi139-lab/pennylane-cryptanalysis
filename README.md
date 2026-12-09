# pennylane-cryptanalysis

Resource-estimation toolkit for post-quantum cryptanalysis, built on
`pennylane.estimator`. Standalone community plugin: not affiliated with or
endorsed by Xanadu.

## 1. Description

* **ECDLP (paper #49)**: windowed Shor circuit for elliptic-curve discrete
  logs, calibrated to Häner et al., arXiv:2609.05625 (IonQ, 2026). For
  secp256k1 at window size 16 it reproduces the paper's **1,462 logical qubits
  and ~39.0M Toffolis** (38,993,024). Other curves and window sizes are
  *extrapolations* and are labelled as such in `result.metadata["calibration"]`.
* **LWE (paper #50)**: an *illustrative* hybrid-attack model. The uploaded paper
  ("Galactic quasi-polynomial quantum algorithms for integral and module
  lattices") gives only asymptotic bounds and says its algorithms are not
  practical for ML-KEM / ML-DSA, so this benchmark is **not a reproduction**
  and its numbers are not attack costs.

## 2. Installation

```bash
pip install -e ".[dev]"          # pure Python, no Rust needed
```

Optional Rust LLL/BKZ engine (needs a Rust toolchain, https://rustup.rs):

```bash
pip install maturin
maturin develop --release
python -c "from pennylane_cryptanalysis.lattice import RUST_AVAILABLE; print(RUST_AVAILABLE)"
```

## 3. Quickstart

```python
from pennylane_cryptanalysis import ECDLP_attack, LWE_hybrid_attack
from pennylane_cryptanalysis.ec import SECP256K1

r = ECDLP_attack(SECP256K1)            # window_size=16 (the paper's choice)
print(r.wires, r.toffoli, r.calibration)   # 1462 38993024 haner2026

l = LWE_hybrid_attack(256, 3329, "gaussian")
print(l.wires, l.calibration)          # 3084 illustrative
```

## 4. Versions

PennyLane `>=0.44.0,<0.46.0` (tested with 0.45.1), Python `>=3.11`.

## 5. Notebook reproduction

Notebooks arrive in Phase 4.

## 6. Status

Phases 1 to 3 done. See `docs/MODEL_NOTES.md` for exactly what is calibrated
and what is assumed.

## Mojo extension status
The `[mojo]` extra is experimental. Compilation has been verified on Linux; other platforms may require additional toolchain setup. The base install and `[rust]` extra are unaffected.

## Verification Status (as of 2026-12-08)

| Layer | Status | Verified on | Evidence |
|-------|--------|-------------|----------|
| Python + PennyLane estimator | PASSED | win32 | `pytest` 16 passed, 2 skipped |
| Rust fallback | PASSED | win32 | `test_rust_fallback_message` PASSED |
| Rust extension build | BUILT | win32 | `_rust_engine.pyd` present in `.venv` |
| Mojo extension | NOT-APPLICABLE | win32 | `pip install mojo` / `pip install modular` failed (`No matching distribution` / `ResolutionImpossible`) |
| Pixi wheel | FAILED | win32 | `pixi install` failed (`pixi-build` preview flag required) |

The Rust extension ships pre-built. `pip install -e ".[rust]"` installs maturin for manual rebuilds via `maturin develop`; it does not auto-compile on install.

## Verification Status (as of 2026-12-08)

This project is submitted as a **2-language toolkit** (Python + Rust on Windows). The Mojo extension ships as source and is tracked for future Linux verification — see `docs/ROADMAP.md`.

| Layer | win32 (native) | linux (WSL2 Ubuntu 22.04) | Evidence |
|-------|----------------|---------------------------|----------|
| Python + PennyLane estimator | PASSED | PASSED | `pytest` — 16 passed, 2 skipped |
| Rust fallback (`RuntimeError` path) | PASSED | PASSED | `test_rust_fallback_message` PASSED with `_rust_engine.pyd` renamed |
| Rust extension (`_rust_engine`) | BUILT (manual `.pyd`; `[rust]` extra installs maturin for rebuilds) | NOT-ATTEMPTED | `.pyd` present in package |
| Mojo extension (`sampling_kernel`) | NOT-APPLICABLE (no native Windows support in Mojo 1.2.0) | SOURCE-ONLY (Mojo 1.2.0 import migration pending — see ROADMAP) | Not built on any platform in this release |
| Pixi build -> wheel | BUILT (clean rebuild on 2026-12-08, wheel: `dist/pennylane_cryptanalysis-0.1.0-py3-none-any.whl`) | NOT-ATTEMPTED | `pixi install` + `pixi run build` exit 0; wheel `LastWriteTime` today |

### Known limitations

- **Mojo is not built in this release.** The source ships in `mojo/` and requires migration to Mojo 1.2.0 `std.python` imports before it will compile. Tracked in `docs/ROADMAP.md` as v0.2 work.
- **`[rust]` extra is for manual rebuilds only.** The wheel ships a pre-built `_rust_engine.pyd`. Running `pip install -e ".[rust]"` installs maturin but does not auto-invoke a build; run `maturin develop` to rebuild from source.
- **Pixi build on win32 does not compile Mojo.** Mojo compilation requires a Linux environment (WSL2 works). See `docs/WSL_MOJO.md`.
