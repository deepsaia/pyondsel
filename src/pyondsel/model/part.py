"""A rigid body in the mechanism: a pose, mass properties, and its markers.

A Part carries its world/assembly-frame position + orientation, a principal mass marker (mass,
density, principal moments of inertia at the mass centre), and the named markers joints attach to.
Ground the part by adding it to the assembly and joining it with a FixedJoint (or by giving the
assembly a marker and a grounding joint). Value object; ``AsmtModel`` serializes it. Mass and inertia
matter: the solver needs physically consistent values or it can fail on an ill-posed model.
"""

from dataclasses import dataclass, field

from pyondsel.model.marker import Marker

Vec3 = tuple[float, float, float]
Mat3 = tuple[Vec3, Vec3, Vec3]

_IDENTITY: Mat3 = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))


@dataclass
class Part:
    """A rigid body: pose + mass properties + markers."""

    name: str
    position: Vec3 = (0.0, 0.0, 0.0)
    rotation: Mat3 = field(default=_IDENTITY)
    mass: float = 1.0
    density: float = 1.0
    # Principal moments of inertia (Ixx, Iyy, Izz) about the mass-marker frame.
    moments_of_inertia: Vec3 = (1.0, 1.0, 1.0)
    # The mass centre (principal mass marker) position in this part's local frame.
    mass_center: Vec3 = (0.0, 0.0, 0.0)
    markers: list[Marker] = field(default_factory=list)

    def add_marker(self, marker: Marker) -> Marker:
        """Attach ``marker`` to this part and return it (for fluent authoring)."""
        self.markers.append(marker)
        return marker
