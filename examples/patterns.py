"""Predicates, regular expressions, one_of / between and combinations."""
from smartswitchcase import between, instance_of, one_of, regex, switch


def answer(text):
    return (switch(text.strip().lower())
            .case(one_of("y", "yes", "oui"), True)
            .case(one_of("n", "no", "non"), False)
            .default(None))


def grade(score):
    return (switch(score)
            .case(~instance_of(int, float), "invalid")
            .case(between(90, 100), "A")
            .case(between(75, 89), "B")
            .case(lambda s: s >= 50, "C")
            .default("F"))


def ticket(ref):
    return switch(ref).case(regex(r"BUG-\d+"), "bug").case(regex(r"FEAT-\d+"), "feature").default("unknown")


print([answer(t) for t in ("Yes", " non ", "maybe")])
print([grade(s) for s in (95, 80, 51, 12, "x")])
print([ticket(r) for r in ("BUG-12", "FEAT-3", "DOC-1")])
