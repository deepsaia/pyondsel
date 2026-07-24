# pyondsel licensing

pyondsel is licensed under the **GNU Lesser General Public License, version 2.1**
(LGPL-2.1-only). The full text is in `LICENSE`.

The label is `-only`, not `-or-later`: the vendored FreeCAD/OndselSolver source states no license
version in its files (each header says "See LICENSE file") and ships the bare LGPL-2.1 text, so
upstream's grant is exactly 2.1. A recipient may still elect a later version under LGPL section 13,
but that is the recipient's option to exercise, not a grant pyondsel asserts on upstream's behalf.

## Why LGPL

pyondsel statically links [OndselSolver](https://github.com/FreeCAD/OndselSolver), which
is LGPL-2.1. Distributing a combined work that includes LGPL code carries the LGPL's terms, so
pyondsel adopts the same license. This keeps the relink right intact for users and is the standard,
compliant choice for a wrapper of an LGPL library.

## What this means for you

- You may use pyondsel in open or proprietary software (LGPL permits linking from any application).
- If you redistribute pyondsel (or a binary built from it), preserve this license and the vendored
  OndselSolver source (shipped under `extern/`), so recipients retain the right to relink against a
  modified OndselSolver, as LGPL-2.1 section 6 requires.
- Because pyondsel *statically* links OndselSolver, the relink right is on the section 6(a) path
  (ship corresponding source + build scripts), not the easy 6(b) drop-in-`.so` path. The vehicle for
  this is the **sdist**: it carries the binding source, the full vendored `extern/OndselSolver`, and
  the CMake build, so a recipient can rebuild against a patched OndselSolver. **Always publish the
  sdist alongside the wheels; never wheels-only.**

## Vendored components

- `extern/OndselSolver/` - OndselSolver, Copyright (c) Ondsel, Inc., LGPL-2.1. Source is included
  unmodified; per-file copyright headers are preserved. See `extern/VENDOR.md`.
