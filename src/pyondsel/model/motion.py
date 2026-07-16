"""A driver that prescribes a joint's motion as a function of time.

A Motion drives one joint's free DoF by an expression in the variable ``time``: a ``rotational``
motion prescribes the rotation angle (radians) about the joint Z (RotationalMotion / RotationZ), a
``translational`` motion prescribes the slide distance along Z (TranslationalMotion / TranslationZ).
The expression is OndselSolver's symbolic syntax, e.g. ``2.0*pi*time`` (one turn per unit time),
``0.5*time``, ``sin(time)``. Do NOT use the legacy ``d`` double-suffix (``2.0d*pi*time``); the
current solver ignores it. Value object; ``AsmtModel`` serializes it.
"""

from dataclasses import dataclass

# pyondsel motion kind -> (ASMT block name, the value tag inside it).
KIND_TO_ASMT: dict[str, tuple[str, str]] = {
    "rotational": ("RotationalMotion", "RotationZ"),
    "translational": ("TranslationalMotion", "TranslationZ"),
}


@dataclass
class Motion:
    """A time-driven motion on ``joint`` (by name): ``expression`` is a function of ``time``."""

    name: str
    joint: str
    expression: str
    kind: str = "rotational"

    def asmt_block(self) -> tuple[str, str]:
        """Return (ASMT block name, value tag); raises ValueError on an unknown kind."""
        try:
            return KIND_TO_ASMT[self.kind]
        except KeyError:
            raise ValueError(
                f"unknown motion kind {self.kind!r}; known: {sorted(KIND_TO_ASMT)}") from None

    @staticmethod
    def constant_speed(name: str, joint: str, turns_per_time: float = 1.0) -> "Motion":
        """A rotational motion turning ``turns_per_time`` revolutions per unit time."""
        return Motion(name=name, joint=joint,
                      expression=f"{2.0 * turns_per_time}*pi*time", kind="rotational")
