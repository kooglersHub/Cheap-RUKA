"""Editable interface masters in the original assembly, hidden from normal BOM views."""

import json

import numpy as np

from mechanism import CACHE, command, execute
from routing import POSES, paths

GROUP = "V1 Schnittstellen"
PARAMS = {
    "XL_B": (20.2, "Breite XL-Fenster, 20.1 bis 20.3"),
    "XL_H": (34.2, "Hoehe XL-Fenster, 34.1 bis 34.3"),
    "XL_D": (2, "Montagebohrung, 1.9 bis 2.1"),
    "XM_B": (46.8, "XM-Ausschnitt unten und Mitte, 46.7 bis 46.9"),
    "Deck_T": (8, "Deckplatte, 7.9 bis 8.1"),
    "Sitz_D": (3, "Seilauslass, 2.9 bis 3.1"),
    "Schlitz": (1, "Montageschlitz, 0.9 bis 1.1"),
    "Boden_T": (6, "Bodenstaerke, 5.9 bis 6.1"),
    "XL_R": (8.9, "XL Nutgrund, 8.85 bis 8.95"),
    "XM_R": (11.35, "XM Nutgrund, 11.3 bis 11.4"),
    "Anker_D": (1.8, "Querbohrung, 1.75 bis 1.85"),
    "XL_LK": (12.6, "Lochkreis XL, 12.5 bis 12.7"),
    "XM_LK": (16, "Lochkreis XM, 15.9 bis 16.1"),
}


def windows(side):
    for y, z in [(-10.1, 87.3), (15.1, 87.3), (-15.1, 123.5), (10.1, 123.5)]:
        yield -side * y, z


def layout(design):
    d = design.d
    imports = d["features"]
    d["features"] = []
    src = CACHE / "masterframes.json"
    src.write_text(json.dumps(d))
    steps = [
        command("parameters.add", name=k, expression=f"{v} mm", unit="mm", comment=c)
        for k, (v, c) in PARAMS.items()
    ]
    steps.append(command("component.create", name=GROUP, parent=0, grounded=True))
    for side in (-1, 1):
        name = "XL links" if side == 1 else "XL rechts"
        steps.extend(
            [
                command(
                    "sketch.create",
                    plane="YZ",
                    offset=27.5 * side,
                    name=f"Profil {name}",
                )
            ]
        )
        # Expressions place both coordinates of each vertex, including all eight
        # relieved corners. Use one profile for stock minus four openings.
        outer = [
            [f"{x}+0*XL_B", f"{y}+0*XL_H"]
            for x, y in [(-27.5, 48), (27.5, 48), (27.5, 147.6), (-27.5, 147.6)]
        ]
        steps.append(command("sketch.line", points=outer + [outer[0]]))
        for i, (y, z) in enumerate(windows(side)):
            points = []
            for dy, dz in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
                u = f"{y} + ({dy})*XL_B/2"
                v = f"{z} + ({dz})*XL_H/2"
                pair = [[u + f"-({dy})*8", v], [u, v + f"-({dz})*8"]]
                points.extend(pair if dy != dz else pair[::-1])
            steps.append(command("sketch.line", points=points + [points[0]]))
        steps.extend(
            [
                command("sketch.solve"),
                command("sketch.finish"),
                command(
                    "solid.extrude",
                    sketch=f"Profil {name}",
                    distance=17.5,
                    direction="positive" if side > 0 else "negative",
                    operation="new",
                    body_name=name,
                    name=f"Rohteil {name}",
                ),
            ]
        )
    steps.append(command("component.activate", component=0))
    out = CACHE / "profile.json"
    r = execute("profiles", steps, src, out)
    for step, res in zip(steps, r):
        if step["command"] == "sketch.solve":
            print(res, flush=True)
            assert res["dof"] == 0
    d.update(json.loads(out.read_bytes()))
    design.count = max(
        [int(n[1:]) for f in d["features"] for n in f.get("param_names", [])] + [0]
    )
    d["features"] = imports + d["features"]
    occ = d["occurrences"][-1]
    d.setdefault(
        "visibility",
        {
            "hidden_bodies": [],
            "hidden_occurrences": [],
            "hidden_origin": [],
            "hidden_sketches": [],
            "shown_sketches": [],
        },
    )["hidden_occurrences"].append([occ["id"]])
    return occ["component"]


class Stock:
    def __init__(self, design, group, name):
        self.design, self.group, self.name = design, group, name
        self.index = 0

    def make(self, kind, count, op, title, **data):
        self.index += 1
        new = op == "new_body"
        label = self.name if new else f"{self.name} {self.index:02} {title}"
        self.design.feature(
            self.group, kind, label, count, op, None if new else self.name, **data
        )

    def box(self, corner, sizes, op="cut", title="Tasche"):
        self.make(
            "box",
            3,
            op,
            title,
            corner=corner,
            **dict(zip(["length", "width", "height"], map(str, sizes))),
        )

    def drill(self, base, radius, depth, axis=2, op="cut", title="Bohrung"):
        self.make(
            "cylinder",
            2,
            op,
            title,
            axis=np.eye(3)[axis].tolist(),
            base=base,
            radius=str(radius),
            height=str(depth),
        )


def side_plate(s, side):
    for y, z in windows(side):
        s.box(
            [29 if side > 0 else -46, f"{y}-XL_B/2", f"{z}-XL_H/2"],
            [17, "XL_B", "XL_H"],
            title="Motorfenster",
        )
        for dy in (-8, 8):
            for dz in (-15, 15):
                s.drill(
                    [26.5 if side > 0 else -30, y + dy, z + dz],
                    "XL_D/2",
                    4,
                    0,
                    title="XL Lochbild",
                )
    for z in [73.2, 109.4]:
        s.box(
            [32 if side > 0 else -39.375, -29, z],
            [7.375, 58, 28.2],
            title="Freistellung",
        )
    s.box(
        [35.5 if side > 0 else -46, -12.475, 47],
        [10.5, 22.17, 9.1],
        title="Bodenlasche",
    )
    for y in [-19.95, 5.5]:
        s.drill([side * 38.25, y, 141.6], "m5_insert_hole/2", 7)
    for y in [-22.85, 22.85]:
        s.drill([side * 40.35, y, 47], "m3_insert_hole/2", 7)
    for z in [51.52, 144.08]:
        s.drill([27 if side > 0 else -46, 15.44, z], "m3_screw_hole/2", 19, 0)
        s.drill([31.5 if side > 0 else -46, 15.44, z], "m3_socket_hole/2", 14.5, 0)
    s.drill([27 if side > 0 else -36, -1.39, 51.65], "m3_insert_hole/2", 9, 0)
    for z in [48, 142.6]:
        s.box([26 if side > 0 else -46, -28, z], [20, 2.55, 5], title="Frontanschluss")
        s.drill([side * 31.875, -26, z + 2.5], "m2_insert_hole/2", 8.55, 1)


def thumb(s):
    s.box([-27.4, 10, 48], [54.8, 17.5, 99.6], "new_body")
    for x, z, b, h in [
        (-26.7, 54.9, "XM_B", 28.5),
        (-22.5, 83.4, "XM_B", 28.7),
        (-28.4, 112.1, 47.6, 28.6),
    ]:
        s.box([x, 9, z], [b, 20, h], title="XM Fenster")
    for z, xs in [(47, [-19.25, 4.75]), (140, [-12.05, 11.95])]:
        for x in xs:
            for y in [12.29, 24.29]:
                s.drill([x, y, z], "xm430_screw_hole/2", 9)
                s.drill(
                    [x, y, 47 if z == 47 else 144.8],
                    "XM430_screw_inset_diameter/2",
                    3.8,
                )
    for z in [61.2, 77.2, 89.7, 105.7, 118.3, 134.3]:
        s.drill([-28, 24.29, z], "xm430_screw_hole/2", 56, 0)
        s.drill(
            [24.7 if 80 < z < 110 else 22, 24.29, z],
            "XM430_screw_inset_diameter/2",
            6,
            0,
        )
        if 80 < z < 110:
            s.drill([-28, 24.29, z], "XM430_screw_inset_diameter/2", 3.3, 0)
    for x in [-16, 16]:
        s.drill([x, 18.75, 141.6], "m5_insert_hole/2", 7)
    for x in [-28, 21.4]:
        for z in [51.52, 144.08]:
            s.drill([x, 15.44, z], "m3_insert_hole/2", 6.6, 0)


def deck(s):
    s.box([-58.5, -27.5, 147.6], [117, 68.5, "Deck_T"], "new_body")
    for x, y, b, h in [
        (-59, -11.75, 8.5, 40.7),
        (50.5, -28, 9, 39.75),
        (-11.75, 33, 35.7, 9),
    ]:
        s.box([x, y, 152.6], [b, h, 4], title="PTFE Gegenlager")
    for p in paths():
        x, y, _ = np.round(p.top, 3)
        s.drill([x, y, 147], "Sitz_D/2", 6, title=p.label + " Durchlass")
        if p.number > 8:
            s.box([f"{x}-Schlitz/2", y, 147], ["Schlitz", 5, 6], title="Einfädeln")
        else:
            s.box(
                [x if x > 0 else x - 5, f"{y}-Schlitz/2", 147],
                [5, "Schlitz", 6],
                title="Einfädeln",
            )
    for side in (-1, 1):
        for x, y in [(38.25, -19.95), (38.25, 5.5), (16, 18.75)]:
            s.drill([side * x, y, 147], "m5_screw_hole/2", 10)
            s.drill([side * x, y, 149.6], "m5_socket_hole/2", 7)
        s.drill([side * 16, -21.5, 147], 2.75, 10)
        s.drill([side * 16, -21.5, 147], 4.5, 4.6)
    for x in [-30.866, 40.85]:
        s.drill([x, 33.375, 148.6], 3, 8)


def base(s):
    s.box([-45, -27.5, "48-Boden_T"], [90, 55, "Boden_T"], "new_body")
    for side in (-1, 1):
        s.box(
            [35.6 if side > 0 else -45, -12.375, 47.8],
            [9.4, 21.97, 8.2],
            "join",
            "Lasche",
        )
        s.drill([35 if side > 0 else -46, -1.39, 51.65], 1.65, 11, 0)
        s.drill([38.6 if side > 0 else -46, -1.39, 51.65], 2.85, 7.4, 0)
        for y in [-22.85, 22.85]:
            s.drill([40.35 * side, y, 41], "m3_screw_hole/2", 8)
            s.drill([40.35 * side, y, 41], "m3_socket_hole/2", 4)
        for x, y in [
            (31.5 * side, 0),
            (17.67767 * side, -17.67767),
            (17.67767 * side, 17.67767),
        ]:
            s.drill([x, y, 41], "m6_screw_hole/2", 8)
            s.drill([x, y, 45.5], "m6_socket_hole/2", 4)


def pulley(s, xm):
    # Local Z is the reel axis. Place one editable example at its actual seat.
    outer, h, depth, hub, center = (
        (12.85, 5, 2.05, 9.9, 4.1) if xm else (10, 6, 2.8, 8.1, 1.5)
    )
    z = 1.983325 if xm else 3
    prefix = "XM" if xm else "XL"
    s.drill([0, 0, 0], outer, h, op="new_body")
    s.drill([0, 0, -1], hub, depth + 1, title="Horn")
    s.drill([0, 0, -1], center, h + 2, title="Welle")
    for k in [-1, 1]:
        for a in range(2):
            pt = [0, 0, -1]
            pt[a] = f"{k}*{prefix}_LK/2"
            s.drill(pt, 1.25, h + 2, title="Lochkreis")
    minor = 1.85 if xm else 3.39090909
    s.make(
        "torus",
        2,
        "cut",
        "Nut",
        center=[0, 0, z],
        major=f"{prefix}_R+{minor}",
        minor=str(minor),
    )
    for side in [-1, 1]:
        s.drill(
            [-15, side * (4.926 if xm else 2.553), z if xm else 3.05],
            "Anker_D/2",
            30,
            0,
            title="Seilanker",
        )


def rebuild(design):
    group = layout(design)
    for side in (-1, 1):
        side_plate(Stock(design, group, "XL links" if side > 0 else "XL rechts"), side)
    thumb(Stock(design, group, "XM Platte"))
    deck(Stock(design, group, "PTFE Deckplatte"))
    base(Stock(design, group, "Bodenplatte"))
    for xm in (False, True):
        d = design.d
        name = "Muster XM" if xm else "Muster XL"
        comp = design.uid()
        occ = design.uid()
        d["components"].append(
            {
                "id": comp,
                "name": name,
                "parent": group,
                "identification_color_index": d["next_component_color_index"],
            }
        )
        d["next_component_color_index"] += 1
        pose = POSES["part_1" if xm else "pulley"].copy()
        if not xm:
            # The XL underside is at local y=-6, its face at y=0.
            pose[3, :3] -= 6 * pose[1, :3]
            pose[[1, 2]] = pose[[2, 1]]
            pose[1] *= -1
        d["occurrences"].append(
            {
                "id": occ,
                "name": name + ":1",
                "parent": group,
                "component": comp,
                "grounded": True,
                "transform": pose.tolist(),
            }
        )
        pulley(Stock(design, comp, name), xm)


if __name__ == "__main__":
    from solidcables import Design, original, save

    d = original()
    d["features"] = []
    design = Design(d)
    rebuild(design)
    save(d, "mastertest", CACHE / "master.sc")
