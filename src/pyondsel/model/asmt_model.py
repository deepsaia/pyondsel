"""Build an ASMT assembly-with-motion model in Python and serialize / solve it.

This is pyondsel's authoring API: assemble ``Part`` / ``Marker`` / ``Joint`` / ``Motion`` objects,
call ``to_asmt()`` for OndselSolver's native text (portable to FreeCAD), or ``solve()`` for a
structured ``Trajectory``. The serializer emits exactly the tab-indented ASMT the solver parses;
motion expressions use the accepted ``2.0*pi*time`` form (no legacy ``d`` suffix). One class owns the
model + its serialization; the value objects it holds live in sibling modules.
"""

from dataclasses import dataclass, field

from pyondsel.asmt_solver import AsmtSolver
from pyondsel.asmt_writer import AsmtWriter
from pyondsel.model.joint import Joint
from pyondsel.model.marker import Marker
from pyondsel.model.motion import Motion
from pyondsel.model.part import Part
from pyondsel.model.simulation import Simulation
from pyondsel.trajectory import Trajectory

Vec3 = tuple[float, float, float]
Mat3 = tuple[Vec3, Vec3, Vec3]

_HEADER = "OndselSolver"


@dataclass
class AsmtModel:
    """A full ASMT model: ground markers, parts, joints, motions, and simulation parameters."""

    name: str = "Assembly"
    ground_markers: list[Marker] = field(default_factory=list)
    parts: list[Part] = field(default_factory=list)
    joints: list[Joint] = field(default_factory=list)
    motions: list[Motion] = field(default_factory=list)
    gravity: Vec3 = (0.0, 0.0, 0.0)
    simulation: Simulation = field(default_factory=Simulation)

    def add_ground_marker(self, marker: Marker) -> Marker:
        """Add an assembly-level (ground) marker; returns it. Its path is /<name>/<marker>."""
        self.ground_markers.append(marker)
        return marker

    def add_part(self, part: Part) -> Part:
        """Add a part; returns it."""
        self.parts.append(part)
        return part

    def add_joint(self, joint: Joint) -> Joint:
        """Add a joint; returns it."""
        self.joints.append(joint)
        return joint

    def add_motion(self, motion: Motion) -> Motion:
        """Add a motion driver; returns it."""
        self.motions.append(motion)
        return motion

    def ground_path(self, marker_name: str) -> str:
        """Full ASMT path of an assembly-level marker: /<assembly>/<marker>."""
        return f"/{self.name}/{marker_name}"

    def part_path(self, part_name: str, marker_name: str) -> str:
        """Full ASMT path of a part marker: /<assembly>/<part>/<marker>."""
        return f"/{self.name}/{part_name}/{marker_name}"

    def to_asmt(self) -> str:
        """Serialize the model to OndselSolver's native ASMT text."""
        w = AsmtWriter()
        w.label(0, _HEADER)
        w.label(0, "Assembly")
        # Notes MUST carry a content line: the reader unconditionally consumes the line after the
        # "Notes" label as the notes string. Omitting it shifts every following line and crashes.
        w.label(1, "Notes").label(2, "")
        w.label(1, "Name").label(2, self.name)
        _spatial(w, 1, (0.0, 0.0, 0.0), _IDENTITY)
        self._write_ground_refpoints(w)
        w.label(1, "RefCurves")
        w.label(1, "RefSurfaces")
        self._write_parts(w)
        w.label(1, "KinematicIJs")
        self._write_constraint_sets(w)
        w.label(1, "ForceTorques")
        w.label(1, "ConstantGravity").vector(2, self.gravity)
        self._write_simulation(w)
        self._write_animation(w)
        return w.text()

    def solve(self, timeout: float = 120.0) -> Trajectory:
        """Serialize + solve this model (fault-isolated); return the structured trajectory.

        ``timeout`` (seconds) is threaded to the native solve subprocess, so a hung or non-converging
        solve raises SolveError at the bound instead of wedging the caller.
        """
        return AsmtSolver().solve(self.to_asmt(), timeout=timeout)

    def _write_ground_refpoints(self, w: AsmtWriter) -> None:
        w.label(1, "RefPoints")
        for marker in self.ground_markers:
            w.label(2, "RefPoint")
            _spatial_no_vel(w, 3, (0.0, 0.0, 0.0), _IDENTITY)
            w.label(3, "Markers")
            _marker(w, 4, marker)

    def _write_parts(self, w: AsmtWriter) -> None:
        w.label(1, "Parts")
        for part in self.parts:
            self._write_part(w, part)

    def _write_part(self, w: AsmtWriter, part: Part) -> None:
        w.label(2, "Part")
        w.label(3, "Name").label(4, part.name)
        w.label(3, "Position3D").vector(4, part.position)
        w.label(3, "RotationMatrix").matrix(4, part.rotation)
        w.label(3, "Velocity3D").vector(4, (0.0, 0.0, 0.0))
        w.label(3, "Omega3D").vector(4, (0.0, 0.0, 0.0))
        w.label(3, "FeatureOrder")
        self._write_mass_marker(w, part)
        w.label(3, "RefPoints")
        for marker in part.markers:
            w.label(4, "RefPoint")
            _spatial_no_vel(w, 5, (0.0, 0.0, 0.0), _IDENTITY)
            w.label(5, "Markers")
            _marker(w, 6, marker)
        w.label(3, "RefCurves")
        w.label(3, "RefSurfaces")

    def _write_mass_marker(self, w: AsmtWriter, part: Part) -> None:
        w.label(3, "PrincipalMassMarker")
        w.label(4, "Name").label(5, "MassMarker")
        w.label(4, "Position3D").vector(5, part.mass_center)
        w.label(4, "RotationMatrix").matrix(5, _IDENTITY)
        w.label(4, "Mass").scalar(5, part.mass)
        w.label(4, "MomentOfInertias").vector(5, part.moments_of_inertia)
        w.label(4, "Density").scalar(5, part.density)

    def _write_constraint_sets(self, w: AsmtWriter) -> None:
        w.label(1, "ConstraintSets")
        w.label(2, "Joints")
        for joint in self.joints:
            w.label(3, joint.asmt_block())
            w.label(4, "Name").label(5, joint.name)
            w.label(4, "MarkerI").label(5, joint.marker_i)
            w.label(4, "MarkerJ").label(5, joint.marker_j)
            # Coupling/relational joints write extra scalars (gear radii, screw pitch, ...) after
            # their markers, in the order the ASMT parser reads them.
            for label, value in joint.extra_fields():
                w.label(4, label).scalar(5, value)
        w.label(2, "Motions")
        for motion in self.motions:
            block, tag = motion.asmt_block()
            w.label(3, block)
            w.label(4, "Name").label(5, motion.name)
            w.label(4, "MotionJoint").label(5, f"/{self.name}/{motion.joint}")
            w.label(4, tag).label(5, motion.expression)
        w.label(2, "GeneralConstraintSets")

    def _write_simulation(self, w: AsmtWriter) -> None:
        sim = self.simulation
        w.label(1, "SimulationParameters")
        w.label(2, "tstart").scalar(3, sim.t_start)
        w.label(2, "tend").scalar(3, sim.t_end)
        w.label(2, "hmin").scalar(3, sim.h_min)
        w.label(2, "hmax").scalar(3, sim.h_max)
        w.label(2, "hout").scalar(3, sim.h_out())
        w.label(2, "errorTol").scalar(3, sim.error_tol)

    def _write_animation(self, w: AsmtWriter) -> None:
        frames = max(self.simulation.frames, 1) + 1
        w.label(1, "AnimationParameters")
        w.label(2, "nframe").scalar(3, frames)
        w.label(2, "icurrent").scalar(3, 1)
        w.label(2, "istart").scalar(3, 1)
        w.label(2, "iend").scalar(3, frames)
        w.label(2, "isForward").scalar(3, True)
        w.label(2, "framesPerSecond").scalar(3, 30)


_IDENTITY: Mat3 = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))


def _spatial(w: AsmtWriter, level: int, position: Vec3, rotation: Mat3) -> None:
    """Write a spatial container header (Position3D + RotationMatrix + Velocity3D + Omega3D)."""
    w.label(level, "Position3D").vector(level + 1, position)
    w.label(level, "RotationMatrix").matrix(level + 1, rotation)
    w.label(level, "Velocity3D").vector(level + 1, (0.0, 0.0, 0.0))
    w.label(level, "Omega3D").vector(level + 1, (0.0, 0.0, 0.0))


def _spatial_no_vel(w: AsmtWriter, level: int, position: Vec3, rotation: Mat3) -> None:
    """Write a RefPoint's Position3D + RotationMatrix (no velocity fields)."""
    w.label(level, "Position3D").vector(level + 1, position)
    w.label(level, "RotationMatrix").matrix(level + 1, rotation)


def _marker(w: AsmtWriter, level: int, marker: Marker) -> None:
    """Write a Marker block at ``level`` (label 'Marker' + Name + Position3D + RotationMatrix)."""
    w.label(level, "Marker")
    w.label(level + 1, "Name").label(level + 2, marker.name)
    w.label(level + 1, "Position3D").vector(level + 2, marker.position)
    w.label(level + 1, "RotationMatrix").matrix(level + 2, marker.rotation)
