# Vendored dependency: OndselSolver

`extern/OndselSolver/` is a vendored copy of the OndselSolver C++ multibody / kinematics library
(the engine behind FreeCAD 1.0's Assembly workbench).

- Upstream: https://github.com/Ondsel-Development/OndselSolver
- License: LGPL-2.1 (see `extern/OndselSolver/LICENSE`)
- Vendored from the tip of `main` (upstream ships no semver release tags).

Only the library sources are vendored + built into the `_pyondsel` extension (see the top-level
`CMakeLists.txt`, which globs `extern/OndselSolver/OndselSolver/*.cpp`). The upstream `testapp/`
(demo data), `tests/`, and `OndselSolverMain/` are excluded from version control (see `.gitignore`);
a few small reference models are copied into `tests/data/` for pyondsel's own tests.

## Upgrading

To pick up upstream fixes/features: replace `extern/OndselSolver/OndselSolver` (and CMakeLists if the
file list changed) with a newer checkout, update the pinned commit above, and rebuild. Because
pyondsel binds at the ASMT text level (not a fixed C++ API), new solver capabilities are reachable by
emitting the corresponding ASMT blocks, with no binding changes.
