# pyondsel licensing

pyondsel is licensed under the **GNU Lesser General Public License, version 2.1 or later**
(LGPL-2.1-or-later). The full text is in `LICENSE`.

## Why LGPL

pyondsel statically links [OndselSolver](https://github.com/Ondsel-Development/OndselSolver), which
is LGPL-2.1. Distributing a combined work that includes LGPL code carries the LGPL's terms, so
pyondsel adopts the same license. This keeps the relink right intact for users and is the standard,
compliant choice for a wrapper of an LGPL library.

## What this means for you

- You may use pyondsel in open or proprietary software (LGPL permits linking from any application).
- If you redistribute pyondsel (or a binary built from it), preserve this license and the vendored
  OndselSolver source (shipped under `extern/`), so recipients retain the right to relink against a
  modified OndselSolver, as LGPL-2.1 section 6 requires.

## Vendored components

- `extern/OndselSolver/` - OndselSolver, Copyright (c) Ondsel, Inc., LGPL-2.1. Source is included
  unmodified; per-file copyright headers are preserved. See `extern/VENDOR.md`.
