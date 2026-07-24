# Vendored dependency: OndselSolver

`extern/OndselSolver/` is a vendored copy of the OndselSolver C++ multibody / kinematics library
(the engine behind FreeCAD's Assembly workbench).

- Upstream: https://github.com/FreeCAD/OndselSolver (FreeCAD's maintained fork; the original
  Ondsel-Development repo is archived, so we track FreeCAD's actively maintained version)
- License: LGPL-2.1-only (see `extern/OndselSolver/LICENSE`). The source files carry no per-file
  version notice (each header says "See LICENSE file") and the LICENSE is the bare LGPL-2.1 text,
  so upstream grants exactly 2.1, NOT "or later". pyondsel is labelled `LGPL-2.1-only` to match.
  **When upgrading the vendored copy, re-check this:** if a future upstream adds an SPDX tag or an
  "any later version" notice to its headers, update the label in `pyproject.toml` + `NOTICE.md`.

Only the library sources are vendored and built into the `_pyondsel` extension (see the top-level
`CMakeLists.txt`, which compiles `extern/OndselSolver/OndselSolver/*.cpp`). The upstream demo data,
tests, and standalone executable are not tracked; a few small reference models are copied into
`tests/data/` for pyondsel's own tests.

## Upgrading

To pick up upstream fixes or features, replace `extern/OndselSolver/OndselSolver` with a newer
checkout (and update `CMakeLists.txt` if the source file list changed), then rebuild. Because
pyondsel binds at the ASMT text level rather than a fixed C++ API, new solver capabilities are
reached by emitting the corresponding ASMT blocks, with no binding changes.
