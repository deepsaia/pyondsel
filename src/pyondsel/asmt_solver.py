"""Run a kinematic solve on an ASMT model and parse the solved per-part trajectory.

``AsmtSolver.solve(asmt_text)`` calls the compiled OndselSolver via ``solve_asmt``, then parses the
solved ASMT's TimeSeries into a structured result: the time samples plus, per part, its position and
Bryant (Tait) X-Y-Z angles at each frame. Bryant angles use intrinsic rotation order (1,2,3), i.e.
R = Rx(bx) . Ry(by) . Rz(bz); ``rotation_matrix`` exposes that as a 3x3 for callers that want a pose.
"""

import math

from pyondsel.solve import solve_asmt
from pyondsel.trajectory import PartTrajectory, Trajectory


class AsmtSolver:
    """Solves an ASMT assembly-with-motion model and returns a structured Trajectory."""

    def solve(self, asmt_text: str, timeout: float = 120.0) -> Trajectory:
        """Run the kinematic solve; return the parsed per-part trajectory over the time samples.

        ``timeout`` (seconds) bounds the native solve subprocess; a solve exceeding it raises
        SolveError rather than hanging.
        """
        solved = solve_asmt(asmt_text, timeout=timeout)
        return self._parse(solved)

    def _parse(self, solved: str) -> Trajectory:
        """Parse a solved ASMT's TimeSeries block into a Trajectory.

        OndselSolver's TimeSeries prepends a leading ``Input`` column (the assembly/reference pose)
        before the timed frames. The ``Time`` row labels that column with the text ``Input`` while
        every PartSeries row carries it as a NUMERIC sample, so a naive per-row float filter drops it
        from the times but keeps it in the part rows - shifting every part one frame ahead of its
        time (a full-mechanism motion lag). We instead build a COLUMN MASK from the Time row (the
        column indices that are numeric there) and apply that same mask to every part row, so the
        Input column is dropped consistently and part samples align 1:1 with the time samples.
        """
        lines = solved.splitlines()
        times: list[float] = []
        keep: list[int] = []
        parts: dict[str, PartTrajectory] = {}
        i = 0
        while i < len(lines):
            stripped = lines[i].strip()
            if stripped.startswith("Time\t") or stripped == "Time":
                keep = _numeric_columns(lines[i])
                times = _row_values(lines[i], keep)
            elif stripped.startswith("PartSeries"):
                name = stripped.split("\t", 1)[1].strip() if "\t" in stripped else ""
                rows, i = _collect_named_rows(lines, i + 1, keep)
                parts[name] = _part_trajectory(rows)
                continue
            i += 1
        return Trajectory(times=times, parts=parts)


def _numeric_columns(line: str) -> list[int]:
    """Indices (into the post-label cell list) of the cells that parse as floats.

    Computed once from the Time row so the leading non-numeric ``Input`` column is identified and
    the SAME columns are then read from every part row (keeping samples column-aligned to times).
    """
    cells = line.split("\t")[1:]
    keep: list[int] = []
    for idx, cell in enumerate(cells):
        try:
            float(cell.strip())
        except ValueError:
            continue
        keep.append(idx)
    return keep


def _row_values(line: str, keep: list[int]) -> list[float]:
    """The float values after a row label at the ``keep`` column indices (the timed-frame columns).

    Non-numeric cells at kept indices are skipped defensively; an empty ``keep`` (Time row not seen
    yet) falls back to reading every parseable cell so a malformed stream still yields data.
    """
    cells = line.split("\t")[1:]
    indices = keep if keep else range(len(cells))
    out: list[float] = []
    for idx in indices:
        if idx >= len(cells):
            continue
        try:
            out.append(float(cells[idx].strip()))
        except ValueError:
            continue
    return out


def _collect_named_rows(lines: list[str], start: int,
                        keep: list[int]) -> tuple[dict[str, list[float]], int]:
    """Collect labelled numeric rows (X, Y, Z, Bryantx, ...) until the next section header."""
    rows: dict[str, list[float]] = {}
    i = start
    known = {"X", "Y", "Z", "Bryantx", "Bryanty", "Bryantz",
             "VX", "VY", "VZ", "OmegaX", "OmegaY", "OmegaZ",
             "AX", "AY", "AZ", "AlphaX", "AlphaY", "AlphaZ"}
    while i < len(lines):
        label = lines[i].split("\t", 1)[0].strip()
        if label not in known:
            break
        rows[label] = _row_values(lines[i], keep)
        i += 1
    return rows, i


def _part_trajectory(rows: dict[str, list[float]]) -> PartTrajectory:
    """Build a PartTrajectory from the collected X/Y/Z + Bryant rows."""
    positions = list(zip(rows.get("X", []), rows.get("Y", []), rows.get("Z", [])))
    bryant = list(zip(rows.get("Bryantx", []), rows.get("Bryanty", []), rows.get("Bryantz", [])))
    return PartTrajectory(positions=positions, bryant_angles=bryant)


def rotation_matrix(bryant: tuple[float, float, float]) -> list[list[float]]:
    """3x3 rotation from Bryant X-Y-Z angles (intrinsic order 1,2,3): R = Rx(bx) Ry(by) Rz(bz)."""
    bx, by, bz = bryant
    cx, sx = math.cos(bx), math.sin(bx)
    cy, sy = math.cos(by), math.sin(by)
    cz, sz = math.cos(bz), math.sin(bz)
    rx = [[1.0, 0.0, 0.0], [0.0, cx, -sx], [0.0, sx, cx]]
    ry = [[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]]
    rz = [[cz, -sz, 0.0], [sz, cz, 0.0], [0.0, 0.0, 1.0]]
    return _matmul(_matmul(rx, ry), rz)


def _matmul(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    return [[sum(a[r][k] * b[k][c] for k in range(3)) for c in range(3)] for r in range(3)]
