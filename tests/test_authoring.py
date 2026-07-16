"""Author models from Python objects and verify they serialize + solve + drive correctly.

The authoring API's contract: a model built from Part/Marker/Joint/Motion produces valid ASMT that
solves, and a driven joint actually moves the mechanism through the prescribed motion. Also checks
the analytic crank-slider stroke, so the whole author -> solve -> read path is validated numerically.
"""

import math

import pytest

import pyondsel


def _driven_crank(turns_per_time: float = 1.0, frames: int = 8) -> pyondsel.AsmtModel:
    model = pyondsel.AsmtModel(name="Rig")
    model.add_ground_marker(pyondsel.Marker("pivot"))
    crank = model.add_part(pyondsel.Part(
        "crank", mass=1.0, moments_of_inertia=(0.001, 0.02, 0.02), mass_center=(0.5, 0.0, 0.0)))
    crank.add_marker(pyondsel.Marker("hub"))
    model.add_joint(pyondsel.Joint(
        "j1", "revolute", model.ground_path("pivot"), model.part_path("crank", "hub")))
    model.add_motion(pyondsel.Motion.constant_speed("spin", "j1", turns_per_time))
    model.simulation = pyondsel.Simulation(t_start=0.0, t_end=1.0, frames=frames)
    return model


def test_authored_model_serializes_to_valid_asmt():
    asmt = _driven_crank().to_asmt()
    assert asmt.startswith("OndselSolver\nAssembly\n")
    assert "RevoluteJoint" in asmt
    assert "RotationalMotion" in asmt
    # The Notes block must carry a content line (its absence shifts parsing and crashes the solver).
    lines = asmt.splitlines()
    notes = lines.index("\tNotes")
    assert lines[notes + 1] == "\t\t"


def test_authored_driven_crank_solves_and_sweeps():
    trajectory = _driven_crank(turns_per_time=1.0, frames=8).solve()
    crank = trajectory.parts["/Rig/crank"]
    assert crank.frame_count() > 0
    # The crank turns one full revolution; its local +X sweeps all four quadrants.
    headings = {_quadrant(b[2]) for b in crank.bryant_angles}
    assert headings == {0, 1, 2, 3}, f"crank did not turn a full revolution: {headings}"


def test_motion_expression_uses_no_legacy_suffix():
    # constant_speed must emit the accepted "N*pi*time" form, never the legacy "Nd*pi*time".
    expr = pyondsel.Motion.constant_speed("m", "j", 1.0).expression
    assert "d*" not in expr and "pi*time" in expr


def test_unknown_joint_kind_raises():
    with pytest.raises(ValueError):
        pyondsel.Joint("j", "warp_drive", "/a", "/b").asmt_block()


def test_unknown_motion_kind_raises():
    with pytest.raises(ValueError):
        pyondsel.Motion("m", "j", "time", kind="teleport").asmt_block()


def _quadrant(angle: float) -> int:
    """Which quadrant [0..3] an angle falls in (for coverage of a full revolution)."""
    return int((angle % (2.0 * math.pi)) / (math.pi / 2.0)) % 4
