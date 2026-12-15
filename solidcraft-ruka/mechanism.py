"""Build articulated SolidCraft occurrences from the audited Onshape/URDF frames."""

import json
import subprocess
from collections import Counter, defaultdict

import numpy as np
from scipy.spatial.transform import Rotation

from build import HERE, MODEL, REFERENCE

CACHE = HERE / "cache"
OUTPUT = HERE / "RUKA-Mechanik.sc"


def command(action, **params):
    return {"command": action, "params": params}


def execute(label, steps, source, target):
    script = CACHE / f"{label}.json"
    script.write_text(json.dumps(steps))
    log = CACHE / f"{label}-results.json"
    with log.open("wb") as stream:
        subprocess.run(
            [
                "solidcraft-cli",
                "run",
                script,
                "--in",
                source,
                "--save",
                target,
                "--results",
            ],
            stdout=stream,
            check=True,
        )
    return json.loads(log.read_bytes())


def map_links(design):
    links = defaultdict(list)
    by_name = {o["name"]: o for o in design["occurrences"]}
    counts = Counter()
    for item in REFERENCE["instances"]:
        part = REFERENCE["geometries"][item["geometry"]]["part"]
        counts[part] += 1
        occurrence = by_name[f"{part}:{counts[part]}"]
        occurrence["grounded"] = part == "Base Plate"
        links[item["urdf_link"]].append(occurrence["id"])
    return links


def parameters():
    values = json.loads((HERE / "VarStudio_hand.json").read_bytes())
    for name, value in values.items():
        unit = "deg" if name == "leg_angle" else "mm"
        yield command(
            "parameters.add",
            name=name,
            expression=f"{value} {unit}",
            unit=unit,
            comment="VarStudio_hand - Referenzmass der STEP-Geometrie",
        )


def joint_names():
    return {
        key: f"{r['finger']} {role}"
        for r in REFERENCE["transmission"]["published_topology"]["routes"]
        for key, role in zip(r["urdf_joints"], r["role"].split("/"), strict=True)
    }


def joint_frame(point, z):
    # Explicit transverse axis keeps the same zero angle on both local parts.
    x = np.cross(z, np.eye(3)[np.argmin(np.abs(z))])
    return {"frame": {"origin": point, "z": z, "x": (x / np.linalg.norm(x)).tolist()}}


def mechanisms(design, rotors):
    links = map_links(design)

    def anchor(link):
        return links[link][0]

    steps = list(parameters())
    steps.extend(
        command("joint.rigid_group", occurrences=ids)
        for ids in links.values()
        if len(ids) > 1
    )
    horns = {d["id"] for d in REFERENCE["drive_axes"] if d["rotating_links"]}
    poses = {o["id"]: o["transform"][3][:3] for o in design["occurrences"]}
    for j in REFERENCE["fixed_attachments"]:
        if rotors and j["child"] in horns:
            continue
        a, b = anchor(j["parent"]), anchor(j["child"])
        frame = joint_frame(poses[b], [0, 0, 1])
        steps.append(
            command(
                "joint.create",
                type="rigid",
                flip=True,
                name=j["id"],
                quiet=True,
                a=dict(frame, occurrence=a),
                b=dict(frame, occurrence=b),
            )
        )
    names = joint_names()
    for j in REFERENCE["joints"]:
        frame = joint_frame(j["origin_step_mm"], j["axis_step"])
        limits = (
            {"limits": [np.degrees(j["limits_rad"]).tolist()]}
            if j["limits_rad"]
            else {}
        )
        steps.append(
            command(
                "joint.create",
                type="revolute",
                name=names[j["id"]],
                flip=True,
                a=dict(frame, occurrence=anchor(j["parent"])),
                b=dict(frame, occurrence=anchor(j["child"])),
                **limits,
            )
        )
    for index, d in enumerate(REFERENCE["drive_axes"], 1):
        pose = d["axis_frame"]
        axis = Rotation.from_quat(pose["quaternion_xyzw"]).apply([0, 0, 1]).tolist()
        frame = joint_frame(pose["xyz_mm"], axis)
        name = f"{d['family']} A{index:02}"
        a = dict(frame, occurrence=anchor(d["motor_link"]))
        if rotors and d["rotating_links"]:
            steps.append(
                command(
                    "joint.create",
                    name=name,
                    type="revolute",
                    flip=True,
                    a=a,
                    b=dict(frame, occurrence=anchor(d["id"])),
                )
            )
        else:
            steps.append(command("joint.origin", name=name, **a))
    fingers = {}
    for j in REFERENCE["joints"]:
        name = names[j["id"]]
        angle = 20 if name.endswith("MCP") else 30
        if j["axis_step"][0] < -0.8:
            angle = -angle
        if name.startswith("Daumen"):
            angle = 10
        fingers[name] = angle
    steps.append(study("Fingerbeugung", fingers))
    # Upstream IDs identify control channels, not a physical motor position.
    routes = REFERENCE["transmission"]["published_topology"]["routes"]
    for route in sorted(routes, key=lambda item: item["upstream_motor_id"]):
        label = (
            f"ID {route['upstream_motor_id']:02} - {route['finger']} {route['role']}"
        )
        angles = {names[key]: fingers[names[key]] for key in route["urdf_joints"]}
        steps.append(study(label, angles))
    if rotors:
        steps.append(
            study(
                "Rollen einzeln",
                {f"XL330 A{i:02}": 30 for i in range(1, 9)},
                separate=True,
            )
        )
    return steps


def study(name, angles, separate=False):
    keys = []
    for index, (joint, angle) in enumerate(angles.items()):
        offset = index * 20 if separate else 0
        points = [[offset, 0], [offset + 10, angle], [offset + 20, 0]]
        keys.append({"joint": joint, "points": points})
    return command(
        "motion.study", name=name, steps=20 * len(keys) if separate else 20, keys=keys
    )


def generate(rotors=True):
    design = json.loads((CACHE / "base.json").read_bytes())
    steps = mechanisms(design, rotors)
    # Solve on occurrence frames so the STEP kernel need not rebuild for every joint.
    features = design.pop("features")
    design["features"] = []
    path = CACHE / "frames.json"
    path.write_text(json.dumps(design))
    joined = CACHE / "joined.json"
    execute("connect", steps + [command("joint.list", summary=True)], path, joined)
    assembly = json.loads(joined.read_bytes())
    assembly["features"] = features + assembly["features"]
    (CACHE / "full.json").write_text(json.dumps(assembly))


def build_variant(rotors):
    generate(rotors)
    target = OUTPUT if rotors else HERE / "RUKA-Referenz.sc"
    with (CACHE / f"{target.stem}-metrics.json").open("wb") as stream:
        subprocess.run(
            ["solidcraft-cli", "run", CACHE / "full.json", "--save", target],
            stdout=stream,
            check=True,
        )


if __name__ == "__main__":
    CACHE.mkdir(exist_ok=True)
    subprocess.run(
        ["solidcraft-cli", "run", "--in", MODEL, "--save", CACHE / "base.json"],
        stdout=subprocess.DEVNULL,
        check=True,
    )
    for rotors in (False, True):
        build_variant(rotors)
