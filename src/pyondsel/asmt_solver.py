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

    def solve(self, asmt_text: str) -> Trajectory:
        """Run the kinematic solve; return the parsed per-part trajectory over the time samples."""
        solved = solve_asmt(asmt_text)
        return self._parse(solved)

    def _parse(self, solved: str) -> Trajectory:
        """Parse a solved ASMT's TimeSeries block into a Trajectory."""
        lines = solved.splitlines()
        times: list[float] = []
        parts: dict[str, PartTrajectory] = {}
        i = 0
        while i < len(lines):
            stripped = lines[i].strip()
            if stripped.startswith("Time\t") or stripped == "Time":
                times = _row_values(lines[i])
            elif stripped.startswith("PartSeries"):
                name = stripped.split("\t", 1)[1].strip() if "\t" in stripped else ""
                rows, i = _collect_named_rows(lines, i + 1)
                parts[name] = _part_trajectory(rows)
                continue
            i += 1
        return Trajectory(times=times, parts=parts)


def _row_values(line: str) -> list[float]:
    """The float values after a row label (tab-separated), skipping blanks/non-numerics."""
    cells = line.split("\t")[1:]
    out: list[float] = []
    for cell in cells:
        cell = cell.strip()
        if not cell:
            continue
        try:
            out.append(float(cell))
        except ValueError:
            continue
    return out


def _collect_named_rows(lines: list[str], start: int) -> tuple[dict[str, list[float]], int]:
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
        rows[label] = _row_values(lines[i])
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
