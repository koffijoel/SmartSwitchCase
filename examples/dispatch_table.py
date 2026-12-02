"""A reusable dispatch table: build the cases once, call it many times."""
from smartswitchcase import NoMatch, SwitchTable

handlers = SwitchTable(strict=True)


@handlers.case("start")
def start():
    return "starting"


@handlers.case("stop")
def stop():
    return "stopping"


@handlers.case(lambda cmd: cmd.startswith("say "))
def say(cmd):
    return cmd[4:]


for command in ("start", "say hello", "stop", "dance"):
    try:
        print(command, "->", handlers(command))
    except NoMatch as exc:
        print(command, "->", exc)
