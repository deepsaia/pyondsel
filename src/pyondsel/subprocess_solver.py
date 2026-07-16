"""Fault-isolated solve: run each ASMT solve in a short-lived worker subprocess.

OndselSolver can crash natively (segfault) on an ill-posed model, which would kill the host process
if run in-process. SubprocessSolver runs the solve in ``python -m pyondsel._worker`` so a crash kills
only the worker; it then maps the worker's exit code + streams to a clean exception: a signal death
(negative returncode) or empty output -> SolveError (the solver crashed); a handled INPUT_ERROR ->
AsmtInputError; a handled SOLVE_ERROR -> SolveError. Success returns the solved ASMT text.
"""

import subprocess
import sys

from pyondsel.errors import AsmtInputError, SolveError

_INPUT_PREFIX = "INPUT_ERROR:"
_SOLVE_PREFIX = "SOLVE_ERROR:"


class SubprocessSolver:
    """Solves ASMT text in an isolated worker subprocess; native crashes become SolveError."""

    def __init__(self, timeout: float = 120.0) -> None:
        self._timeout = timeout

    def solve(self, asmt_text: str) -> str:
        """Return solved ASMT text; raise AsmtInputError/SolveError on bad input or solver failure."""
        try:
            proc = subprocess.run(
                [sys.executable, "-m", "pyondsel._worker"],
                input=asmt_text.encode("utf-8"),
                capture_output=True,
                timeout=self._timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise SolveError(f"solve timed out after {self._timeout}s",
                             detail=str(exc)) from exc
        return self._interpret(proc)

    def _interpret(self, proc: subprocess.CompletedProcess) -> str:
        """Map the worker's (returncode, stdout, stderr) to solved text or a typed exception."""
        stderr = proc.stderr.decode("utf-8", "replace").strip()
        if proc.returncode == 0:
            return proc.stdout.decode("utf-8", "replace")
        if proc.returncode == 2 and stderr.startswith(_INPUT_PREFIX):
            raise AsmtInputError(stderr[len(_INPUT_PREFIX):].strip())
        if proc.returncode == 3 and stderr.startswith(_SOLVE_PREFIX):
            raise SolveError(stderr[len(_SOLVE_PREFIX):].strip(), returncode=proc.returncode)
        # No recognizable message + non-zero exit == a native crash (e.g. -11 SIGSEGV) on an ill-posed
        # model. Report it as a SolveError rather than letting a segfault escape.
        signal_note = (f" (worker killed by signal {-proc.returncode})"
                       if proc.returncode < 0 else f" (worker exit {proc.returncode})")
        raise SolveError(
            "the solver crashed on this model" + signal_note
            + "; the model is likely ill-posed (check masses/inertias, DOF, and that the driven "
            "joint's motion is consistent)",
            returncode=proc.returncode, detail=stderr)
