"""A named local coordinate frame on a part (or the assembly), the attachment point for joints.

A Marker is OndselSolver's connection primitive: joints reference two markers (MarkerI/MarkerJ) by
their full path (e.g. ``/Assembly/Part1/hub``). Position is in the owning body's local frame; the
rotation matrix orients the marker (defaults to identity). Value object; ``AsmtModel`` serializes it.
"""

from dataclasses import dataclass, field

Vec3 = tuple[float, float, float]
Mat3 = tuple[Vec3, Vec3, Vec3]

_IDENTITY: Mat3 = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))


@dataclass
class Marker:
    """A named local frame: a position + orientation in its owner's coordinates."""

    name: str
    position: Vec3 = (0.0, 0.0, 0.0)
    rotation: Mat3 = field(default=_IDENTITY)
