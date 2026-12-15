"""Exercise both saved assemblies with the SolidCraft solver."""

import json
from collections import Counter

import numpy as np

from build import HERE, REFERENCE, transform
from mechanism import CACHE, OUTPUT, command, execute, joint_names


def check_neutral(design):
    counts = Counter()
    by_name = {o["name"]: o for o in design["occurrences"]}
    assert len(by_name) == 314
    for instance in REFERENCE["instances"]:
        part = REFERENCE["geometries"][instance["geometry"]]["part"]
        counts[part] += 1
        actual = by_name[f"{part}:{counts[part]}"]["transform"]
        np.testing.assert_allclose(actual, transform(instance), rtol=0, atol=1e-7)
    values = json.loads((HERE / "VarStudio_hand.json").read_bytes())
    assert len(design["params"]) == len(values) == 30
    for p in design["params"]:
        assert float(p["expr"].split()[0]) == values[p["name"]]


def check_rollers(poses):
    def frames(sample):
        return {
            part["occurrence"]: np.array(
                [part["pose"][key] for key in ("x", "y", "z", "origin")]
            )
            for part in sample["positions"]
        }

    home = frames(poses[0])
    assert len(poses) == 10
    for number, sample in enumerate(poses[1:-1], 1):
        changed = set()
        for name, frame in frames(sample).items():
            if np.max(abs(frame - home[name])) > 1e-6:
                changed.add(name)
                rotation = frame[:3] @ home[name][:3].T
                angle = np.degrees(np.arccos((np.trace(rotation) - 1) / 2))
                assert abs(angle - 30) < 1e-5
        assert changed == {f"DC15_A01_HORN_DUMMY:{number}", f"Pulley:{number}"}


def exercise(path, rotors):
    CACHE.mkdir(exist_ok=True)
    target = CACHE / f"{path.stem}-reopened.json"
    steps = [command("joint.list", summary=True)]
    names = joint_names()
    tests = []
    for j in REFERENCE["joints"]:
        low, high = np.degrees(j["limits_rad"]) if j["limits_rad"] else (-10, 10)
        for value in (low, high, 0):
            steps.append(
                command("joint.drive", joint=names[j["id"]], value=float(value))
            )
            tests.append(value)
    studies = ["Fingerbeugung"]
    if rotors:
        studies.append("Rollen einzeln")
    for study in studies:
        for step in (
            [10, 20] if study == "Fingerbeugung" else [*range(10, 160, 20), 160]
        ):
            steps.append(command("motion.play", study=study, step=step))
    result = execute(path.stem, steps, path, target)
    report = result[0]
    assert not report["floating"] and not report["conflicts"]
    count = 23 if rotors else 15
    assert report["summary"]["by_type"] == {"revolute": count, "rigid": 313 - count}
    for actual, value in zip(result[1 : 1 + len(tests)], tests, strict=True):
        assert not actual["conflicts"]
        assert abs(actual["values"][0]["value"] - value) < 1e-6
    for pose in result[1 + len(tests) :]:
        assert not pose["conflicts"] and not pose["unmoved"] and pose["moved"]
    if rotors:
        check_rollers(result[-10:])
    design = json.loads(target.read_bytes())
    check_neutral(design)
    assert len(design["assembly"]["studies"]) == (13 if rotors else 12)
    print(path.name, "OK", flush=True)


def test_mechanisms():
    exercise(OUTPUT, True)
    exercise(HERE / "RUKA-Referenz.sc", False)


if __name__ == "__main__":
    test_mechanisms()
