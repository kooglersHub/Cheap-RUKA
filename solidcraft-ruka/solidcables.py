"""Extend a CLI round-trip of RUKA-Mechanik.sc in SolidCraft format 88."""

import itertools
import json
import subprocess

import numpy as np
from scipy.spatial.transform import Rotation

from build import HERE
from cables import (
    LEVELS,
    bridge,
    chain,
    fixed,
    hinge,
    norm,
    sign,
    spool,
    stroke,
    study,
    unit,
    wrap,
)
from mechanism import CACHE, OUTPUT, REFERENCE, command, execute, map_links
from routing import paths

MODEL = HERE / "RUKA-Seilmechanik.sc"
STUDIES = ["Griff", "DIP zuerst"]
VIA = json.loads((HERE / "freilauf.json").read_bytes())


def original():
    CACHE.mkdir(exist_ok=True)
    target = CACHE / "neutral.json"
    if not target.exists() or target.stat().st_mtime < OUTPUT.stat().st_mtime:
        execute(
            "baseline",
            [command("joint.list", summary=True), command("motion.list")],
            OUTPUT,
            target,
        )
    d = json.loads(target.read_bytes())
    assert d["format"] == "solidcraft/88" and len(d["occurrences"]) == 314
    return d


def solve_frames(d, cables):
    links = map_links(d)
    features = d["features"]
    d["features"] = []
    src = CACHE / "skeleton.json"
    dst = CACHE / "driven.json"
    src.write_text(json.dumps(d))
    steps = []
    for p in cables:
        a = p.label
        if p.number > 8:
            index = p.number - 9
            drive = REFERENCE["drive_axes"][p.number - 1]
            rotor = links["part_1" + (f"_{index}" if index else "")][0]
            steps.extend(
                [
                    command("joint.delete", joint=f"fastened_1_{[19, 21, 20][index]}"),
                    command(
                        "joint.as_built",
                        name=f"XM430 {a}",
                        type="revolute",
                        a=links[drive["id"]][0],
                        b=rotor,
                        at={
                            "occurrence": rotor,
                            "point": p.center.tolist(),
                            "z": p.axis.tolist(),
                        },
                    ),
                ]
            )
        group = f"Seil {a} - {p.route['finger']} {p.route['role'].replace('/', ' + ')}"
        *_, t, e = spool(p)
        steps.extend(
            [
                command("component.create", parent=0, name=group, grounded=True),
                command("component.create", name=f"Marke {a}"),
                command(
                    "joint.as_built",
                    name=f"Hub {a}",
                    type="slider",
                    a=group + ":1",
                    b=f"Marke {a}:1",
                    at={
                        "occurrence": group + ":1",
                        "point": e.tolist(),
                        "z": unit(t - e).tolist(),
                    },
                ),
            ]
        )
    steps.extend(
        [
            command("component.activate", component=0),
            command(
                "parameters.add",
                name="Zugphase",
                expression="0",
                unit="",
                comment="Studienindex 0 bis 20. Nur mit Studie verstellen.",
            ),
        ]
    )
    for k, name in enumerate(STUDIES):
        frames = study(name)
        indices = np.r_[np.arange(LEVELS + 1), np.arange(LEVELS - 1, -1, -1)]
        params = [
            {
                "step": i,
                "name": "Zugphase",
                "value": str(int(v) + k * LEVELS if v else 0),
            }
            for i, v in enumerate(indices)
        ]
        keys = []

        def add(joint, series, keys=keys):
            keys.append(
                {
                    "joint": joint,
                    "points": [[i, float(x)] for i, x in enumerate(series)],
                }
            )

        for j in frames[0]:
            add(j, [sign(j) * frame[j] for frame in frames])
        for p in cables:
            s = np.array([stroke(p, frame) for frame in frames])
            add(f"Hub {p.label}", s)
            add(
                ("XL330 " if p.number <= 8 else "XM430 ") + p.label,
                np.degrees(s / spool(p)[2]),
            )
        steps.append(
            command(
                "motion.study", name=name, steps=2 * LEVELS, keys=keys, params=params
            )
        )
    results = execute("axes", steps + [command("joint.list", summary=True)], src, dst)
    report = results[-1]
    assert not report["conflicts"] and not report["floating"], report.get("floating")
    d = json.loads(dst.read_bytes())
    d["features"] = features
    # Preserve the old studies for comparison and distinguish their independent motions.
    for s in d["assembly"]["studies"][: -len(STUDIES)]:
        s["name"] = "Alt - " + s["name"]
    d["assembly"]["studies"].sort(key=lambda s: s["name"].startswith("Alt"))
    return d


def moving_nodes(p, angles):
    matrix = np.eye(3)
    offset = np.zeros(3)
    result = [p.end[-1]]
    for i, (name, (_, points)) in enumerate(zip(chain(p), p.moving)):
        theta = angles[name]
        _, arc = bridge(p, i, theta)
        origin, axis = hinge(name)
        rot = Rotation.from_rotvec(np.deg2rad(theta) * axis).as_matrix()
        if not name.endswith("CMC"):
            # Consistent number of nodes even after lift-off.
            if len(arc):
                grid = np.linspace(0, len(arc) - 1, 7)
                support = np.column_stack(
                    [np.interp(grid, np.arange(len(arc)), a) for a in arc.T]
                )
                if norm(arc[0] - arc[-1]) < 0.08:
                    support = np.linspace(
                        arc[0] - 0.05 * unit(arc[-1] - arc[0]),
                        arc[-1] + 0.05 * unit(arc[-1] - arc[0]),
                        7,
                    )
            else:
                start = p.end[-1] if not i else p.moving[i - 1][1][-1]
                support = np.linspace(start, origin + rot @ (points[0] - origin), 9)[
                    1:-1
                ]
            result.extend(support @ matrix.T + offset)
        offset += matrix @ (origin - rot @ origin)
        matrix = matrix @ rot
        result.extend(points @ matrix.T + offset)
    return np.array(result)


def winding(p, q):
    center, axis, r, t, _e = spool(p)
    base = wrap(p)
    angle = len(base) - 1
    start = unit(np.cross(axis, np.cross(p.bore - center, axis)))
    tangent = (t - center) / r
    initial = np.arctan2(np.cross(tangent, start) @ axis, tangent @ start) % (2 * np.pi)
    delta = stroke(p, q) / r
    curve = Rotation.from_rotvec(
        np.linspace(initial + delta, 0, angle)[:, None] * axis
    ).apply(tangent)
    knot = center + Rotation.from_rotvec(delta * axis).apply(p.bore - center)
    return np.vstack([knot, center + r * curve])


class Design:
    def __init__(self, d):
        self.d = d
        self.count = 0
        self.components = {c["name"]: c["id"] for c in d["components"]}
        self.palette = d.setdefault("appearances", {}).setdefault("bodies", {})

    def uid(self):
        self.d["next_id"] += 1
        return self.d["next_id"] - 1

    def parameter(self, name, expr, unit="mm", comment=""):
        self.d["params"].append(
            {
                "name": name,
                "expr": str(expr),
                "unit": unit,
                "model": False,
                "comment": comment,
            }
        )

    def feature(self, component, kind, name, num, op="new_body", target=None, **data):
        dims = [f"d{x + 1}" for x in range(self.count, self.count + num)]
        self.count += num
        body = (
            {"body_names": [name], "requested_body_names": [name]}
            if target is None
            else {"participants": [target]}
        )
        self.d["features"].append(
            dict(
                id=self.uid(),
                name=name,
                type=kind,
                suppressed=False,
                param_names=dims,
                component=component,
                operation=op,
                **body,
                **data,
            )
        )

    def color(self, name, p):
        self.palette[name] = {
            "name": p.label,
            "color": list(bytes.fromhex(p.color[1:])),
            "opacity": 1.0,
        }

    def points(self, name, samples):
        for i, node in enumerate(samples.transpose(1, 2, 0)):
            pt = []
            for a, values in enumerate(node):
                if np.ptp(values) < 1e-6:
                    pt.append(float(values[0]))
                    continue
                var = f"{name}_{i}_{'xyz'[a]}"
                terms = [f"{values[0]:.7f} mm"]
                for k, value in enumerate(values[1:], 1):
                    if abs(value - values[0]) > 1e-7:
                        terms.append(f"{value - values[0]:+.7f} mm * K_{k}")
                self.parameter(var, "".join(terms))
                pt.append(var)
            yield pt

    def trace(self, p, group, label, points):
        for j, (a, b) in enumerate(itertools.pairwise(points)):
            name = f"{p.label} {label} {j + 1:02}"
            if any(isinstance(v, str) for v in [*a, *b]):

                def mm(u):
                    return u if isinstance(u, str) else f"{u:.9f} mm"

                diff = [f"({mm(u)}-({mm(v)}))" for u, v in zip(b, a)]
                axis = [f"{d}/(1 mm)" for d in diff]
                height = "sqrt(" + "+".join(f"{d}^2" for d in diff) + ")"
            else:
                delta = np.subtract(b, a)
                if norm(delta) < 1e-6:
                    continue
                axis = unit(delta).tolist()
                height = str(norm(delta))
            self.feature(
                group,
                "cylinder",
                name,
                2,
                base=list(a),
                axis=axis,
                height=height,
                radius="AnzeigeD/2",
            )
            self.color(name, p)

    def cables(self, cables):
        self.parameter(
            "AnzeigeD",
            "0.75 mm",
            comment="Nur Darstellung der Seilachse, 0.6 bis 1.2 mm",
        )
        for i in range(1, 2 * LEVELS + 1):
            self.parameter(f"K_{i}", f"max(0,1-abs(Zugphase-{i}))", "")
        poses = [study(STUDIES[0])[0]] + [
            q for n in STUDIES for q in study(n)[1 : LEVELS + 1]
        ]
        # Give every body its own component owner so a single eye toggles a whole cable.
        for p in cables:
            group = next(
                v
                for k, v in self.components.items()
                if k.startswith(f"Seil {p.label} ")
            )
            xyz = fixed(p, VIA[p.number - 1])
            self.trace(p, group, "PTFE", xyz.tolist())
            marker = f"Hubmarke {p.label}"
            self.feature(
                self.components[f"Marke {p.label}"],
                "sphere",
                marker,
                1,
                center=(0.35 * xyz[0] + 0.65 * xyz[1]).tolist(),
                radius="1.25",
            )
            self.color(marker, p)
            for prefix, title, fn in [
                ("W", "Wicklung", winding),
                ("F", "Finger", moving_nodes),
            ]:
                samples = np.array([fn(p, q) for q in poses])
                pts = list(self.points(prefix + p.label, samples))
                self.trace(p, group, title, pts)
                knot = f"{title} Knoten {p.label}"
                self.feature(
                    group,
                    "sphere",
                    knot,
                    1,
                    center=pts[0 if prefix == "W" else -1],
                    radius="0.85",
                )
                self.color(knot, p)


def save(d, stem, target):
    path = CACHE / f"{stem}.json"
    path.write_text(json.dumps(d))
    subprocess.run(
        [
            "solidcraft-cli",
            "run",
            path,
            "--save",
            target,
            "--json-out",
            CACHE / f"{stem}-metrics.json",
        ],
        check=True,
    )


def build(count=11, templates=True):
    cables = list(paths())[:count]
    d = solve_frames(original(), cables)
    design = Design(d)
    if templates:
        from native import rebuild

        rebuild(design)
    design.cables(cables)
    if count < 11:
        d["features"] = d["features"][52:]
        save(d, "trial", CACHE / "trial.sc")
    else:
        save(d, "assembled", MODEL)


if __name__ == "__main__":
    build()
