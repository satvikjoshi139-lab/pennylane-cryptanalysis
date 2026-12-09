from python import PythonObject
from python.bindings import PythonModuleBuilder
from random import randn


def discrete_gaussian_sample(dim: Int) -> PythonObject:
    var out = PythonObject([])
    for _ in range(dim):
        out.append(randn())
    return out


@export
def PyInit_sampling_kernel() abi("C") -> PythonObject:
    var b = PythonModuleBuilder("sampling_kernel")
    b.def_function[discrete_gaussian_sample](
        "discrete_gaussian_sample",
        docstring="Sample a dim-dimensional discrete Gaussian vector.",
    )
    return b.finalize()
