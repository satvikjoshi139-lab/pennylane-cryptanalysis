# Building the Mojo extension (Linux / WSL2)

The Mojo extension is **not built in v0.1**. This document describes the intended build path for contributors who want to complete the migration.

## Prerequisites
- WSL2 with Ubuntu 22.04 (or a native Linux machine)
- Pixi installed inside WSL
- Mojo 1.2.0 or later (install via `pixi add mojo` in a Modular-channel environment)

## Known blocker
`mojo/sampling_kernel.mojo` uses pre-1.0 imports:
```mojo
from python import PythonObject
from python.bindings import PythonModuleBuilder
```
Mojo 1.2.0 requires:
```mojo
from std.python import PythonObject
from std.python.bindings import PythonModuleBuilder
```

## Migration checklist (contributor task)
1. Update the imports in `mojo/sampling_kernel.mojo`.
2. Verify `randn` from `random` — may need `std.random` or a deterministic fallback.
3. Build:
   ```bash
   mojo build --emit shared-lib mojo/sampling_kernel.mojo \
     -o python/pennylane_cryptanalysis/sampling_kernel.so
   ```
4. Verify:
   ```bash
   python -c "from pennylane_cryptanalysis.lattice.sampling import discrete_gaussian_sample, MOJO_AVAILABLE; print(MOJO_AVAILABLE); print(discrete_gaussian_sample(4))"
   ```
5. Note: the WSL-built `.so` is NOT loadable by native Windows Python. Only use it inside WSL.
