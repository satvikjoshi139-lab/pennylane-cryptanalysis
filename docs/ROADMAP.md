# Roadmap

## v1 (current)
- Pure-Python resource estimation on top of `pennylane.estimator`.
- Optional Rust BKZ/LLL engine (`[rust]` extra); never required.

## Future (NOT in v1)

### Mojo sampling kernel
Planned as an optional extra: `pip install pennylane-cryptanalysis[mojo]`.

Rationale for deferring: Mojo's Python interoperability is still in beta.
Shipping it now would jeopardize the plugin's stability before community
adoption. No Mojo code, dependency or CI step exists in v1.

### Core PennyLane integration
Explicitly out of scope for v1. This is a standalone community plugin; no
changes to or PRs against the core `pennylane` repository.

### Pixi
If multi-toolchain (Python + Rust) reproducibility becomes painful, evaluate
Pixi as a v2 improvement.

### v0.1 (current release) — 2-language toolkit
- Python + PennyLane estimator: shipped, tested.
- Rust extension: shipped (pre-built `.pyd`, manual rebuild path).
- Mojo extension: **source only**. Not built in v0.1.

### v0.2 planned — Mojo build on Linux

Status: BLOCKED. Mojo 1.2.0 changed Python-interop import paths (`from python import ...` -> `from std.python import ...`). The current `mojo/sampling_kernel.mojo` still uses pre-1.0 imports and fails to compile with:

```text
error: unable to locate module 'python'
error: unable to locate module 'random'
```

Required work:
1. Migrate imports to `std.python` and `std.python.bindings`.
2. Verify `randn` availability in `std.random` or replace with deterministic sampling.
3. Rebuild with `mojo build --emit shared-lib` inside WSL2 Ubuntu.
4. Add a Linux-targeted pixi environment for CI.

### v0.3 planned — community core integration
- Propose `pennylane-cryptanalysis` to PennyLane Labs if community adoption justifies it. Not a v0.1 goal.
