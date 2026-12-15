"""Sample the proposed paths against evaluated SolidCraft surfaces (mm)."""

import itertools
import json
import subprocess

import igl
import numpy as np
from scipy.optimize import minimize
from scipy.spatial import cKDTree

from build import HERE, REFERENCE, transform
from cables import fixed, study
from mechanism import CACHE, OUTPUT
from routing import POSES, paths

SETS = {
    "Pinky": (
        "Pinky",
        "Finger",
        "Motor Panel",
        "Top Panel",
        "Part 1",
        "Pulley",
        "Base Plate",
        "Front Panel",
        "Dowel Pin",
    ),
    "Wrist": ("Wrist", "palm", "tophand", "backhand", "thumb attachment"),
    "Thumb": ("Thumb - Joint 2", "Thumb - Joint 3", "Thumb Panel", "XM430"),
}
FREE = HERE / "freilauf.json"


def snapshots(model=OUTPUT):
    for key, prefixes in SETS.items():
        names = [
            g["part"]
            for g in REFERENCE["geometries"].values()
            if g["part"].startswith(prefixes)
        ]
        subprocess.run(
            [
                "solidcraft-cli",
                "export-snapshot",
                model,
                "--out",
                CACHE / (key + ".json"),
                "--tolerance",
                "0.02",
                *[arg for name in names for arg in ("--body", name)],
            ],
            check=True,
        )


def meshes():
    for key in SETS:
        for b in json.loads((CACHE / (key + ".json")).read_bytes())["bodies"]:
            items = [
                i
                for i in REFERENCE["instances"]
                if REFERENCE["geometries"][i["geometry"]]["part"] == b["name"]
            ]
            local = np.c_[b["positions"], np.ones(len(b["positions"]))] @ np.linalg.inv(
                np.array(transform(items[0]))
            )
            faces = np.array([t for f in b["faces"] for t in f["triangles"]])
            for i in items:
                yield (
                    b["name"],
                    i["urdf_link"],
                    (local @ np.array(transform(i)))[:, :3],
                    faces,
                )
    # Face 30 of Thumb 1 fails the strict exchange mesher, use Onshape's original URDF mesh.
    import trimesh

    link = "thumb___joint_1"
    mesh_path = (
        HERE.parent
        / "Full assembly parts"
        / "ruka_full_assembly_xm430_xl330"
        / "meshes"
        / "Thumb___Joint_1.stl"
    )
    m = trimesh.load(mesh_path)
    yield (
        "Thumb - Joint 1",
        link,
        m.vertices * 1000 @ POSES[link][:3, :3] + POSES[link][3, :3],
        m.faces,
    )


class Surface:
    def __init__(self, triangles):
        self.v = np.ascontiguousarray(triangles.reshape(-1, 3))
        self.f = np.arange(len(self.v), dtype=np.int64).reshape(-1, 3)
        self.normals = np.cross(
            triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]
        )
        self.tree = igl.AABB()
        self.tree.init(self.v, self.f)

    def query(self, p):
        sq, i, hit = self.tree.squared_distance(self.v, self.f, np.ascontiguousarray(p))
        side = np.einsum("ij,ij->i", p - hit, self.normals[i])
        d = np.sqrt(sq) * np.where(side >= 0, 1, -1)
        return d, (p - hit) / np.where(abs(d) < 1e-10, 1, d)[:, None]


def dense(points, step=0.4):
    return np.vstack(
        [
            np.linspace(a, b, max(2, int(np.ceil(np.linalg.norm(a - b) / step)) + 1))
            for a, b in itertools.pairwise(points)
        ]
    )


def optimised(surface, seed=None):
    # One curve per tube. Discrete bending cost plus clearance barriers on
    # intermediate samples, retaining the two measured ports at either end.
    cables = list(paths())
    n = 12
    initial = np.array([fixed(p)[3 + len(p.wrist) :][:n] for p in cables])
    if seed is not None:
        initial = np.array(seed)
    start = np.array([p.wrist[-1] for p in cables])
    stop = np.array([p.palm[0] for p in cables])
    mid = np.linspace(0, 1, 6, endpoint=False)
    mat = np.eye(n + 2)
    basis = (
        (1 - mid)[:, None, None] * mat[None, :-1] + mid[:, None, None] * mat[None, 1:]
    ).reshape(-1, n + 2)

    def loss(flat):
        x = np.concatenate(
            [start[:, None, :], flat.reshape(initial.shape), stop[:, None, :]], axis=1
        )
        bend = np.diff(x, 2, axis=1)
        grad = np.diff(np.pad(bend, ((0, 0), (2, 2), (0, 0))), 2, axis=1)
        cost = np.sum(bend**2)
        pts = (basis @ x).reshape(-1, 3)
        d, normal = surface.query(pts)
        error = np.minimum(d - 2.09, 0)
        cost += 240 * error @ error
        pull = 240 * error[:, None] * normal
        pairs = cKDTree(pts).query_pairs(4.1, output_type="ndarray")
        a, b = pairs[pairs[:, 0] // len(basis) != pairs[:, 1] // len(basis)].T
        diff = pts[a] - pts[b]
        distance = np.linalg.norm(diff, axis=1)
        over = distance - 4.1
        cost += 60 * over @ over
        force = 60 * diff * (over / np.maximum(distance, 1e-9))[:, None]
        np.add.at(pull, a, force)
        np.add.at(pull, b, -force)
        grad += basis.T @ pull.reshape(len(cables), -1, 3)
        return cost, 2 * grad[:, 1:-1].ravel()

    result = minimize(
        loss, initial.ravel(), jac=True, method="L-BFGS-B", options={"maxiter": 350}
    )
    print(result.message, result.fun, flush=True)
    FREE.write_text(
        json.dumps(result.x.reshape(initial.shape).round(5).tolist(), indent=1)
    )


def nearest(surface, points):
    samples = dense(points, 0.15)
    d = np.abs(surface.query(samples)[0])
    return float(d.min()), samples[d.argmin()].round(2).tolist()


def evaluate():
    from scipy.spatial.transform import Rotation

    from cables import chain, hinge
    from solidcables import STUDIES, moving_nodes

    all_parts = list(meshes())

    def surface(prefixes):
        return Surface(
            np.vstack([v[f] for n, link, v, f in all_parts if n.startswith(prefixes)])
        )

    base = surface(
        ("Wrist", "palm", "backhand", "thumb attachment", "tophand", "Top Panel")
    )
    if not FREE.exists():
        optimised(base, json.loads((HERE / "seed.json").read_bytes()))
    free = json.loads(FREE.read_bytes())
    guides = surface(
        (
            "Wrist",
            "palm",
            "backhand",
            "thumb attachment",
            "tophand",
            "Top Panel",
            "Motor Panel",
            "Thumb Panel",
        )
    )
    cables = list(paths())
    free_lines = [
        dense(np.vstack([p.wrist[-1], via, p.palm[0]]), 0.2)
        for p, via in zip(cables, free)
    ]
    result = {}
    for p, via, samples in zip(cables, free, free_lines):
        route = fixed(p, via)
        others = np.vstack([q for q in free_lines if q is not samples])
        result[p.label] = {
            "fixed": nearest(guides, route),
            "free_wall": nearest(base, np.vstack([p.wrist[-1], via, p.palm[0]])),
            "free_other": float(cKDTree(others).query(samples)[0].min()),
            "poses": {},
            "min_neighbor_mm": float("inf"),
        }
    fingers = {
        link: Surface(v[f])
        for name, link, v, f in all_parts
        if name.startswith(("Finger", "Pinky", "Thumb -"))
    }
    attachments = surface(("tophand", "thumb attachment", "palm", "backhand"))
    for name in STUDIES:
        for k in range(11):
            if k in (0, 10) and name != STUDIES[0]:
                continue
            angles = study(name)[k]
            from solidcables import winding

            routes = [
                dense(
                    np.vstack(
                        [winding(p, angles), fixed(p, via), moving_nodes(p, angles)]
                    ),
                    0.18,
                )
                for p, via in zip(cables, free, strict=True)
            ]
            for p, route in zip(cables, routes, strict=True):
                others = np.vstack([q for q in routes if q is not route])
                d = cKDTree(others).query(route)[0]
                if d.min() < result[p.label]["min_neighbor_mm"]:
                    result[p.label].update(
                        {
                            "min_neighbor_mm": float(d.min()),
                            "neighbor_location": route[d.argmin()].tolist(),
                            "neighbor_pose": [name, k],
                        }
                    )
                points = moving_nodes(p, angles)
                hits = [(*nearest(attachments, points), "base")]
                matrix = np.eye(3)
                offset = np.zeros(3)
                for joint, (link, _) in zip(chain(p), p.moving):
                    origin, axis = hinge(joint)
                    rot = Rotation.from_rotvec(
                        np.deg2rad(angles[joint]) * axis
                    ).as_matrix()
                    offset += matrix @ (origin - rot @ origin)
                    matrix = matrix @ rot
                    hits.append(
                        (*nearest(fingers[link], (points - offset) @ matrix), link)
                    )
                result[p.label]["poses"][f"{name} {k}"] = min(hits)
    for label, row in result.items():
        print(
            label,
            *(round(row[k][0], 3) for k in ["fixed", "free_wall"]),
            round(row["free_other"], 2),
            [round(v[0], 3) for v in row["poses"].values()],
        )
    (HERE / "Kanalpruefung.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    evaluate()
