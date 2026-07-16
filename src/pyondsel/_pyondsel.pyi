"""Type stub for the compiled OndselSolver binding (`_pyondsel`).

The extension is built from C++ (bindings/pyondsel_ext.cpp) and has no inline types; this stub gives
the type checker and callers the signature. ``solve_asmt`` raises ValueError on malformed ASMT and
RuntimeError (surfaced as SolveError by the isolation layer) on a solver failure.
"""


def solve_asmt(asmt_text: str) -> str:
    """Run the kinematic solve on ASMT text; return solved ASMT text (in-process)."""
    ...
