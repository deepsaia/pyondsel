"""Simulation + animation parameters: the time span and how many frames the solve records.

``t_start``/``t_end`` bound the simulation time; ``frames`` sets how many evenly spaced samples the
trajectory records (the animation grid). ``h_out`` is derived so the output cadence matches
``frames`` over the span, giving exactly ``frames`` samples in the result (no adaptive-grid mismatch).
Value object; ``AsmtModel`` serializes it.
"""

from dataclasses import dataclass


@dataclass
class Simulation:
    """Time span + recorded frame count for a solve."""

    t_start: float = 0.0
    t_end: float = 1.0
    frames: int = 100
    h_min: float = 1.0e-9
    h_max: float = 1.0
    error_tol: float = 1.0e-6

    def h_out(self) -> float:
        """Output step so the span yields ``frames`` samples (guards frames <= 0)."""
        n = max(self.frames, 1)
        span = self.t_end - self.t_start
        return span / n if span > 0 else 1.0
