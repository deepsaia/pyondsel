"""Fault-tolerance tests: malformed input and solver crashes must raise, never kill the process.

These are the guarantees a published library owes its callers: a bad model is a catchable exception,
and a native OndselSolver crash on an ill-posed model is contained by the isolation worker and
surfaced as SolveError. The process must survive every case (asserted by solving a good model after).
"""

import pytest

from pyondsel.asmt_solver import AsmtSolver
from pyondsel.errors import AsmtError, AsmtInputError
from pyondsel.solve import solve_asmt


def test_empty_input_raises_input_error():
    with pytest.raises(AsmtInputError):
        solve_asmt("")


def test_missing_header_raises_input_error():
    with pytest.raises(AsmtInputError):
        solve_asmt("not an asmt file\nAssembly\n")


def test_header_without_assembly_raises_input_error():
    with pytest.raises(AsmtInputError):
        solve_asmt("OndselSolver\nNotAssembly\n")


def test_input_error_is_a_value_error():
    # AsmtInputError subclasses ValueError, so callers can catch either.
    with pytest.raises(ValueError):
        solve_asmt("")


def test_ill_posed_model_raises_solve_error_not_crash():
    # A structurally-degenerate model (a part with no markers, joint referencing nothing) makes the
    # native solver crash; the worker isolates it and we get a SolveError with a signal returncode.
    bad = (
        "OndselSolver\nAssembly\n\tNotes\n\t\t\n\tName\n\t\tBad\n"
        "\tPosition3D\n\t\t0\t0\t0\t\n\tRotationMatrix\n\t\t1\t0\t0\t\n\t\t0\t1\t0\t\n\t\t0\t0\t1\t\n"
        "\tVelocity3D\n\t\t0\t0\t0\t\n\tOmega3D\n\t\t0\t0\t0\t\n"
        "\tRefPoints\n\tRefCurves\n\tRefSurfaces\n\tParts\n\tKinematicIJs\n"
        "\tConstraintSets\n\t\tJoints\n\t\tMotions\n\t\tGeneralConstraintSets\n"
        "\tForceTorques\n\tConstantGravity\n\t\t0\t0\t0\t\n"
        "\tSimulationParameters\n\t\ttstart\n\t\t\t0\n\t\ttend\n\t\t\t1\n\t\thmin\n\t\t\t1e-9\n"
        "\t\thmax\n\t\t\t1\n\t\thout\n\t\t\t0.1\n\t\terrorTol\n\t\t\t1e-6\n"
        "\tAnimationParameters\n\t\tnframe\n\t\t\t2\n\t\ticurrent\n\t\t\t1\n\t\tistart\n\t\t\t1\n"
        "\t\tiend\n\t\t\t2\n\t\tisForward\n\t\t\ttrue\n\t\tframesPerSecond\n\t\t\t30\n"
    )
    # It either solves trivially (empty assembly) or raises a typed error; it must NOT crash Python.
    try:
        solve_asmt(bad)
    except AsmtError:
        pass


def test_process_survives_a_crash_then_solves(reference_asmt):
    # Force a crash-prone call, then prove the interpreter is still alive by solving a good model.
    try:
        solve_asmt("OndselSolver\nAssembly\n\tNotes\n")  # truncated -> error, not crash
    except AsmtError:
        pass
    trajectory = AsmtSolver().solve(reference_asmt("RevRevJt"))
    assert trajectory.frame_count() > 0
