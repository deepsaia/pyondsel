"""A joint constraining two markers, named by OndselSolver's ASMT joint kinds.

Each joint couples two markers (``marker_i``/``marker_j``, full ASMT paths like ``/Asm/Part/mkr``)
under a kind that maps to an ASMT joint block: ``fixed`` (FixedJoint, grounds/locks), ``revolute``
(1 rotational DoF about the marker Z), ``cylindrical`` (rotate + slide along Z), ``translational``
(slide along Z), ``spherical`` (3 rotational DoF), ``universal``, ``cylspherical``, ``revcylindrical``.
Value object; ``AsmtModel`` serializes it. See the ASMT reference in extern/OndselSolver for the
per-kind marker conventions.
"""

from dataclasses import dataclass

# pyondsel joint kind -> ASMT block name. Every kind maps to an OndselSolver ASMT joint block that
# the (already-compiled) solver's ASMTAssembly parser recognizes, so exposing a new kind is a
# text-writer change only (no C++ rebuild). Grouped: lower pairs, higher pairs (point/line/plane
# contacts), and coupling/relational joints (some carry extra fields - see EXTRA_FIELDS below).
KIND_TO_ASMT: dict[str, str] = {
    # lower pairs
    "fixed": "FixedJoint",
    "revolute": "RevoluteJoint",
    "cylindrical": "CylindricalJoint",
    "translational": "TranslationalJoint",
    "spherical": "SphericalJoint",
    "universal": "UniversalJoint",
    "screw": "ScrewJoint",
    "planar": "PlanarJoint",
    # compound lower pairs
    "cylspherical": "CylSphJoint",
    "revcylindrical": "RevCylJoint",
    "sphspherical": "SphSphJoint",
    "revrevolute": "RevRevJoint",
    # higher pairs (point/line/plane incidence) - a point or line kept on a line or plane
    "point_in_line": "PointInLineJoint",
    "point_in_plane": "PointInPlaneJoint",
    "in_line": "InLineJoint",
    "line_in_plane": "LineInPlaneJoint",
    "in_plane": "InPlaneJoint",
    # coupling / relational joints
    "gear": "GearJoint",
    "rack_pinion": "RackPinionJoint",
    "constant_velocity": "ConstantVelocityJoint",
    "no_rotation": "NoRotationJoint",
    "parallel_axes": "ParallelAxesJoint",
    "perpendicular": "PerpendicularJoint",
    "angle": "AngleJoint",
    "at_point": "AtPointJoint",
    "compound": "CompoundJoint",
}

# Kinds that write EXTRA scalar fields after MarkerI/MarkerJ (the ASMT parser's read* hooks). Each
# maps kind -> [(ASMT label, Joint attribute)]; the writer emits them when the attribute is not None.
EXTRA_FIELDS: dict[str, list[tuple[str, str]]] = {
    "screw": [("Pitch", "pitch")],
    "gear": [("RadiusI", "radius_i"), ("RadiusJ", "radius_j")],
    "rack_pinion": [("PitchRadius", "pitch_radius")],
    "angle": [("TheIzJz", "angle")],
    "in_plane": [("Offset", "offset")],
    "compound": [("DistanceIJ", "distance_ij")],
}


@dataclass
class Joint:
    """A joint of ``kind`` between two markers (by full ASMT path).

    Coupling/relational kinds carry extra scalars (all optional, default None): ``pitch`` (screw),
    ``radius_i``/``radius_j`` (gear), ``pitch_radius`` (rack_pinion), ``angle`` (angle joint),
    ``offset`` (in_plane), ``distance_ij`` (compound). The writer emits only the fields the kind
    declares in EXTRA_FIELDS and only when set.
    """

    name: str
    kind: str
    marker_i: str
    marker_j: str
    pitch: float | None = None
    radius_i: float | None = None
    radius_j: float | None = None
    pitch_radius: float | None = None
    angle: float | None = None
    offset: float | None = None
    distance_ij: float | None = None

    def asmt_block(self) -> str:
        """The ASMT joint block name for this kind; raises ValueError on an unknown kind."""
        try:
            return KIND_TO_ASMT[self.kind]
        except KeyError:
            raise ValueError(
                f"unknown joint kind {self.kind!r}; known: {sorted(KIND_TO_ASMT)}") from None

    def extra_fields(self) -> list[tuple[str, float]]:
        """The (ASMT label, value) rows this joint writes after its markers, in declared order.

        Raises ValueError if the kind requires an extra field that was not supplied.
        """
        rows: list[tuple[str, float]] = []
        for label, attr in EXTRA_FIELDS.get(self.kind, []):
            value = getattr(self, attr)
            if value is None:
                raise ValueError(
                    f"joint {self.name!r} of kind {self.kind!r} needs {attr!r} ({label})")
            rows.append((label, float(value)))
        return rows
