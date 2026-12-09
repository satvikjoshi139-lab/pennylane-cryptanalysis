# ECDLP Resource Calibration Note

**PennyLane version:** `0.45.1`

Comparison of `ECDLP_attack("secp256k1", window_size)` against the paper #49 reference (~1,450 logical qubits, ~40,000,000 Toffoli gates):

| window_size | wires | Toffoli | ratio_to_paper_49 | note |
|-------------|-------|---------|-------------------|------|
| 1           | 1283  | 100664832 | 2.517x          | First-principles `WindowedScalarMul` (`256` windows) |
| 2           | 1284  | 50333184  | 1.258x          | First-principles `WindowedScalarMul` (`128` windows) |
| 4           | 1286  | 25168896  | 0.629x          | First-principles `WindowedScalarMul` (`64` windows) |
| 8           | 1290  | 12607488  | 0.315x          | First-principles `WindowedScalarMul` (`32` windows) |

## Analysis

The largest Toffoli contributor across all four window sizes is **field multiplication** (`4 * n^2 = 262,144` Toffolis per point addition), followed by **modular inversion** (`2 * n^2 = 131,072` Toffolis per point addition), while the **QROM table lookup** (`3 * 2^w`) is negligible for `w <= 8`. All four window sizes (`w = 1, 2, 4, 8`) are within **10x** of the 40M Toffoli reference (ranging from `0.315x` to `2.517x`).
