"""The public ``solve_asmt``: fault-isolated ASMT-text-in / solved-ASMT-text-out.

This is the raw text interface most callers reach for. It runs the solve in an isolated worker
subprocess (via SubprocessSolver), so a native OndselSolver crash on an ill-posed model raises
``SolveError`` rather than killing the caller. The worker itself calls the compiled extension's
``solve_asmt`` directly (see ``pyondsel.solve_raw``); do not call that in-process unless you accept
that a crash takes down your process.
"""

from pyondsel.subprocess_solver import SubprocessSolver


def solve_asmt(asmt_text: str, *, timeout: float = 120.0) -> str:
    """Solve an ASMT model (fault-isolated); return solved ASMT text carrying the TimeSeries.

    Raises ``AsmtInputError`` on malformed ASMT, ``SolveError`` if the solver fails or crashes.
    """
    return SubprocessSolver(timeout=timeout).solve(asmt_text)
