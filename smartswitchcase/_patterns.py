"""Patterns: how a case decides whether it matches the subject.

A pattern can be a plain value (compared with ``==``) or one of the helpers below. Some objects
are interpreted automatically, see :func:`matches`.
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from typing import Any, Callable

__all__ = [
    "Pattern", "ANY", "equals", "one_of", "between", "instance_of", "regex", "where", "partial",
    "all_of", "any_of", "not_", "matches",
]


class Pattern:
    """Base class of explicit patterns. Subclasses implement :meth:`test`."""

    def test(self, subject: Any) -> bool:  # pragma: no cover - abstract
        raise NotImplementedError

    def __or__(self, other: Any) -> Pattern:
        return any_of(self, other)

    def __and__(self, other: Any) -> Pattern:
        return all_of(self, other)

    def __invert__(self) -> Pattern:
        return not_(self)


class _Any(Pattern):
    def test(self, subject: Any) -> bool:
        return True

    def __repr__(self) -> str:
        return "ANY"


ANY: Pattern = _Any()
"""Matches everything. Useful as a wildcard inside :func:`partial`."""


class equals(Pattern):
    """Plain equality, even for objects that would otherwise be interpreted (types, callables, sets)."""

    def __init__(self, value: Any) -> None:
        self.value = value

    def test(self, subject: Any) -> bool:
        return bool(subject == self.value)

    def __repr__(self) -> str:
        return f"equals({self.value!r})"


class one_of(Pattern):
    """Matches when the subject equals any of the values: ``one_of("y", "yes")``."""

    def __init__(self, *values: Any) -> None:
        if not values:
            raise ValueError("one_of() needs at least one value")
        self.values = values

    def test(self, subject: Any) -> bool:
        return any(subject == v for v in self.values)

    def __repr__(self) -> str:
        return f"one_of({', '.join(map(repr, self.values))})"


class between(Pattern):
    """``low <= subject <= high`` (both bounds included by default)."""

    def __init__(self, low: Any, high: Any, *, inclusive: bool = True) -> None:
        self.low, self.high, self.inclusive = low, high, inclusive

    def test(self, subject: Any) -> bool:
        try:
            if self.inclusive:
                return bool(self.low <= subject <= self.high)
            return bool(self.low < subject < self.high)
        except TypeError:
            return False

    def __repr__(self) -> str:
        return f"between({self.low!r}, {self.high!r}{'' if self.inclusive else ', inclusive=False'})"


class instance_of(Pattern):
    """``isinstance(subject, types)``. ``bool`` is not treated as an ``int`` unless asked for."""

    def __init__(self, *types: type) -> None:
        if not types or not all(isinstance(t, type) for t in types):
            raise TypeError("instance_of() needs one or more types")
        self.types = types

    def test(self, subject: Any) -> bool:
        if isinstance(subject, bool) and bool not in self.types and not any(t is object for t in self.types):
            return False
        return isinstance(subject, self.types)

    def __repr__(self) -> str:
        return f"instance_of({', '.join(t.__name__ for t in self.types)})"


class regex(Pattern):
    """The whole string must match (``re.fullmatch``). The match object is available as ``ctx.match``."""

    def __init__(self, pattern: str | re.Pattern[str], flags: int = 0) -> None:
        self.pattern = re.compile(pattern, flags) if isinstance(pattern, str) else pattern

    def test(self, subject: Any) -> bool:
        return isinstance(subject, str) and self.pattern.fullmatch(subject) is not None

    def __repr__(self) -> str:
        return f"regex({self.pattern.pattern!r})"


class where(Pattern):
    """A predicate: ``where(lambda v: v > 100)``. Exceptions raised by the predicate count as no match."""

    def __init__(self, predicate: Callable[[Any], Any]) -> None:
        if not callable(predicate):
            raise TypeError("where() needs a callable")
        self.predicate = predicate

    def test(self, subject: Any) -> bool:
        try:
            return bool(self.predicate(subject))
        except Exception:  # noqa: BLE001 - a failing predicate simply does not match
            return False

    def __repr__(self) -> str:
        return f"where({getattr(self.predicate, '__name__', 'predicate')})"


class partial(Pattern):
    """Matches a mapping that contains at least these keys, each matching its own pattern (recursively).

    ``partial({"type": "user", "age": between(18, 99)})`` matches ``{"type": "user", "age": 30, "id": 7}``.
    """

    def __init__(self, shape: Mapping[Any, Any]) -> None:
        if not isinstance(shape, Mapping):
            raise TypeError("partial() needs a mapping")
        self.shape = shape

    def test(self, subject: Any) -> bool:
        if not isinstance(subject, Mapping):
            return False
        for key, pattern in self.shape.items():
            if key not in subject:
                return False
            value = subject[key]
            if isinstance(pattern, Mapping) and not isinstance(pattern, Pattern):
                if not partial(pattern).test(value):
                    return False
            elif not matches(pattern, value):
                return False
        return True

    def __repr__(self) -> str:
        return f"partial({dict(self.shape)!r})"


class all_of(Pattern):
    """Every pattern must match. Also written ``p1 & p2``."""

    def __init__(self, *patterns: Any) -> None:
        self.patterns = patterns

    def test(self, subject: Any) -> bool:
        return all(matches(p, subject) for p in self.patterns)

    def __repr__(self) -> str:
        return " & ".join(map(repr, self.patterns))


class any_of(Pattern):
    """At least one pattern must match. Also written ``p1 | p2``."""

    def __init__(self, *patterns: Any) -> None:
        self.patterns = patterns

    def test(self, subject: Any) -> bool:
        return any(matches(p, subject) for p in self.patterns)

    def __repr__(self) -> str:
        return " | ".join(map(repr, self.patterns))


class not_(Pattern):
    """The pattern must not match. Also written ``~p``."""

    def __init__(self, pattern: Any) -> None:
        self.pattern = pattern

    def test(self, subject: Any) -> bool:
        return not matches(self.pattern, subject)

    def __repr__(self) -> str:
        return f"~{self.pattern!r}"


_COLLECTIONS = (range, set, frozenset)


def matches(pattern: Any, subject: Any) -> bool:
    """Does ``subject`` match ``pattern``?

    - a :class:`Pattern` (``between``, ``regex``, ``partial``…) decides by itself;
    - a type matches its instances (``int``, ``MyClass``), or itself;
    - a compiled regular expression must match the whole string;
    - a ``range``, ``set`` or ``frozenset`` matches its members (a set subject is compared with ``==``);
    - any other callable is a predicate (wrap it in :class:`equals` to compare functions);
    - everything else is compared with ``==``, lists and dicts included.
    """
    if isinstance(pattern, Pattern):
        return pattern.test(subject)
    if isinstance(pattern, type):
        return subject is pattern or instance_of(pattern).test(subject)
    if isinstance(pattern, re.Pattern):
        return regex(pattern).test(subject)
    if isinstance(pattern, _COLLECTIONS):
        if isinstance(subject, _COLLECTIONS) or not _hashable_or_range(pattern, subject):
            return bool(subject == pattern)
        return subject in pattern
    if callable(pattern):
        return where(pattern).test(subject)
    try:
        return bool(subject == pattern)
    except Exception:  # noqa: BLE001 - e.g. numpy arrays: an ambiguous comparison is not a match
        return False


def _hashable_or_range(pattern: Iterable[Any], subject: Any) -> bool:
    if isinstance(pattern, range):
        return isinstance(subject, int) and not isinstance(subject, bool)
    try:
        hash(subject)
        return True
    except TypeError:
        return False
