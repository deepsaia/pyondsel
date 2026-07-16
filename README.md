# pyondsel

Python bindings for [OndselSolver](https://github.com/Ondsel-Development/OndselSolver), the
multibody kinematics / dynamics (MBD) engine from FreeCAD 1.0's Assembly workbench.

pyondsel is a thin, open wrapper: its interchange is OndselSolver's **native ASMT** text format (the
same `.asmt` files FreeCAD reads and writes), so anything you can express in ASMT you can solve here,
and anything the solver emits you get back verbatim. A small structured layer on top parses the
solved trajectory into plain Python objects.

## Install

```bash
uv pip install -e .        # or: pip install -e .
```

Builds the vendored OndselSolver C++ (under `extern/OndselSolver`, LGPL-2.1) into a single extension
module via scikit-build-core + pybind11. Requires a C++17 compiler and CMake >= 3.18.

## Use

Raw, native ASMT in and out (the open format; nothing hidden):

```python
from pyondsel import solve_asmt

solved_text = solve_asmt(open("crank_slider.asmt").read())   # runs the kinematic solve
```

Structured trajectory (times + per-part position and Bryant X-Y-Z angles per frame):

```python
from pyondsel import AsmtSolver

traj = AsmtSolver().solve(open("fourbar.asmt").read())
for t, name, part in ((t, n, p) for n, p in traj.parts.items() for t in [traj.times]):
    ...
piston = traj.parts["/Assembly1/Part3"]
print(piston.positions[0], piston.bryant_angles[0])
```

## Format

The ASMT format is OndselSolver's own; see `extern/OndselSolver/testapp/*.asmt` for reference models
(crank_slider, fourbar, RevRevJt, Gears, rackPinion, camfollower, ...). pyondsel does not invent a
format: it speaks ASMT so models are portable between pyondsel, FreeCAD, and the upstream solver.

## License

pyondsel's own code is provided as-is; the vendored OndselSolver is LGPL-2.1 (see
`extern/OndselSolver/LICENSE`). Building it in makes distributed binaries subject to LGPL terms.
