"""Direct, IN-PROCESS access to the compiled extension's ``solve_asmt``.

This calls OndselSolver in the current process: it is fast, but a native crash on an ill-posed model
will take down the process. It is used by the isolated worker (``pyondsel._worker``); most callers
should use ``pyondsel.solve_asmt`` (subprocess-isolated) instead. Exposed for callers who explicitly
want in-process speed and accept the risk.
"""

from pyondsel._pyondsel import solve_asmt as solve_asmt_raw

__all__ = ["solve_asmt_raw"]
