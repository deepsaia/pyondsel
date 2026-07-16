"""Typed result of a kinematic solve: the time samples and each part's solved trajectory.

Value objects only (no solver logic). ``Trajectory`` holds the shared time vector plus a map of part
long-name -> ``PartTrajectory`` (its position and Bryant X-Y-Z angles at each frame).
"""

from dataclasses import dataclass, field

Vec3 = tuple[float, float, float]


@dataclass
class PartTrajectory:
    """One part's solved pose over time: position + Bryant (Tait) X-Y-Z angles per frame."""

    positions: list[Vec3] = field(default_factory=list)
    bryant_angles: list[Vec3] = field(default_factory=list)

    def frame_count(self) -> int:
        """Number of solved frames (min of the position/angle sample counts)."""
        return min(len(self.positions), len(self.bryant_angles))


@dataclass
class Trajectory:
    """A full kinematic solve result: shared time samples + per-part trajectories."""

    times: list[float] = field(default_factory=list)
    parts: dict[str, PartTrajectory] = field(default_factory=dict)

    def frame_count(self) -> int:
        """Number of time samples in the solve."""
        return len(self.times)
