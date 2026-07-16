"""Isolated solve worker: read ASMT from stdin, solve, write solved ASMT to stdout.

Run as ``python -m pyondsel._worker``. It exists so a NATIVE CRASH in OndselSolver (a segfault on an
ill-posed model) kills only this short-lived subprocess, not the caller. The parent (SubprocessSolver)
reads this process's exit code + streams and raises a clean SolveError. A clean input error still
exits non-zero with a recognizable prefix on stderr so the parent can distinguish it.

Protocol: stdin = raw ASMT model text (bytes, utf-8); on success stdout = solved ASMT text and exit
0; on a handled error, stderr = "<KIND>: <message>" and a non-zero exit; on a native crash, the
process dies by signal (no stdout).
"""

import sys

_INPUT_PREFIX = "INPUT_ERROR:"
_SOLVE_PREFIX = "SOLVE_ERROR:"


class SolveWorker:
    """Runs a single ASMT solve, reading stdin and writing stdout (for subprocess isolation)."""

    def run(self) -> int:
        """Solve stdin ASMT to stdout; return a process exit code (0 ok, non-zero on handled error)."""
        from pyondsel.solve_raw import solve_asmt_raw

        asmt_text = sys.stdin.buffer.read().decode("utf-8")
        try:
            solved = solve_asmt_raw(asmt_text)
        except ValueError as exc:
            sys.stderr.write(f"{_INPUT_PREFIX} {exc}")
            return 2
        except Exception as exc:  # noqa: BLE001 - any solver error becomes a SOLVE_ERROR for the parent
            sys.stderr.write(f"{_SOLVE_PREFIX} {exc}")
            return 3
        sys.stdout.buffer.write(solved.encode("utf-8"))
        sys.stdout.buffer.flush()
        return 0


if __name__ == "__main__":
    sys.exit(SolveWorker().run())
