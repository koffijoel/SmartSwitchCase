"""switch / SwitchTable: the modern API."""
from __future__ import annotations

import inspect
from typing import Any, Callable, Generic, TypeVar

from ._patterns import matches

__all__ = ["switch", "Switch", "SwitchTable", "NoMatch"]

R = TypeVar("R")
_MISSING: Any = object()


class NoMatch(LookupError):
    """Raised by :meth:`Switch.run` (and strict tables) when no case matches and there is no default."""

    def __init__(self, subject: Any) -> None:
        super().__init__(f"no case matches {subject!r}")
        self.subject = subject


def _call(result: Any, subject: Any) -> Any:
    """A result is either a value or a callable; callables get the subject when they accept an argument."""
    if not callable(result) or isinstance(result, type):
        return result
    try:
        params = inspect.signature(result).parameters.values()
    except (TypeError, ValueError):            # some builtins have no signature: try with the subject
        return result(subject)
    takes_arg = any(p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD, p.VAR_POSITIONAL) for p in params)
    return result(subject) if takes_arg else result()


class SwitchTable(Generic[R]):
    """A reusable list of cases, evaluated against any subject: ``table(subject)``.

    >>> size = SwitchTable().case(0, "empty").case(range(1, 10), "small").default("big")
    >>> size(3), size(42)
    ('small', 'big')
    """

    def __init__(self, *, strict: bool = False) -> None:
        self._cases: list[tuple[Any, Any]] = []
        self._default: Any = _MISSING
        self.strict = strict

    def case(self, pattern: Any, result: Any = _MISSING) -> Any:
        """Add a case. Without ``result`` it works as a decorator: ``@table.case(1)``."""
        if result is _MISSING:
            def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
                self._cases.append((pattern, func))
                return func
            return decorator
        self._cases.append((pattern, result))
        return self

    def cases(self, mapping: Any) -> SwitchTable[R]:
        """Add several ``{pattern: result}`` cases at once (patterns must be hashable)."""
        for pattern, result in dict(mapping).items():
            self._cases.append((pattern, result))
        return self

    def default(self, result: Any) -> SwitchTable[R]:
        """Result used when no case matches."""
        self._default = result
        return self

    def match(self, subject: Any) -> tuple[int, Any] | None:
        """``(index, pattern)`` of the first matching case, or ``None``. Nothing is executed."""
        for i, (pattern, _result) in enumerate(self._cases):
            if matches(pattern, subject):
                return i, pattern
        return None

    def __call__(self, subject: Any) -> Any:
        found = self.match(subject)
        if found is not None:
            return _call(self._cases[found[0]][1], subject)
        if self._default is not _MISSING:
            return _call(self._default, subject)
        if self.strict:
            raise NoMatch(subject)
        return None

    def __len__(self) -> int:
        return len(self._cases)

    def __repr__(self) -> str:
        return f"<SwitchTable {len(self._cases)} case(s){' + default' if self._default is not _MISSING else ''}>"


class Switch:
    """A switch bound to one subject. Build it with :func:`switch`.

    Cases are checked in order; only the first match is executed, and only when the result is
    asked for (``.default()``, ``.run()``, ``.get()``, ``.value``).
    """

    def __init__(self, subject: Any) -> None:
        self.subject = subject
        self._table: SwitchTable[Any] = SwitchTable()
        self._done = False
        self._value: Any = None

    def case(self, pattern: Any, result: Any = _MISSING) -> Any:
        """Add a case. ``result`` is a value or a callable (called with the subject if it takes one).

        Without ``result`` it is a decorator: the decorated function becomes the result.
        """
        if self._done:
            raise RuntimeError("this switch has already been evaluated")
        out = self._table.case(pattern, result)
        return self if result is not _MISSING else out

    def cases(self, mapping: Any) -> Switch:
        self._table.cases(mapping)
        return self

    @property
    def matched(self) -> bool:
        """Whether a case (not the default) matches. Nothing is executed."""
        return self._table.match(self.subject) is not None

    def default(self, result: Any) -> Any:
        """Evaluate: the result of the first matching case, else ``result``."""
        self._table.default(result)
        return self._evaluate()

    def run(self) -> Any:
        """Evaluate: the result of the first matching case; :class:`NoMatch` if nothing matches."""
        self._table.strict = True
        return self._evaluate()

    def get(self, default: Any = None) -> Any:
        """Evaluate: the result of the first matching case, else ``default`` (returned as is)."""
        found = self._table.match(self.subject)
        if found is None:
            self._done, self._value = True, default
            return default
        return self._evaluate()

    @property
    def value(self) -> Any:
        """Same as :meth:`get` without a default, cached after the first evaluation."""
        return self._value if self._done else self.get()

    def _evaluate(self) -> Any:
        if not self._done:
            self._value = self._table(self.subject)
            self._done = True
        return self._value

    def __repr__(self) -> str:
        return f"<Switch {self.subject!r}: {len(self._table)} case(s)>"


def switch(subject: Any) -> Switch:
    """Start a switch on ``subject``.

    >>> switch(7).case(0, "zero").case(range(1, 10), "digit").default("other")
    'digit'
    """
    return Switch(subject)
