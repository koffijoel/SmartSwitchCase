"""The 1.x API still works (with a DeprecationWarning). See the README for the migration."""
import warnings

from smartswitchcase import Case, SmartSwitchCase

warnings.simplefilter("ignore", DeprecationWarning)

swc = SmartSwitchCase(2)
swc.case(Case(1, lambda: "I'm ... 1"))
swc.case(Case(2, lambda: "I'm ... 2"))
swc.default(lambda: "I'm ... Default")
swc.exc()
print(swc.result())
