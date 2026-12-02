"""SmartSwitchCase: readable switch / case for Python, with patterns, predicates and dispatch tables.

    from smartswitchcase import switch, between, regex

    label = (switch(code)
             .case(200, "ok")
             .case(between(500, 599), "server error")
             .case(regex(r"E\\d+"), lambda c: f"custom {c}")
             .default("unknown"))
"""
from ._legacy import Case, SmartSwitchCase
from ._patterns import (
                        ANY,
                        Pattern,
                        all_of,
                        any_of,
                        between,
                        equals,
                        instance_of,
                        matches,
                        not_,
                        one_of,
                        partial,
                        regex,
                        where,
)
from ._switch import NoMatch, Switch, SwitchTable, switch

__version__ = "2.0.0"

__all__ = [
    "switch", "Switch", "SwitchTable", "NoMatch",
    "Pattern", "ANY", "equals", "one_of", "between", "instance_of", "regex", "where", "partial",
    "all_of", "any_of", "not_", "matches",
    "SmartSwitchCase", "Case",
]
