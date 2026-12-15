"""Acceptance checks on the saved SolidCraft assembly and its driven geometry."""

import hashlib
import json

import numpy as np

from cables import envelope, sign, spool, stroke, study, unit
from mechanism import CACHE, HERE, OUTPUT, command, execute, map_links
from routing import ROUTES, paths
from solidcables import MODEL, STUDIES, moving_nodes, original, winding

MASTERS = [
    "XL links",
    "XL rechts",
    "XM Platte",
    "PTFE Deckplatte",
    "Bodenplatte",
    "Muster XL",
    "Muster XM",
]
SAMPLES = [(name, k) for name in STUDIES for k in (5, 10, 20)]


def test_identity():
    assert len(ROUTES) == len({row[-1] for row in ROUTES}) == 11
    for column in range(3):
        assert sorted(row[column] for row in ROUTES) == list(range(1, 12))
    assert [r[0] for r in ROUTES] == [11, 8, 10, 9, 5, 6, 7, 4, 1, 2, 3]
    assert len({r[3] for r in ROUTES}) == 11


def test_geometry():
    for path in paths():
        assert path.moving[-1][0] == path.route["tendon_anchor_link"]
        center, axis, radius, tangent, exit_point = spool(path)
        radial = tangent - center
        assert abs(np.linalg.norm(radial) - radius) < 1e-6
        assert abs(radial @ axis) < 1e-6
        assert abs(radial @ (exit_point - tangent)) < 1e-6
        assert abs(radius - (9.275 if path.number <= 8 else 11.725)) < 1e-6
        assert abs(stroke(path, {})) < 1e-8
        low, high = envelope(path)[:2]
        assert low <= 0 < high
        for name in STUDIES:
            frames = study(name)
            assert frames[0] == frames[-1]
            for angles in frames:
                assert low - 1e-5 <= stroke(path, angles) <= high + 1e-5
                for curve in (moving_nodes(path, angles), winding(path, angles)):
                    assert np.linalg.norm(np.diff(curve, axis=0), axis=1).min() > 1e-6


def playback():
    baseline = original()
    measures = [
        f"{label} {p.label}"
        for p in paths()
        for label in ("Finger Knoten", "Wicklung Knoten", "Hubmarke")
    ]
    steps = [
        command("joint.list", summary=True),
        command("inspect.measure", bodies=MASTERS),
    ]
    for name, k in SAMPLES:
        steps.extend(
            [
                command("motion.play", study=name, step=k),
                command("inspect.measure", bodies=measures),
            ]
        )
    target = CACHE / "check.json"
    execute("verify", steps, MODEL, target)
    return check(baseline)


def check_pose(name, k, state, measurement, joints, baseline):
    assert not state["conflicts"] and not state["unmoved"]
    pose = {
        row["occurrence"]: np.array(
            [row["pose"][key] for key in ("x", "y", "z", "origin")]
        )
        for row in state["positions"]
    }
    home = {o["name"]: np.array(o["transform"]) for o in baseline["occurrences"]}
    by_id = {o["id"]: o["name"] for o in baseline["occurrences"]}
    links = map_links(baseline)

    def placed(occ, point):
        return np.r_[point, 1] @ np.linalg.inv(home[occ]) @ pose[occ]

    values = {joints[v["joint"]]: v["values"][0]["value"] for v in state["values"]}
    actual = {b["name"]: np.array(b["center_of_mass"]) for b in measurement["bodies"]}
    q = study(name)[k]
    errors = [abs(values[j] - sign(j) * a) for j, a in q.items()]
    offsets = []
    for p in paths():
        a = p.label
        s = stroke(p, q)
        _, _, r, t, e = spool(p)
        family = "XL330 " if p.number <= 8 else "XM430 "
        rotor = f"Pulley:{p.number}" if p.number <= 8 else f"Part 1:{p.number - 8}"
        errors.extend(
            [abs(values[family + a] - np.rad2deg(s / r)), abs(values["Hub " + a] - s)]
        )
        link, points = p.moving[-1]
        finger = by_id[links[link][0]]
        offsets.extend(
            [
                np.linalg.norm(
                    placed(finger, points[-1]) - actual["Finger Knoten " + a]
                ),
                np.linalg.norm(placed(rotor, p.bore) - actual["Wicklung Knoten " + a]),
                np.linalg.norm(
                    0.35 * t + 0.65 * e + unit(t - e) * s - actual["Hubmarke " + a]
                ),
            ]
        )
    row = {
        "study": name,
        "step": k,
        "max_control_error_deg_or_mm": max(errors),
        "max_marker_offset_mm": max(offsets),
    }
    if k == 20:
        row["return_max_entry"] = max(
            abs(pose[o] - m[:, :3]).max() for o, m in home.items()
        )
        assert row["return_max_entry"] < 1e-5, row
    print(row, flush=True)
    assert max(errors) < 1e-6 and max(offsets) < 1e-5, row
    return row


def check_tracks(design, joints):
    cables = list(paths())
    for p in cables:
        owner = next(
            c["id"]
            for c in design["components"]
            if c["name"].startswith("Seil " + p.label + " ")
        )
        bodies = [f["name"] for f in design["features"] if f.get("component") == owner]
        assert all(
            any(name.startswith(p.label + " " + kind) for name in bodies)
            for kind in ("PTFE", "Finger", "Wicklung")
        )
        assert all(
            design["appearances"]["bodies"][b]["color"]
            == list(bytes.fromhex(p.color[1:]))
            for b in bodies
        )
    for index, name in enumerate(STUDIES):
        saved = next(s for s in design["assembly"]["studies"] if s["name"] == name)
        keys = {joints[k["joint"]]: k["points"] for k in saved["keys"]}
        assert len(keys) == 37 and len(saved["params"]) == 21
        for step, angles in enumerate(study(name)):
            phase = min(step, 20 - step)
            assert int(saved["params"][step]["value"]) == (
                phase + 10 * index if phase else 0
            )
            expected = {
                joint: np.deg2rad(sign(joint) * q) for joint, q in angles.items()
            }
            for p in cables:
                hub = stroke(p, angles)
                expected["Hub " + p.label] = hub
                family = "XL330 " if p.number <= 8 else "XM430 "
                expected[family + p.label] = hub / spool(p)[2]
            for joint, value in expected.items():
                np.testing.assert_allclose(
                    keys[joint][step], [step, value], atol=1e-8, rtol=0
                )


def check(baseline):
    results = json.loads((CACHE / "verify-results.json").read_bytes())
    summary = results[0]
    assert not summary["conflicts"] and not summary["floating"]
    counts = summary["summary"]["by_type"]
    assert counts == {"rigid": 287, "revolute": 26, "slider": 11}, counts
    masters = results[1]["bodies"]
    assert len(masters) == 7 and all(
        b["closed"] and b["volume_mm3"] > 0 for b in masters
    )
    design = json.loads((CACHE / "check.json").read_bytes())
    assert len(baseline["features"]) == 52
    assert design["features"][:52] == baseline["features"]
    home = {o["name"]: np.array(o["transform"]) for o in design["occurrences"]}
    delta = max(
        abs(home[o["name"]] - o["transform"]).max() for o in baseline["occurrences"]
    )
    assert delta < 1e-5, delta
    assert len([n for n in home if n.startswith("Seil A")]) == 11
    assert len(design["visibility"]["hidden_occurrences"]) == 1
    assert len(design["assembly"]["studies"]) == 15
    joints = {j["id"]: j["name"] for j in design["assembly"]["joints"]}
    check_tracks(design, joints)
    rows = [
        check_pose(name, k, *results[i : i + 2], joints, baseline)
        for i, (name, k) in zip(range(2, len(results), 2), SAMPLES, strict=True)
    ]
    report = {
        "sha256": {
            f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in (OUTPUT, MODEL)
        },
        "joints": counts,
        "unchanged_imports": 52,
        "checked_keyframes": 2 * 21 * 37,
        "baseline_occurrences": len(baseline["occurrences"]),
        "max_transform_delta_after_return": delta,
        "master_mm3": {b["name"]: b["volume_mm3"] for b in masters},
        "poses": rows,
    }
    (HERE / "Modellpruefung.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    test_identity()
    test_geometry()
    playback()
