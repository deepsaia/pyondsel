# Vendored dependency: OndselSolver

`extern/OndselSolver/` is a vendored copy of the OndselSolver C++ multibody / kinematics library
(the engine behind FreeCAD's Assembly workbench).

- Upstream: https://github.com/FreeCAD/OndselSolver (FreeCAD's maintained fork; the original
  Ondsel-Development repo is archived, so we track FreeCAD's actively maintained version)
- License: LGPL-2.1 (see `extern/OndselSolver/LICENSE`)

Only the library sources are vendored and built into the `_pyondsel` extension (see the top-level
`CMakeLists.txt`, which compiles `extern/OndselSolver/OndselSolver/*.cpp`). The upstream demo data,
tests, and standalone executable are not tracked; a few small reference models are copied into
`tests/data/` for pyondsel's own tests.

## Upgrading

To pick up upstream fixes or features, replace `extern/OndselSolver/OndselSolver` with a newer
checkout (and update `CMakeLists.txt` if the source file list changed), then rebuild. Because
pyondsel binds at the ASMT text level rather than a fixed C++ API, new solver capabilities are
reached by emitting the corresponding ASMT blocks, with no binding changes.
