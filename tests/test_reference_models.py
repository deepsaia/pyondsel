"""Golden solves of the bundled reference mechanisms (from OndselSolver's own examples).

These prove the binding solves real, non-trivial mechanisms and that pre-solved files (the reference
.asmt files carry a saved trajectory) are handled: the binding strips the old series and re-solves.
Each driven mechanism must move (a nonzero orientation sweep on some part).
"""

import pytest

from pyondsel.asmt_solver import AsmtSolver
from pyondsel.solve import solve_asmt

_DRIVEN = ["crank_slider", "fourbar"]
_STATIC = ["RevRevJt", "RevCylJt"]


@pytest.mark.parametrize("name", _DRIVEN + _STATIC)
def test_reference_model_solves(name, reference_asmt):
    trajectory = AsmtSolver().solve(reference_asmt(name))
    assert trajectory.frame_count() > 0
    assert trajectory.parts, "expected at least one part in the trajectory"


@pytest.mark.parametrize("name", _DRIVEN)
def test_driven_mechanism_moves(name, reference_asmt):
    # A motor-driven mechanism must exhibit motion: some part's Bryant-Z sweeps a nonzero range.
    trajectory = AsmtSolver().solve(reference_asmt(name))
    max_sweep = 0.0
    for part in trajectory.parts.values():
        if part.bryant_angles:
            zs = [b[2] for b in part.bryant_angles]
            max_sweep = max(max_sweep, max(zs) - min(zs))
    assert max_sweep > 1.0, f"{name} did not move (max Bryant-Z sweep {max_sweep})"


def test_pre_solved_file_is_handled_not_rejected(reference_asmt):
    # The reference files already contain a solved TimeSeries; solving must strip + re-solve, not
    # error on the trailing series blocks.
    solved = solve_asmt(reference_asmt("crank_slider"))
    assert "PartSeries" in solved  # produced a fresh trajectory


def test_solve_is_deterministic(reference_asmt):
    a = AsmtSolver().solve(reference_asmt("fourbar"))
    b = AsmtSolver().solve(reference_asmt("fourbar"))
    assert a.frame_count() == b.frame_count()
    part = next(iter(a.parts))
    assert a.parts[part].positions == b.parts[part].positions


@pytest.mark.parametrize("name", _DRIVEN)
def test_part_frames_align_to_time_samples(name, reference_asmt):
    # OndselSolver's TimeSeries prepends a leading "Input" column (the assembly/reference pose)
    # before the timed frames. The Time row labels that column with text ("Input") while each part
    # row carries it as a numeric sample; a naive per-row float filter would keep it in the part
    # rows only, leaving every part ONE FRAME AHEAD of its time sample. The parser drops the Input
    # column consistently via a Time-row column mask, so each part has exactly as many samples as
    # there are time samples (no off-by-one motion lag).
    trajectory = AsmtSolver().solve(reference_asmt(name))
    n = len(trajectory.times)
    assert n > 1
    for path, part in trajectory.parts.items():
        assert part.frame_count() == n, (
            f"{name}:{path} has {part.frame_count()} frames for {n} time samples")
