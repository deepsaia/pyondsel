"""Exception types for pyondsel.

``AsmtError`` is the base; ``AsmtInputError`` is a malformed model (bad text, missing blocks);
``SolveError`` is a solver failure, including a NATIVE CRASH in the isolated worker (segfault on an
ill-posed model). Keeping these distinct lets callers tell "I gave bad input" from "the solver could
not handle this model" from "the solver crashed".
"""


class AsmtError(Exception):
    """Base class for all pyondsel errors."""


class AsmtInputError(AsmtError, ValueError):
    """The ASMT text is malformed (bad header, missing Assembly block, empty). Also a ValueError."""


class SolveError(AsmtError):
    """The solver failed to solve the model, or crashed (in the isolated worker) on an ill-posed one.

    ``returncode`` is the worker process exit code when the failure was a crash (negative = killed by
    that signal, e.g. -11 for SIGSEGV); None when the solver reported a normal error. ``detail``
    carries the worker's captured stderr/message when available.
    """

    def __init__(self, message: str, *, returncode: int | None = None, detail: str = "") -> None:
        super().__init__(message)
        self.returncode = returncode
        self.detail = detail
