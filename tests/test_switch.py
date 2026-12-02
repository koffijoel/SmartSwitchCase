import re
import unittest
import warnings

from smartswitchcase import (
    ANY,
    Case,
    NoMatch,
    SmartSwitchCase,
    SwitchTable,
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
    switch,
    where,
)


class Patterns(unittest.TestCase):
    def test_equality_and_falsy_values(self):
        for v in (0, "", False, None, [], {}):
            self.assertEqual(switch(v).case(v, "hit").default("miss"), "hit", v)
        self.assertEqual(switch([1, 2]).case([1, 2], "list").default("no"), "list")
        self.assertEqual(switch({"a": 1}).case({"a": 1}, "dict").default("no"), "dict")

    def test_types(self):
        self.assertTrue(matches(int, 3))
        self.assertFalse(matches(int, True))          # bool is not taken for an int
        self.assertTrue(matches(bool, True))
        self.assertTrue(matches(int, int))            # a type also matches itself
        self.assertTrue(matches(instance_of(int, float), 1.5))
        self.assertTrue(matches(instance_of(object), True))
        with self.assertRaises(TypeError):
            instance_of("int")

    def test_ranges_and_sets(self):
        self.assertTrue(matches(range(1, 5), 4))
        self.assertFalse(matches(range(1, 5), 5))
        self.assertFalse(matches(range(1, 5), True))
        self.assertTrue(matches({"a", "b"}, "a"))
        self.assertTrue(matches({"a"}, {"a"}))        # set subject: equality
        self.assertFalse(matches({"a"}, ["a"]))       # unhashable subject: no membership test
        self.assertTrue(matches(range(3), range(3)))

    def test_regex(self):
        self.assertTrue(matches(regex(r"E\d+"), "E42"))
        self.assertFalse(matches(regex(r"E\d+"), "E42x"))
        self.assertFalse(matches(regex(r"E\d+"), 42))
        self.assertTrue(matches(re.compile("ab", re.I), "AB"))

    def test_predicates(self):
        self.assertTrue(matches(lambda v: v > 3, 4))
        self.assertTrue(matches(where(str.isdigit), "123"))
        self.assertFalse(matches(lambda v: v > 3, "x"))   # TypeError inside a predicate: no match
        with self.assertRaises(TypeError):
            where(3)
        f = len
        self.assertTrue(matches(equals(f), len))          # compare a function instead of calling it

    def test_between_one_of(self):
        self.assertTrue(matches(between(1, 10), 10))
        self.assertFalse(matches(between(1, 10, inclusive=False), 10))
        self.assertFalse(matches(between(1, 10), "a"))
        self.assertTrue(matches(one_of("y", "yes"), "yes"))
        with self.assertRaises(ValueError):
            one_of()

    def test_partial(self):
        p = partial({"type": "user", "profile": {"age": between(18, 99)}, "id": ANY})
        self.assertTrue(matches(p, {"type": "user", "profile": {"age": 30, "x": 1}, "id": 3, "more": 1}))
        self.assertFalse(matches(p, {"type": "user", "profile": {"age": 12}, "id": 3}))
        self.assertFalse(matches(p, {"type": "user", "profile": {"age": 30}}))
        self.assertFalse(matches(p, "not a dict"))
        with self.assertRaises(TypeError):
            partial([1])

    def test_combinators(self):
        p = (instance_of(int) & between(0, 9)) | "ten"
        self.assertTrue(matches(p, 5))
        self.assertTrue(matches(p, "ten"))
        self.assertFalse(matches(p, 11))
        self.assertTrue(matches(~equals(3), 4))
        self.assertTrue(matches(all_of(int, not_(0)), 2))
        self.assertTrue(matches(any_of(1, 2), 2))

    def test_reprs(self):
        for p in (ANY, equals(1), one_of(1, 2), between(1, 2), between(1, 2, inclusive=False), instance_of(int),
                  regex("a"), where(len), partial({"a": 1}), all_of(1, 2), any_of(1, 2), not_(1)):
            self.assertIsInstance(repr(p), str)

    def test_ambiguous_comparison_is_no_match(self):
        class Weird:
            def __eq__(self, other):
                raise ValueError("ambiguous")
            __hash__ = None
        self.assertFalse(matches(1, Weird()))


class SwitchTests(unittest.TestCase):
    def test_first_match_only_and_lazy(self):
        calls = []
        r = (switch(2)
             .case(1, lambda: calls.append(1))
             .case(2, lambda: calls.append(2) or "two")
             .case(int, lambda: calls.append("int") or "int")
             .default(lambda: calls.append("default")))
        self.assertEqual(r, "two")
        self.assertEqual(calls, [2])

    def test_result_receives_subject_when_it_wants_it(self):
        self.assertEqual(switch(5).case(int, lambda n: n * 2).run(), 10)
        self.assertEqual(switch(5).case(int, lambda: "no arg").run(), "no arg")
        self.assertEqual(switch("Ab").case(str, str.lower).run(), "ab")
        self.assertEqual(switch(3).case(int, lambda *a: a).run(), (3,))
        self.assertIs(switch(3).case(int, dict).run(), dict)   # classes are returned as values

    def test_terminals(self):
        self.assertEqual(switch(9).case(1, "one").default("other"), "other")
        self.assertEqual(switch(9).case(1, "one").get("fallback"), "fallback")
        self.assertIsNone(switch(9).case(1, "one").value)
        self.assertEqual(switch(1).case(1, "one").value, "one")
        with self.assertRaises(NoMatch) as ctx:
            switch(9).case(1, "one").run()
        self.assertEqual(ctx.exception.subject, 9)
        self.assertTrue(switch(1).case(1, "x").matched)
        self.assertFalse(switch(2).case(1, "x").matched)

    def test_evaluated_once(self):
        n = []
        s = switch(1).case(1, lambda: n.append(1) or len(n))
        self.assertEqual(s.value, 1)
        self.assertEqual(s.value, 1)
        self.assertEqual(n, [1])
        with self.assertRaises(RuntimeError):
            s.case(2, "late")

    def test_decorator_and_mapping(self):
        s = switch("b")

        @s.case("b")
        def handler(v):
            return v.upper()
        self.assertEqual(handler("x"), "X")                  # the decorator returns the function
        self.assertEqual(s.run(), "B")
        self.assertEqual(switch("y").cases({"x": 1, "y": 2}).run(), 2)
        self.assertIn("Switch", repr(switch(1)))


class TableTests(unittest.TestCase):
    def test_reusable(self):
        size = SwitchTable().case(0, "empty").case(range(1, 10), "small").default(lambda n: f"big:{n}")
        self.assertEqual([size(0), size(3), size(42)], ["empty", "small", "big:42"])
        self.assertEqual(len(size), 2)
        self.assertIn("default", repr(size))
        self.assertEqual(size.match(3), (1, range(1, 10)))
        self.assertIsNone(size.match(-1))

    def test_strict_and_decorator(self):
        t = SwitchTable(strict=True)

        @t.case(str)
        def on_str(s):
            return "str:" + s
        self.assertEqual(t("a"), "str:a")
        with self.assertRaises(NoMatch):
            t(1)
        self.assertIsNone(SwitchTable()(1))
        self.assertEqual(SwitchTable().cases({1: "a"})(1), "a")


class LegacyTests(unittest.TestCase):
    def make(self, obj):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            return SmartSwitchCase(obj)

    def test_deprecation_warning(self):
        with self.assertWarns(DeprecationWarning):
            SmartSwitchCase(1)

    def test_1x_usage_still_works(self):
        swc = self.make(2)
        swc.case(Case(1, lambda: "one"))
        swc.case(Case(2, lambda: "two"))
        swc.default(lambda: "default")
        self.assertEqual(swc.exc(), "two")
        self.assertEqual(swc.result(), "two")

    def test_result_does_not_run_twice(self):
        calls = []
        swc = self.make(1)
        swc.case(Case(1, lambda: calls.append(1) or "x"))
        swc.exc()
        swc.result()
        swc.result()
        self.assertEqual(calls, [1])

    def test_falsy_case_values_and_default(self):
        swc = self.make(0)
        swc.case(Case(0, lambda: "zero"))
        self.assertEqual(swc.exc(), "zero")
        swc = self.make(5)
        swc.case(Case(0, lambda: "zero")).default(lambda: "dft")
        self.assertEqual(swc.exc(), "dft")
        self.assertIsNone(self.make(5).exc())

    def test_errors_raise_instead_of_exit(self):
        swc = self.make(1)
        with self.assertRaises(ValueError):
            swc.case(Case())
        with self.assertRaises(ValueError):
            swc.case(Case(1, "not callable"))
        with self.assertRaises(ValueError):
            swc.case("nope")
        with self.assertRaises(ValueError):
            swc.default(None)

    def test_result_before_exc_warns(self):
        with self.assertWarns(UserWarning):
            self.assertIsNone(self.make(1).result())

    def test_every_matching_case_runs_like_1x(self):
        calls = []
        swc = self.make(1)
        swc.case(Case(1, lambda: calls.append("a") or "a"))
        swc.case(Case(1, lambda: calls.append("b") or "b"))
        self.assertEqual(swc.exec(), "b")
        self.assertEqual(calls, ["a", "b"])
        self.assertIn("Case(1", repr(Case(1, len)))


if __name__ == "__main__":
    unittest.main()
