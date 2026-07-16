"""A joint constraining two markers, named by OndselSolver's ASMT joint kinds.

Each joint couples two markers (``marker_i``/``marker_j``, full ASMT paths like ``/Asm/Part/mkr``)
under a kind that maps to an ASMT joint block: ``fixed`` (FixedJoint, grounds/locks), ``revolute``
(1 rotational DoF about the marker Z), ``cylindrical`` (rotate + slide along Z), ``translational``
(slide along Z), ``spherical`` (3 rotational DoF), ``universal``, ``cylspherical``, ``revcylindrical``.
Value object; ``AsmtModel`` serializes it. See the ASMT reference in extern/OndselSolver for the
per-kind marker conventions.
"""

from dataclasses import dataclass

# pyondsel joint kind -> ASMT block name. The kinds are OndselSolver's own lower-pair joints.
KIND_TO_ASMT: dict[str, str] = {
    "fixed": "FixedJoint",
    "revolute": "RevoluteJoint",
    "cylindrical": "CylindricalJoint",
    "translational": "TranslationalJoint",
    "spherical": "SphericalJoint",
    "universal": "UniversalJoint",
    "cylspherical": "CylSphJoint",
    "revcylindrical": "RevCylJoint",
}


@dataclass
class Joint:
    """A joint of ``kind`` between two markers (by full ASMT path)."""

    name: str
    kind: str
    marker_i: str
    marker_j: str

    def asmt_block(self) -> str:
        """The ASMT joint block name for this kind; raises ValueError on an unknown kind."""
        try:
            return KIND_TO_ASMT[self.kind]
        except KeyError:
            raise ValueError(
                f"unknown joint kind {self.kind!r}; known: {sorted(KIND_TO_ASMT)}") from None
