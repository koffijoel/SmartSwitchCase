# Changelog

## [2.0.0] - 2026-12-02

A full rewrite: typed, tested (99% coverage), zero dependencies, Python 3.9+.

### Added
- `switch(subject)`: a switch that is an expression. Cases are checked in order, only the first
  match runs, lazily. Results are values or callables, which receive the subject when they take an
  argument. Ends with `.default()`, `.get()`, `.run()` (raises `NoMatch`) or `.value`.
- Patterns: types, `range` / `set` membership, compiled regexes and callables as predicates are
  understood directly; helpers `one_of`, `between`, `instance_of`, `regex`, `where`, `partial`
  (recursive dict shapes), `ANY`, `equals`, and combinations with `&`, `|`, `~`.
- `SwitchTable`: reusable dispatch tables, with a decorator form and a strict mode.
- `py.typed`, strict mypy, CI on Python 3.9 to 3.13, automatic releases to GitHub and PyPI.

### Fixed (1.x API, still available with a DeprecationWarning)
- An invalid `case()` or `default()` called `exit()` and stopped the program: it now raises `ValueError`.
- Falsy case values (`0`, `""`, `False`, `None`) were rejected.
- `result()` ran the matched function a second time: it now returns the stored result.
- `exc()` now returns the result too.

### Removed
- Python 2.7 and 3.x < 3.9, `setup.py`, the `archive/` tarball.

## [1.0] - 2020-11-01

First release: `SmartSwitchCase` and `Case`.
