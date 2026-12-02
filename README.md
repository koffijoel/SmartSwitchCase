# SmartSwitchCase

[![PyPI](https://img.shields.io/pypi/v/smartswitchcase.svg)](https://pypi.org/project/smartswitchcase/)
[![Python](https://img.shields.io/pypi/pyversions/smartswitchcase.svg)](https://pypi.org/project/smartswitchcase/)
[![Tests](https://github.com/koffijoel/SmartSwitchCase/actions/workflows/release.yml/badge.svg)](https://github.com/koffijoel/SmartSwitchCase/actions)
[![License](https://img.shields.io/pypi/l/smartswitchcase.svg)](LICENSE)

**Readable switch / case for Python, as an expression.** Match values, types, ranges, regular
expressions, predicates and the shape of dicts, then get a value back. Zero dependencies, fully
typed, Python 3.9+. [Français](README.fr.md)

```python
from smartswitchcase import switch, between, regex

label = (switch(status)
         .case(200, "OK")
         .case(between(500, 599), "Server error")
         .case(regex(r"E\d+"), lambda code: f"Custom error {code}")
         .default("Unknown"))
```

## Why, now that Python has `match`?

Python 3.10's `match` statement is great for destructuring. SmartSwitchCase covers what it does not:

- **It is an expression**: it returns a value, so it fits in a `return`, a lambda or a comprehension.
- **Cases are data**: build them at runtime, from config or a plugin registry, and reuse them as a
  dispatch table.
- **Predicates, ranges and regexes are first-class**: `between(1, 9)`, `regex(r"E\d+")`,
  `lambda v: v > 100`, combined with `&`, `|` and `~`.
- **Partial dict shapes**: route JSON payloads on the keys you care about with `partial({...})`.
- **It runs on Python 3.9.**

## Install

```sh
pip install smartswitchcase
```

## Usage

### A switch returns the result of the first matching case

```python
from smartswitchcase import switch

switch(7).case(0, "zero").case(range(1, 10), "digit").default("other")   # 'digit'
```

- Cases are checked in order; **only the first match runs**, and nothing runs before the result is
  asked for.
- A result is a value or a callable. A callable receives the subject if it takes an argument:
  `.case(int, lambda n: n * 2)`, or nothing if it does not: `.case(0, lambda: "zero")`.

How to get the result:

| Call | When nothing matches |
|---|---|
| `.default(result)` | uses `result` (a value or a callable) |
| `.get(fallback=None)` | returns `fallback` |
| `.run()` | raises `NoMatch` |
| `.value` | `None`; the result is computed once, then cached |
| `.matched` | `False` (it only checks, runs nothing) |

### Patterns

| Pattern | Matches |
|---|---|
| `42`, `"text"`, `[1, 2]`, `{"a": 1}` | equal values (`==`) |
| `int`, `MyClass` | instances (`bool` is not treated as an `int`), or the type itself |
| `range(1, 10)`, `{"a", "b"}`, `frozenset(...)` | members |
| `re.compile(...)`, `regex(r"...")` | strings that fully match |
| `lambda v: ...`, `where(func)` | values for which the predicate is true (exceptions mean "no") |
| `one_of("y", "yes")` | any of the values |
| `between(lo, hi, inclusive=True)` | `lo <= v <= hi` |
| `instance_of(int, float)` | several types |
| `partial({"type": "user", "age": between(18, 99)})` | dicts containing these keys, each matching its pattern, recursively |
| `ANY` | everything (a wildcard inside `partial`) |
| `equals(x)` | `== x` even when `x` is a type, a set or a function |
| `p1 & p2`, `p1 \| p2`, `~p` (or `all_of`, `any_of`, `not_`) | combinations |

### Reusable dispatch tables

```python
from smartswitchcase import SwitchTable, NoMatch

commands = SwitchTable(strict=True)

@commands.case("start")
def start():
    return "starting"

@commands.case(lambda cmd: cmd.startswith("say "))
def say(cmd):
    return cmd[4:]

commands("say hello")   # 'hello'
commands("dance")       # raises NoMatch (strict); without strict, returns None
```

`.cases({"a": 1, "b": 2})` adds several cases at once, and `.match(subject)` tells which case would
run without running it.

### Routing JSON payloads

```python
from smartswitchcase import switch, partial, between, ANY

(switch(event)
    .case(partial({"type": "user.created", "user": {"age": between(18, 130)}}), create_adult)
    .case(partial({"type": "order.paid", "order": {"id": ANY}}), ship)
    .default(ignore))
```

More in [`examples/`](examples/).

## Migrating from 1.x

The 1.x API still works. It shows a `DeprecationWarning`, and its dangerous bugs are fixed:

| 1.x behaviour | 2.0 |
|---|---|
| A wrong `case()` or `default()` called `exit()` and **stopped your program** | raises `ValueError` |
| `0`, `""`, `False` and `None` could not be case values | they can |
| `result()` **ran the function a second time** | returns the stored result |
| `exc()` returned nothing | returns the result |

```python
# 1.x
swc = SmartSwitchCase(value)
swc.case(Case(1, lambda: "one"))
swc.case(Case(2, lambda: "two"))
swc.default(lambda: "other")
swc.exc()
result = swc.result()

# 2.0
result = switch(value).case(1, "one").case(2, "two").default("other")
```

One difference to know: 1.x ran **every** matching case, while `switch()` runs only the first one,
like a real switch.

## Development

```sh
python -m unittest discover -s tests       # tests
ruff check . && mypy smartswitchcase       # lint and types (strict)
```

To release, bump `__version__` in `smartswitchcase/__init__.py` and add a `CHANGELOG.md` section.
CI tags the version, publishes the GitHub release and the PyPI package.

## Support

If this library saves you time, you can support my work on [Patreon](https://www.patreon.com/koffijoel).

## License

[MIT](LICENSE), by [Koffi Joel](https://github.com/koffijoel).
