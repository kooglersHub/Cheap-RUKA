"""CLI renders of the saved model, without persisting visibility changes."""

import json
import subprocess

from solidcables import CACHE, HERE, MODEL, command, original


def views():
    from mechanism import execute

    path = CACHE / "reloaded.json"
    execute("readviews", [command("motion.list")], MODEL, path)
    d = json.loads(path.read_bytes())
    hide = command(
        "browser.visibility",
        visible=False,
        paths=[[o["id"]] for o in original()["occurrences"]],
    )
    masters = next(
        o["id"] for o in d["occurrences"] if o["name"] == "V1 Schnittstellen:1"
    )
    toggle = command(
        "browser.visibility",
        visible=True,
        paths=[[masters]]
        + [
            [masters, o["id"]]
            for o in d["occurrences"]
            if o["name"].startswith("Muster ")
        ],
        isolate=True,
    )
    grip = command("motion.play", study="Griff", step=10)
    yield "Seilansicht", "front", [hide], (860, 1240)
    yield "Griff", "iso", [grip], (880, 1100)
    yield "Schnittstellen", "iso", [toggle], (940, 920)
    yield "Rollenmuster", "back", [toggle], (860, 850)
    yield "Seilbeugung", "right", [grip, hide], (740, 1140)


def render(name, view, steps, size):
    script = CACHE / f"view-{name}.json"
    script.write_text(json.dumps(steps))
    subprocess.run(
        [
            "solidcraft-cli",
            "snapshot",
            script,
            "--in",
            MODEL,
            "--out",
            HERE / f"{name}.png",
            "--no-grid",
            "--no-axes",
            "--view",
            view,
            "--width",
            str(size[0]),
            "--height",
            str(size[1]),
        ],
        check=True,
    )


if __name__ == "__main__":
    for args in views():
        render(*args)
