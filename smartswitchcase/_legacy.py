"""The 1.x API (``SmartSwitchCase`` + ``Case``), kept so existing code keeps working.

Behaviour kept from 1.x: cases are compared with ``==``, every matching case runs in order, and
``result()`` gives the result of the last one that ran (or of the default).

Fixed in 2.0:
- an invalid case or default raises ``ValueError`` instead of calling ``exit()`` and killing the program;
- falsy values (``0``, ``""``, ``False``, ``None``) are valid case values;
- ``result()`` returns the stored result instead of running the function a second time;
- ``exc()`` also returns that result.

New code should use :func:`smartswitchcase.switch`.
"""
from __future__ import annotations

import warnings
from typing import Any, Callable

__all__ = ["Case", "SmartSwitchCase"]

_UNSET: Any = object()


class Case:
    """One case of the 1.x API: a value and the function to call when it matches."""

    def __init__(self, value: Any = _UNSET, func: Callable[[], Any] | None = None) -> None:
        self.value = value
        self.func = func

    def __repr__(self) -> str:
        return f"Case({self.value!r}, {getattr(self.func, '__name__', self.func)!r})"


class SmartSwitchCase:
    """1.x switch. Prefer ``switch(subject).case(...).default(...)`` in new code."""

    def __init__(self, obj: Any) -> None:
        warnings.warn("SmartSwitchCase is the 1.x API; use smartswitchcase.switch() in new code",
                      DeprecationWarning, stacklevel=2)
        self.__obj__ = obj
        self.__cases__: list[Case] = []
        self.__dft__: Callable[[], Any] | None = None
        self.__isExec__ = False
        self.__result__: Any = None

    def case(self, case: Case) -> SmartSwitchCase:
        if not isinstance(case, Case) or case.value is _UNSET:
            raise ValueError("case() needs a Case(value, func)")
        if not callable(case.func):
            raise ValueError(f"the func of {case!r} must be callable")
        self.__cases__.append(case)
        return self

    def default(self, func: Callable[[], Any] | None = None) -> SmartSwitchCase:
        if not callable(func):
            raise ValueError("default() needs a callable")
        self.__dft__ = func
        return self

    def exc(self) -> Any:
        """Run every matching case (or the default) once, and return the last result."""
        self.__isExec__ = True
        ran = False
        for case in self.__cases__:
            if _equal(self.__obj__, case.value):
                self.__result__ = case.func()  # type: ignore[misc]
                ran = True
        if not ran:
            self.__result__ = self.__dft__() if self.__dft__ else None
        return self.__result__

    exec = exc

    def result(self) -> Any:
        if not self.__isExec__:
            warnings.warn("Please run exc() first to get the match result", stacklevel=2)
            return None
        return self.__result__


def _equal(a: Any, b: Any) -> bool:
    try:
        return bool(a == b)
    except Exception:  # noqa: BLE001
        return False
