"""Serialize an ASMT model tree to OndselSolver's native tab-indented text format.

ASMT is a line-oriented, tab-indented tree: a label line at indent N, its value(s) on following
lines at indent N+1 (scalars, whitespace-separated vectors, or nested blocks). This writer owns that
lexical format in ONE place so the authoring API (AsmtModel and friends) stays declarative. Matches
the format OndselSolver reads/writes (see extern/OndselSolver/testapp/*.asmt); keeping it faithful is
what lets pyondsel models load in FreeCAD and vice versa.
"""


class AsmtWriter:
    """Accumulates tab-indented ASMT lines; the building block every serializer writes through."""

    def __init__(self) -> None:
        self._lines: list[str] = []

    def label(self, level: int, text: str) -> "AsmtWriter":
        """Write a label (or any single token line) at ``level`` tabs of indentation."""
        self._lines.append("\t" * level + text)
        return self

    def scalar(self, level: int, value: object) -> "AsmtWriter":
        """Write a scalar value line at ``level`` (numbers via repr for full precision)."""
        self._lines.append("\t" * level + _fmt(value))
        return self

    def vector(self, level: int, values: object) -> "AsmtWriter":
        """Write a tab-separated numeric row (with a trailing tab, as OndselSolver emits)."""
        cells = "\t".join(_fmt(v) for v in values)  # type: ignore[union-attr]
        self._lines.append("\t" * level + cells + "\t")
        return self

    def matrix(self, level: int, rows: object) -> "AsmtWriter":
        """Write a 3x3 (or NxM) matrix as consecutive vector rows at ``level``."""
        for row in rows:  # type: ignore[union-attr]
            self.vector(level, row)
        return self

    def text(self) -> str:
        """The accumulated ASMT text (newline-joined, trailing newline)."""
        return "\n".join(self._lines) + "\n"


def _fmt(value: object) -> str:
    """Format a value for ASMT: floats/ints in full round-trip precision, strings verbatim."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return repr(value)
    if isinstance(value, int):
        return str(value)
    return str(value)
