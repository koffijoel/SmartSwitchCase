"""Route JSON-like payloads by their shape with partial(): only the listed keys are checked."""
from smartswitchcase import ANY, between, partial, switch

events = [
    {"type": "user.created", "user": {"id": 1, "age": 34}},
    {"type": "user.created", "user": {"id": 2, "age": 15}},
    {"type": "order.paid", "order": {"id": 99, "total": 120.0}},
    {"type": "ping"},
]

adult = partial({"type": "user.created", "user": {"age": between(18, 130)}})

for event in events:
    print(switch(event)
          .case(adult, lambda e: f"welcome adult {e['user']['id']}")
          .case(partial({"type": "user.created"}), "welcome, parental consent needed")
          .case(partial({"type": "order.paid", "order": {"id": ANY}}), lambda e: f"ship order {e['order']['id']}")
          .default(lambda e: f"ignored {e['type']}"))
