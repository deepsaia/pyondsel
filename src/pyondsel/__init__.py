"""pyondsel: Python bindings for OndselSolver (multibody kinematics / MBD).

Public surface:
- ``AsmtSolver`` - solve an ASMT model into a structured ``Trajectory`` (fault-isolated by default).
- ``solve_asmt`` - raw text-in/text-out solve (runs in an isolated worker; raises on crash).
- ``Trajectory`` / ``PartTrajectory`` - the structured result.
- ``AsmtError`` / ``AsmtInputError`` / ``SolveError`` - the exception hierarchy.

By default solves run in an isolated subprocess so a native solver crash on an ill-posed model
raises ``SolveError`` instead of killing the caller. See the README for the ASMT format + examples.
"""

from pyondsel.asmt_solver import AsmtSolver
from pyondsel.errors import AsmtError, AsmtInputError, SolveError
from pyondsel.solve import solve_asmt
from pyondsel.trajectory import PartTrajectory, Trajectory

__all__ = [
    "AsmtSolver",
    "solve_asmt",
    "Trajectory",
    "PartTrajectory",
    "AsmtError",
    "AsmtInputError",
    "SolveError",
]
