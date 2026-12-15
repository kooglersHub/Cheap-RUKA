"""RUKA V1 only. Extract the relevant STEP channel surfaces in assembly coordinates."""

import hashlib
import json
import re
from dataclasses import dataclass
from functools import cache

import numpy as np
from scipy.interpolate import BSpline
from scipy.spatial.transform import Rotation

from build import HERE, REFERENCE, transform

# Mounting photo ID, wrist number, palm number (colour!), top face, wrist
# surface, palm surface, knuckle bore / thumb attachment surface, colour.
ROUTES = [
    (11, 2, 2, 32, 5, 20, 32, "#c92a55"),
    (8, 3, 3, 28, 6, 34, 86, "#db6200"),
    (10, 1, 1, 36, 4, 33, 75, "#82174e"),
    (9, 4, 4, 24, 3, 27, 47, "#ed9f00"),
    (5, 5, 5, 54, 9, 28, 102, "#156ac0"),
    (6, 8, 8, 51, 8, 25, 98, "#00866a"),
    (7, 7, 7, 62, 7, 35, 97, "#65a20a"),
    (4, 6, 6, 58, 10, 23, 101, "#00afdb"),
    (1, 10, 9, 44, 1, 19, 18, "#7022ac"),
    (2, 11, 11, 48, 2, 45, 19, "#544ed1"),
    (3, 9, 10, 40, 0, 44, 20, "#db499b"),
]
PARTS = {g["part"]: g | {"digest": key} for key, g in REFERENCE["geometries"].items()}
POSES = {i["urdf_link"]: np.array(transform(i)) for i in REFERENCE["instances"]}
TOPOLOGY = {
    item["upstream_motor_id"]: item
    for item in REFERENCE["transmission"]["published_topology"]["routes"]
}
GUIDES = HERE / "kanaele.json"


def world(link, points):
    t = POSES[link]
    return np.asarray(points) @ t[:3, :3] + t[3, :3]


def face(name, index):
    return next(
        f for f in PARTS[name]["analytic_faces_local"] if f["face"] == f"Face{index}"
    )


@cache
def source(name):
    part = PARTS[name]
    data = (HERE.parent / part["step_file"]).read_bytes()
    if hashlib.sha256(data.split(b"ENDSEC;", 1)[1]).hexdigest() != part["digest"]:
        raise ValueError(f"STEP mismatch {name}")
    return re.sub(r"\s+", "", data.decode("latin1"))


@cache
def surfaces(name):
    text = source(name)
    points = {
        i: np.fromstring(v, sep=",") * 1000
        for i, v in re.findall(r"#(\d+)=CARTESIAN_POINT\('',\((.*?)\)\);", text)
    }
    pattern = r"B_SPLINE_SURFACE(?:_WITH_KNOTS)?\((?:'',)?\d+,\d+,\((\(#.*?\))\),\."
    result = []
    for match in re.finditer(pattern, text):
        grid = np.array(
            [
                [points[k] for k in re.findall(r"#(\d+)", row)]
                for row in match[1].split("),(")
            ]
        )
        result.append((grid, text[match.end() : match.end() + 480]))
    return result


def channel(name, index, count=7):
    grid, tail = surfaces(name)[index]
    if name == "Wrist":
        # Diametrically opposed poles, equal unit weights in the path direction.
        np.testing.assert_allclose(
            np.linalg.norm(grid[0] - grid[3], axis=1), 4.5, atol=0.15
        )
        poles = (grid[0] + grid[3]) / 2
        groups = re.findall(r"\(([\d.,E+-]+)\)", tail)
        knots = np.repeat(
            np.fromstring(groups[3], sep=","),
            np.fromstring(groups[1], sep=",", dtype=int),
        )
    else:
        assert grid.shape[1] == 4 and grid.shape[0] >= 30
        poles = (grid.min(0) + grid.max(0)) / 2
        knots = [0] * 4 + [1] * 4
    curve = BSpline(knots, poles, 3)
    return curve(np.linspace(knots[0], knots[-1], count))


def groove():
    # The junction of the two XM spline flanks is a circle, not a torus.
    text = source("Part 1")
    entities = dict(re.findall(r"#(\d+)=(.*?);", text))
    for ref, radius in re.findall(r"CIRCLE\('',#(\d+),([^)]+)\)", text):
        if abs(float(radius) * 1000 - 11.35) < 1e-5:
            point = re.search(r"#(\d+)", entities[ref])[1]
            center = (
                np.fromstring(entities[point].split("(")[2].split(")")[0], sep=",")
                * 1000
            )
            assert np.linalg.norm(center[:2]) < 1e-6
            return float(radius) * 1000, center[2]
    raise ValueError("XM groove missing")


def distal_tip(link, name, face_id):
    f = face(name, face_id)
    x, y, z = f["origin_mm"]
    # Inner mouth of the transverse knot bridge. The return strand is a knot allowance.
    return world(link, [[x + 4, 0, 5.6], [x, 1.3, z], [x - 1.4, y, z], [x - 3.5, y, z]])


def finger(num, knuckle):
    route = TOPOLOGY[ROUTES[num - 1][0]]
    pinky = route["finger"] == "Kleiner Finger"
    pair = "pinky + ring" if num <= 4 else "index + middle"
    kn = face("tophand - " + pair, knuckle)
    k_link = "tophand___" + pair.replace(" + ", "___")
    p = np.array(kn["origin_mm"])
    axis = np.array(kn["axis"])
    end = world(k_link, [p + axis * 2.9, p + axis * 0.8])
    suffix = ""
    if not pinky:
        suffix = {"Zeigefinger": "_1", "Ringfinger": "_2", "Mittelfinger": ""}[
            route["finger"]
        ]
    links = [
        ("pinky" if pinky else "finger") + f"___joint_{j}" + suffix for j in (1, 2, 3)
    ]
    family = "Pinky" if pinky else "Finger"
    if route["role"] == "MCP":
        x = face(family + " - Joint 1", 38 if pinky else 34)["origin_mm"][0]
        groups = [[[35 if pinky else 38, 0, 7.35], [x, 0, 7.35], [x, 0, 9.5]]]
    else:
        groups = [
            [[35 if pinky else 38, 0, 3.8], [17 if pinky else 19, 0, 7.2]],
            [[4 if pinky else 5.5, 0, 6.35], [-7 if pinky else -8.5, 0, 6.35]],
            [[-20.1 if pinky else -18.8, 0, 6.35]],
        ]
    moving = [(link, world(link, g)) for link, g in zip(links, groups)]
    if len(groups) > 1:
        tip = distal_tip(links[2], family + " - Joint 3", 69 if pinky else 55)
        moving[-1] = (links[2], np.vstack([moving[-1][1], tip]))
    return end, moving


def thumb(num, index):
    end = world("thumb_attachment", channel("thumb attachment", index, 4)[::-1])
    x, y, _ = face("thumb attachment", {9: 26, 10: 25, 11: 24}[num])["origin_mm"]
    end = np.vstack([end, world("thumb_attachment", [x, y, 1])])
    a, b, c = ["thumb___joint_" + str(j) for j in (1, 2, 3)]
    if num == 9:
        x, y, _ = face("Thumb - Joint 1", 48)["origin_mm"]
        loop = world(
            "thumb_attachment",
            [
                [14.1, 49.85, -3.5],
                [15.4, 49.85, -7],
                [18.7, 49.85, -9.2],
                [21.85, 49.85, -9.6],
                [25, 49.85, -9.2],
                [27.2, 49.85, -7.2],
            ],
        )
        return np.vstack([end, loop]), [
            (
                a,
                world(
                    a, [[7.397, -0.378, 7.237], [8.681, -0.6, 5.549], [x - 1.9, y, 4.5]]
                ),
            )
        ]
    end = np.vstack(
        [
            end,
            world(
                "thumb_attachment",
                [[x, y, -3], [x + 1.6, y, -5.3], [26.8, y, -5.25], [28.2, y, -4.6]],
            ),
        ]
    )
    loft = channel("Thumb - Joint 1", 12 if num == 10 else 17)
    moving = [(a, world(a, loft if num == 10 else loft[::-1]))]
    if num == 10:
        anchor = face("Thumb - Joint 2", 29)["origin_mm"]
        moving.append(
            (
                b,
                world(
                    b,
                    [
                        [9.171, -2.758, 6.342],
                        [7.121, -2.177, 5.804],
                        [4.995, -1.782, 5.725],
                        [0.637, -1.146, 5.989],
                        [-7.425, 0, 6.55],
                        anchor,
                    ],
                ),
            )
        )
    else:
        moving.extend(
            [
                (
                    b,
                    world(
                        b,
                        [
                            [12.31, 1.69, 1.81],
                            [11.098, 0.983, 2.377],
                            [10.526, 0.621, 2.72],
                            [9.878, 0.436, 2.978],
                            [8.183, 0.297, 3.104],
                            [6.221, 0.274, 3.374],
                            [2.155, 0.486, 4.007],
                            [-10.45, 0, 6.15],
                        ],
                    ),
                ),
                (
                    c,
                    np.vstack(
                        [
                            world(c, [-20.3, 0, 6.3]),
                            distal_tip(c, "Thumb - Joint 3", 55),
                        ]
                    ),
                ),
            ]
        )
    return end, moving


def extract():
    fs = json.loads(
        (HERE.parent / "freecad-ruka/featurescript-parameter.json").read_bytes()
    )
    assert all(
        any(
            f["file"] == name and "1.8 mm" in [p["expression"] for p in f["parameters"]]
            for f in fs
        )
        for name in ("XM-430 Pulley.fs", "XL330 Pulley.fs")
    )
    xm_r, xm_plane = groove()
    result = []
    for num, (_, _, _, hole, wrist, palm, knuckle, _) in enumerate(ROUTES, 1):
        drive = REFERENCE["drive_axes"][num - 1]
        xm = num > 8
        idx = num - 9 if xm else num - 1
        link = ("part_1" if xm else "pulley") + (f"_{idx}" if idx else "")
        axis = Rotation.from_quat(drive["axis_frame"]["quaternion_xyzw"]).apply(
            [0, 0, 1]
        )
        radius = xm_r if xm else drive["pulley"]["groove_bottom_radius_mm"]
        center = world(
            link, [0, 0, xm_plane] if xm else drive["pulley"]["groove"]["origin_mm"]
        )
        bore = face("Part 1" if xm else "Pulley", 18 if xm else 5)
        tip = np.array(bore["origin_mm"])
        if not xm:
            tip[0] *= -1
        tip[0] = np.copysign(np.sqrt(radius**2 - tip[2 if not xm else 1] ** 2), tip[0])
        top = world("top_panel", face("Top Panel", hole)["origin_mm"])
        tube = world("wrist", channel("Wrist", wrist, 41))
        if num <= 3:
            tube = tube[:27]  # remaining spline poles extend into trimmed outlet wall
        tube = tube[tube[:, 2] > top[2] + 0.5][::-5][::-1]
        palm_pts = world("thumb_attachment", channel("palm", palm)[::-1])
        end, moving = thumb(num, knuckle) if xm else finger(num, knuckle)
        result.append(
            {
                "number": num,
                "center": center,
                "axis": axis,
                "core": radius,
                "bore": world(link, tip),
                "top": top,
                "wrist": tube,
                "palm": palm_pts,
                "end": end,
                "moving": moving,
            }
        )
    GUIDES.write_text(
        json.dumps(result, default=lambda a: a.round(7).tolist(), indent=1)
    )


@dataclass
class Cable:
    number: int
    center: np.ndarray
    axis: np.ndarray
    core: float
    bore: np.ndarray
    top: np.ndarray
    wrist: np.ndarray
    palm: np.ndarray
    end: np.ndarray
    moving: list
    diameter: float = 0.75

    @property
    def label(self):
        return f"A{self.number:02}"

    @property
    def route(self):
        return TOPOLOGY[ROUTES[self.number - 1][0]]

    @property
    def color(self):
        return ROUTES[self.number - 1][-1]


def paths(diameter=0.75):
    for data in json.loads(GUIDES.read_bytes()):
        groups = [(link, np.array(p)) for link, p in data.pop("moving")]
        yield Cable(
            **{k: np.array(v) if isinstance(v, list) else v for k, v in data.items()},
            moving=groups,
            diameter=diameter,
        )


if __name__ == "__main__":
    extract()
    for p in paths():
        print(
            p.label,
            *[
                v.round(1)
                for v in [
                    p.center,
                    p.top,
                    p.wrist[-1],
                    p.palm[0],
                    p.end[-1],
                    p.moving[0][1][0],
                ]
            ],
        )
