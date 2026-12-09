"""Read export files without changing the source directory."""

import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

import FreeCAD as App
import numpy as np
import Part


def canonical(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def coordinates(vector):
    return list(vector)


def placement_record(placement):
    return {
        "xyz_mm": coordinates(placement.Base),
        "quaternion_xyzw": list(placement.Rotation.Q),
    }


def box_values(box):
    return np.array([box.XMin, box.YMin, box.ZMin, box.XMax, box.YMax, box.ZMax])


def origin(node):
    if node is None:
        return App.Placement()
    xyz = [1000 * float(value) for value in node.get("xyz", "0 0 0").split()]
    roll, pitch, yaw = np.degrees(
        [float(value) for value in node.get("rpy", "0 0 0").split()]
    )
    return App.Placement(App.Vector(*xyz), App.Rotation(yaw, pitch, roll))


@dataclass
class Visual:
    link: str
    mesh: Path
    placement: object
    scale: np.ndarray
    definition: object = None
    reference: object = None


@dataclass
class Definition:
    name: str
    digest: str
    files: list
    shape: object = None
    bounds: object = None
    topology: tuple = ()
    display: object = None

    def load(self):
        self.shape = Part.read(str(self.files[0]))
        if self.shape.isNull():
            raise ValueError(f"STEP ohne Geometrie: {self.files[0]}")
        self.bounds = box_values(self.shape.optimalBoundingBox())
        self.topology = (
            len(self.shape.Solids),
            len(self.shape.Faces),
            len(self.shape.Edges),
        )


@dataclass
class Reference:
    name: str
    label: str
    path: list
    placement: object
    shape: object
    topology: tuple
    bounds: np.ndarray


def load_robot(urdf_path):
    robot = ET.parse(urdf_path).getroot()
    joint_by_child = {j.find("child").get("link"): j for j in robot.findall("joint")}
    if len(joint_by_child) != len(robot.findall("joint")):
        raise ValueError("Das URDF besitzt mehrere Gelenke mit demselben Kind.")
    placements, rigid_root = {}, {}

    def resolve(link):
        if link in placements:
            return
        joint = joint_by_child.get(link)
        if joint is None:
            placements[link], rigid_root[link] = App.Placement(), link
            return
        parent = joint.find("parent").get("link")
        resolve(parent)
        placements[link] = placements[parent] * origin(joint.find("origin"))
        rigid_root[link] = rigid_root[parent] if joint.get("type") == "fixed" else link

    visuals = []
    for link in robot.findall("link"):
        name = link.get("name")
        resolve(name)
        for visual in link.findall("visual"):
            mesh = visual.find("geometry/mesh")
            mesh_file = (
                urdf_path.parent.parent / "meshes" / mesh.get("filename").split("/")[-1]
            )
            scale = (
                np.array([float(v) for v in mesh.get("scale", "1 1 1").split()]) * 1000
            )
            visuals.append(
                Visual(
                    name,
                    mesh_file,
                    placements[name] * origin(visual.find("origin")),
                    scale,
                )
            )
    return robot, joint_by_child, placements, rigid_root, visuals


def load_definitions(assembly_path):
    groups = {}
    prefix = f"{assembly_path.stem} - "
    for path in sorted(assembly_path.parent.glob(f"{prefix}*.step")):
        name = re.sub(r" \(\d+\)$", "", path.stem[len(prefix) :])
        data = path.read_bytes().split(b"ENDSEC;", 1)[1]
        digest = sha256(data).hexdigest()
        key = (name, digest)
        if key not in groups:
            groups[key] = Definition(name, digest, [])
        groups[key].files.append(path)
    for definition in groups.values():
        definition.load()
    return list(groups.values())


def mesh_vertices(visual):
    triangle = np.dtype(
        [("normal", "<f4", (3,)), ("vertices", "<f4", (3, 3)), ("flags", "<u2")]
    )
    vertices = np.fromfile(visual.mesh, dtype=triangle, offset=84)["vertices"].reshape(
        -1, 3
    )
    return np.unique(vertices.astype(float) * visual.scale, axis=0)


def sample_distances(shape, vertices, count):
    indices = np.linspace(0, len(vertices) - 1, min(len(vertices), count), dtype=int)
    return [
        shape.distToShape(Part.Vertex(App.Vector(*vertices[index])))[0]
        for index in indices
    ]


def map_meshes(visuals, definitions):
    by_name = defaultdict(list)
    for definition in definitions:
        by_name[canonical(definition.name)].append(definition)
    checks = {}
    for visual in visuals:
        if visual.mesh.name not in checks:
            stem = canonical(visual.mesh.stem)
            candidates = by_name.get(stem) or by_name.get(
                re.sub(r"_\d+$", "", visual.mesh.stem).replace("_", "").lower()
            )
            if not candidates:
                # The URDF exporter appends a numbered suffix for geometric variants.
                candidates = by_name[canonical(re.sub(r"_\d+$", "", visual.mesh.stem))]
            vertices = mesh_vertices(visual)
            mesh_box = np.r_[vertices.min(axis=0), vertices.max(axis=0)]
            ranked = sorted(
                candidates, key=lambda d: np.linalg.norm(d.bounds - mesh_box)
            )
            if len(ranked) > 1:
                ranked.sort(key=lambda d: max(sample_distances(d.shape, vertices, 13)))
            definition = ranked[0]
            distances = sample_distances(definition.shape, vertices, 21)
            checks[visual.mesh.name] = (
                definition,
                {
                    "step_geometry": definition.digest,
                    "candidate_count": len(ranked),
                    "local_box_max_delta_mm": float(
                        np.max(np.abs(definition.bounds - mesh_box))
                    ),
                    "mesh_vertex_surface_max_mm": max(distances),
                    "mesh_vertex_samples": len(distances),
                },
            )
        visual.definition = checks[visual.mesh.name][0]
    return {name: data for name, (_, data) in checks.items()}


def get_references(document):
    references = []
    for obj in document.Objects:
        if obj.TypeId != "Part::Feature" or obj.Shape.isNull():
            continue
        path, item = [], obj
        while parents := [p for p in item.InList if p.TypeId == "App::Part"]:
            item = parents[0]
            path.insert(0, item.Label)
        shape = obj.Shape.copy()
        shape.Placement = App.Placement()
        topology = (len(shape.Solids), len(shape.Faces), len(shape.Edges))
        bounds = box_values(shape.optimalBoundingBox())
        references.append(
            Reference(
                obj.Name,
                obj.Label,
                path,
                obj.getGlobalPlacement(),
                shape,
                topology,
                bounds,
            )
        )
    return references


def placement_deltas(first, second):
    return (first.Base - second.Base).Length, float(
        np.degrees((first.Rotation.inverted() * second.Rotation).Angle) % 360
    )


def match_references(references, visuals):
    from scipy.optimize import linear_sum_assignment

    scores = np.full((len(references), len(visuals)), 1e6)
    for row, ref in enumerate(references):
        for column, visual in enumerate(visuals):
            definition = visual.definition
            if ref.topology != definition.topology or not np.allclose(
                ref.bounds, definition.bounds, atol=0.005, rtol=0
            ):
                continue
            translation, angle = placement_deltas(ref.placement, visual.placement)
            scores[row, column] = translation + min(angle, 360 - angle) / 10
    rows, columns = linear_sum_assignment(scores)
    matches = []
    for row, column in zip(rows, columns):
        if scores[row, column] > 0.1:
            continue
        ref, visual = references[row], visuals[column]
        visual.reference = ref
        matches.append((ref, visual))
    if len(matches) != len(references):
        missing = [
            f"{ref.name}: {ref.label}"
            for ref in references
            if not any(item[0] is ref for item in matches)
        ]
        raise ValueError(f"STEP-Instanzen ohne eindeutigen URDF-Abgleich: {missing}")
    return matches
