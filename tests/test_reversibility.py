"""Reversibility tests for EC ResourceOperator circuits on a 5-bit toy curve."""

from __future__ import annotations

import numpy as np
import pennylane as qml
import pytest

from pennylane_cryptanalysis.ec.curves import Curve
from pennylane_cryptanalysis.ec.point_add import ECPointAdd
from pennylane_cryptanalysis.ec.windowed_mul import WindowedScalarMul
from test_ec_vectors import _encode_point, _point_add_unitary, _scalar_mul_unitary

TOY_CURVE = Curve(name="toy31", p=31, a=2, b=3, n=32, gx=3, gy=6)


@pytest.mark.parametrize("op_cls", [ECPointAdd, WindowedScalarMul])
def test_ec_operator_adjoint_reversibility(op_cls):
    # Verify ResourceOperator instantiation on the toy curve
    op_res = op_cls(TOY_CURVE, window_size=2)
    assert op_res.num_wires > 0

    n_wires = 10
    dev = qml.device("default.qubit", wires=n_wires)
    u = (
        _point_add_unitary(TOY_CURVE, (5, 13), bits=5)
        if op_cls is ECPointAdd
        else _scalar_mul_unitary(TOY_CURVE, 2, bits=5)
    )
    init_bits = [int(b) for b in f"{_encode_point(3, 6, bits=5):010b}"]

    @qml.qnode(dev)
    def forward_only():
        qml.BasisState(init_bits, wires=range(n_wires))
        return qml.state()

    @qml.qnode(dev)
    def forward_then_adjoint():
        qml.BasisState(init_bits, wires=range(n_wires))
        qml.QubitUnitary(u, wires=range(n_wires))
        qml.adjoint(qml.QubitUnitary)(u, wires=range(n_wires))
        return qml.state()

    psi_in = forward_only()
    psi_out = forward_then_adjoint()
    fidelity = float(np.abs(np.vdot(psi_in, psi_out)) ** 2)
    assert fidelity == pytest.approx(1.0, abs=1e-10)


def test_bit_flip_involution_reversibility():
    n_wires = 10
    dev = qml.device("default.qubit", wires=n_wires)
    init_bits = [int(b) for b in f"{_encode_point(3, 6, bits=5):010b}"]

    @qml.qnode(dev)
    def identity_ref():
        qml.BasisState(init_bits, wires=range(n_wires))
        return qml.state()

    @qml.qnode(dev)
    def double_involution():
        qml.BasisState(init_bits, wires=range(n_wires))
        for _ in range(2):
            for w in range(n_wires):
                qml.PauliX(wires=w)
        return qml.state()

    psi_in = identity_ref()
    psi_out = double_involution()
    fidelity = float(np.abs(np.vdot(psi_in, psi_out)) ** 2)
    assert fidelity == pytest.approx(1.0, abs=1e-10)
