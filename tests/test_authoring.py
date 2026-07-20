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


def _slot_rig(frames: int = 12) -> "pyondsel.AsmtModel":
    """A driven crank whose pin is held on a yoke's slot line by a real point_in_line joint; the
    yoke slides. Exercises a HIGHER-PAIR joint (no coupling law) end to end."""
    m = pyondsel.AsmtModel(name="Slot")
    m.add_ground_marker(pyondsel.Marker("pivot"))
    m.add_ground_marker(pyondsel.Marker("guide"))
    crank = m.add_part(pyondsel.Part(
        "crank", mass=1.0, moments_of_inertia=(0.001, 0.02, 0.02), mass_center=(0.02, 0, 0)))
    crank.add_marker(pyondsel.Marker("hub"))
    crank.add_marker(pyondsel.Marker("pin", position=(0.03, 0, 0)))
    yoke = m.add_part(pyondsel.Part(
        "yoke", mass=1.0, moments_of_inertia=(0.01, 0.01, 0.01), mass_center=(0, 0, 0)))
    yoke.add_marker(pyondsel.Marker("slide"))
    yoke.add_marker(pyondsel.Marker("slot"))
    m.add_joint(pyondsel.Joint(
        "crankPin", "revolute", m.ground_path("pivot"), m.part_path("crank", "hub")))
    m.add_joint(pyondsel.Joint(
        "yokeSlide", "translational", m.ground_path("guide"), m.part_path("yoke", "slide")))
    m.add_joint(pyondsel.Joint(
        "pinInSlot", "point_in_line", m.part_path("crank", "pin"), m.part_path("yoke", "slot")))
    m.add_motion(pyondsel.Motion.constant_speed("spin", "crankPin", 1.0))
    m.simulation = pyondsel.Simulation(t_start=0.0, t_end=1.0, frames=frames)
    return m


def test_point_in_line_joint_serializes_and_solves():
    m = _slot_rig()
    assert "PointInLineJoint" in m.to_asmt()
    yoke = m.solve().parts["/Slot/yoke"]
    xs = [p[0] for p in yoke.positions]
    # crank pin at r=30mm sweeps the yoke +/-30mm horizontally (scotch-yoke motion), no coupling law.
    assert round(max(xs) - min(xs), 3) == 0.06


def test_all_ondsel_joint_kinds_map_to_a_block():
    from pyondsel.model.joint import KIND_TO_ASMT
    # Every declared kind resolves to a non-empty ASMT block the solver's parser recognizes.
    for kind, block in KIND_TO_ASMT.items():
        assert block.endswith("Joint"), f"{kind} -> {block}"
    # The higher pairs + couplings we added are present.
    for kind in ("point_in_line", "point_in_plane", "line_in_plane", "planar", "gear",
                 "rack_pinion", "screw", "angle", "constant_velocity"):
        assert kind in KIND_TO_ASMT


def test_gear_joint_requires_radii_and_emits_them():
    g = pyondsel.Joint("mesh", "gear", "/A/p/mi", "/A/q/mj", radius_i=0.024, radius_j=0.036)
    assert g.extra_fields() == [("RadiusI", 0.024), ("RadiusJ", 0.036)]
    with pytest.raises(ValueError):
        pyondsel.Joint("bad", "gear", "/A/p/mi", "/A/q/mj").extra_fields()
