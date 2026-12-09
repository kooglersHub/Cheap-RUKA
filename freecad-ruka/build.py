"""Rebuild the RUKA FreeCAD assembly from the original exports."""

import csv
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

import FreeCAD as App

OUTPUT = Path(__file__).resolve().parent
ROOT = OUTPUT.parent
INSTALLATION = Path(App.getHomePath())
sys.path[:0] = [
    str(OUTPUT),
    str(INSTALLATION / "lib"),
    str(INSTALLATION / "Mod" / "Assembly"),
]

import Import
import JointObject
import numpy as np
from Assembly import AssemblyApp  # noqa: F401 - registers native assembly types
from featurescript import analyze
from mechanics import (
    attachment_candidates,
    axis_frame,
    child_link,
    drive_axes,
    exact_pose,
    mechanical_surfaces,
    parent_link,
)
from presentation import apply_presentation, name_fingers
from sources import (
    coordinates,
    get_references,
    load_definitions,
    load_robot,
    map_meshes,
    match_references,
    placement_record,
)


def json_output(name, payload):
    (OUTPUT / name).write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def string_prop(obj, name, value, group="Quelle"):
    obj.addProperty("App::PropertyString", name, group)
    setattr(obj, name, value)
    obj.setEditorMode(name, 1)


def file_label(text):
    return text.replace("___", " · ").replace("_", " ")


def make_catalog(doc, visuals):
    catalog = doc.addObject("App::DocumentObjectGroup", "ComponentLibrary")
    catalog.Label = "Bauteilbibliothek · STEP-B-Rep"
    definitions = {}
    for visual in visuals:
        source = visual.definition
        if source.digest in definitions:
            source.display = definitions[source.digest]
            continue
        obj = catalog.newObject("Part::Feature", "Component")
        dims = source.bounds[3:] - source.bounds[:3]
        obj.Label = source.name
        if source.name.startswith("94459A120"):
            obj.Label += f" · {dims[1]:.1f} mm"
        obj.Shape = source.shape
        string_prop(obj, "StepFile", source.files[0].name)
        string_prop(obj, "StepDataSHA256", source.digest)
        obj.Visibility = False
        definitions[source.digest] = obj
        source.display = obj
    catalog.Visibility = False


def create_joint(group, name, label, parent, child, world, limits=None, source="URDF"):
    joint = group.newObject("App::FeaturePython", name)
    JointObject.Joint(joint, 1)
    joint.Label = label
    joint.Detach1 = joint.Detach2 = True
    # FreeCAD stores one subname for the element and one for the vertex.
    # Whole-component selections in the Assembly GUI leave both slots empty.
    joint.Reference1 = (parent, ["", ""])
    joint.Reference2 = (child, ["", ""])
    joint.Placement1 = parent.Placement.inverse() * world
    joint.Placement2 = child.Placement.inverse() * world
    if limits is not None:
        joint.AngleMin, joint.AngleMax = [math.degrees(value) for value in limits]
        joint.EnableAngleMin = joint.EnableAngleMax = True
    string_prop(joint, "Source", source)
    if App.GuiUp:
        JointObject.ViewProviderJoint(joint.ViewObject)
        joint.Visibility = False
    return joint


def base_section(visual):
    name = visual.definition.name.lower()
    if name.startswith(("dc15", "xm430", "b3b")):
        return "Motoren und Steckverbinder"
    if "panel" in name or "base plate" in name or "adapter" in name:
        return "Motorbasis und Adapter"
    if re.search(r"wrist|backhand|palm|tophand|thumb attachment", name):
        return "Handfläche, Handrücken und Handgelenk"
    if "spring" in name:
        return "Federn"
    return "Befestigungen und übrige Bauteile"


def build_assembly(visuals, joint_map, placements, rigid_root, drives):
    doc = App.newDocument("RUKA_V1")
    doc.Label = "RUKA V1 · XM430 + XL330"
    assembly = doc.addObject("Assembly::AssemblyObject", "Assembly")
    assembly.Type = "Assembly"
    assembly.Label = "RUKA V1 · vollständige Baugruppe"
    joints = assembly.newObject("Assembly::JointGroup", "Joints")
    joints.Label = "Drehgelenke · URDF und Motorachsen"
    make_catalog(doc, visuals)
    (base_name,) = {root for root in rigid_root.values() if root not in joint_map}
    components, joint_rows, joint_objects = {}, [], {}
    rotating = {
        link: drive["id"] for drive, _ in drives for link in drive["rotating_links"]
    }
    section_objects = {}
    ordered = [
        base_name,
        *[link for link in joint_map if joint_map[link].get("type") != "fixed"],
    ]
    for root in ordered:
        obj = assembly.newObject("App::Part", "Rigid_" + root)
        obj.Label = "Stationäre Baugruppe" if root == base_name else file_label(root)
        obj.Placement = placements[root]
        string_prop(obj, "UrdfRootLink", root)
        components[root] = obj
    for i, (drive, frame) in enumerate(drives, 1):
        obj = assembly.newObject("App::Part", f"Drive_{i:02}")
        suffix = "Horn und Rolle" if drive["rotating_links"] else "Abtriebsdatum"
        obj.Label = f"A{i:02} · {drive['family']} · {suffix}"
        obj.Placement = frame
        drive["component"] = obj.Name
        drive["label"] = obj.Label
        components[drive["id"]] = obj

    links = []
    for visual in visuals:
        key = rotating.get(visual.link, rigid_root[visual.link])
        component = components[key]
        container = component
        if key == base_name:
            section = base_section(visual)
            if section not in section_objects:
                section_obj = component.newObject("App::Part", "BaseSection")
                section_obj.Label = section
                section_objects[section] = section_obj
            container = section_objects[section]
        link = container.newObject("App::Link", "Instance_" + visual.link)
        link.setLink(visual.definition.display)
        link.LinkPlacement = component.Placement.inverse() * exact_pose(visual)
        link.Label = f"{visual.definition.display.Label} · {visual.link}"
        string_prop(link, "UrdfLink", visual.link)
        string_prop(
            link,
            "PoseSource",
            "Baugruppen-STEP" if visual.reference else "URDF + Einzel-STEP",
        )
        if visual.reference:
            string_prop(
                link,
                "OriginalAssemblyPath",
                " / ".join([*visual.reference.path, visual.reference.label]),
            )
        link.Visibility = True
        links.append(link)

    root = components[base_name]
    ground = joints.newObject("App::FeaturePython", "Ground")
    ground.Label = "Stationäre Baugruppe fixiert"
    JointObject.GroundedJoint(ground, root)
    if App.GuiUp:
        JointObject.ViewProviderGroundedJoint(ground.ViewObject)
    for child in ordered[1:]:
        definition = joint_map[child]
        name, parent = definition.get("name"), parent_link(definition)
        axis = App.Vector(*map(float, definition.find("axis").get("xyz").split()))
        origin = placements[child]
        direction = origin.Rotation.multVec(axis)
        frame = axis_frame(origin.Base, direction)
        limit = definition.find("limit")
        bounds = (
            None
            if limit is None
            else [float(limit.get("lower")), float(limit.get("upper"))]
        )
        joint = create_joint(
            joints,
            "Joint_" + name,
            f"{file_label(child)} · {name}",
            components[rigid_root[parent]],
            components[child],
            frame,
            bounds,
        )
        joint_rows.append(
            {
                "id": name,
                "type": definition.get("type"),
                "parent": parent,
                "child": child,
                "origin_urdf": dict(definition.find("origin").attrib),
                "axis_urdf": coordinates(axis),
                "origin_step_mm": coordinates(frame.Base),
                "axis_step": coordinates(direction),
                "limits_rad": bounds,
                "limit_raw": dict(limit.attrib) if limit is not None else None,
                "mimic": None
                if definition.find("mimic") is None
                else dict(definition.find("mimic").attrib),
                "freecad": joint.Name,
            }
        )
        joint_objects[name] = joint
    for drive, frame in drives:
        motor_region = rigid_root[drive["motor_link"]]
        joint = create_joint(
            joints,
            "Joint_" + drive["id"],
            drive["label"],
            components[motor_region],
            components[drive["id"]],
            frame,
            source="STEP-Koaxialflächen · Motorgrenzen unbekannt",
        )
        drive["freecad_joint"] = joint.Name
        joint_objects[drive["id"]] = joint
    doc.recompute()
    name_fingers(doc)
    return doc, assembly, links, joint_rows, joint_objects


def write_bom(visuals, definitions):
    rows = []
    selected = defaultdict(list)
    for visual in visuals:
        selected[visual.definition.digest].append(visual)
    for digest, items in sorted(
        selected.items(), key=lambda row: (row[1][0].definition.name.lower(), row[0])
    ):
        definition = items[0].definition
        dx, dy, dz = definition.bounds[3:] - definition.bounds[:3]
        compatible = [
            d
            for d in definitions
            if d.name == definition.name
            and d.topology == definition.topology
            and np.allclose(d.bounds, definition.bounds, atol=1e-6, rtol=0)
        ]
        rows.append(
            {
                "Bauteil": definition.display.Label,
                "Artikelnummer": (
                    re.findall(r"^\d{5}[A-Z]\d+", definition.name) or [""]
                )[0],
                "Anzahl_voll": len(items),
                "Anzahl_Baugruppen_STEP": sum(v.reference is not None for v in items),
                "Anzahl_ergaenzt": sum(v.reference is None for v in items),
                "X_mm": f"{dx:.5f}",
                "Y_mm": f"{dy:.5f}",
                "Z_mm": f"{dz:.5f}",
                "Kategorie": "Verbindungselement"
                if re.search(
                    r"screw|insert|dowel|^m\d+\s*x\s*\d+",
                    definition.name,
                    re.IGNORECASE,
                )
                else "Bauteil",
                "STEP_Quelldateien": " | ".join(
                    p.name for d in compatible for p in d.files
                ),
                "URDF_Instanzen": " | ".join(v.link for v in items),
                "STEP_DATA_SHA256": digest,
            }
        )
    with (OUTPUT / "stueckliste.csv").open(
        "w", newline="", encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(file, fieldnames=rows[0], delimiter=";")
        writer.writeheader()
        writer.writerows(rows)
    return rows


def main():
    source_step = ROOT / "RUKA Full Assembly (XM430 + XL330).step"
    urdf = next((ROOT / "Full assembly parts").rglob("*.urdf"))
    robot, joint_map, placements, rigid_root, visuals = load_robot(urdf)
    print(f"URDF: {len(visuals)} visuelle Instanzen", flush=True)
    definitions = load_definitions(source_step)
    print(f"Einzel-STEP: {len(definitions)} DATA-Varianten", flush=True)
    mesh_checks = map_meshes(visuals, definitions)
    print(f"STL-zu-B-Rep: {len(mesh_checks)} Referenznetze", flush=True)
    source_doc = App.newDocument("STEP_Original")
    Import.insert(str(source_step), source_doc.Name)
    references = get_references(source_doc)
    print(f"Baugruppen-STEP: {len(references)} Instanzen", flush=True)
    matches = match_references(references, visuals)
    print(f"Baugruppen-STEP zu URDF: {len(matches)} Treffer", flush=True)
    used = {v.definition.digest: v.definition for v in visuals}
    surfaces = {digest: mechanical_surfaces(d.shape) for digest, d in used.items()}
    drives = drive_axes(joint_map, visuals, surfaces)
    doc, assembly, links, joint_rows, joint_objects = build_assembly(
        visuals, joint_map, placements, rigid_root, drives
    )
    studios = analyze(
        ROOT / "RUKA-FeatureScript", OUTPUT / "featurescript-parameter.json"
    )
    rows = write_bom(visuals, definitions)
    json_output(
        "mechanik.json",
        {
            "name": robot.get("name"),
            "coordinate_system": "Baugruppen-STEP; XYZ in mm, Quaternion XYZW",
            "source": {
                "assembly": source_step.name,
                "urdf": str(urdf.relative_to(ROOT)),
                "part_studio_count": len(studios),
            },
            "joints": joint_rows,
            "fixed_attachments": [
                {
                    "id": j.get("name"),
                    "parent": parent_link(j),
                    "child": child_link(j),
                    "origin_urdf": dict(j.find("origin").attrib),
                    "freecad_policy": "Motorachse aus STEP"
                    if child_link(j) in {d["id"] for d, _ in drives}
                    else "starre Verbindung in derselben Teilbaugruppe",
                }
                for j in joint_map.values()
                if j.get("type") == "fixed"
            ],
            "drive_axes": [drive for drive, _ in drives],
            "transmission": {
                "urdf_mimic_count": len(robot.findall("joint/mimic")),
                "urdf_transmission_count": len(robot.findall("transmission")),
                "routing": None,
                "tendon_diameter_mm": None,
                "pretension": None,
                "coupling_laws": None,
                "motor_to_finger_assignment": None,
            },
            "mechanical_interfaces": attachment_candidates(visuals, surfaces),
            "geometries": {
                digest: {
                    "part": d.display.Label,
                    "step_file": d.files[0].name,
                    "bounding_box_mm": d.bounds.tolist(),
                    "analytic_faces_local": surfaces[digest],
                }
                for digest, d in used.items()
            },
            "instances": [
                {
                    "freecad_name": link.Name,
                    "urdf_link": v.link,
                    "stl": v.mesh.name,
                    "geometry": v.definition.digest,
                    "placement": placement_record(exact_pose(v)),
                    "reference_step": {
                        "label": v.reference.label,
                        "path": v.reference.path,
                    }
                    if v.reference
                    else None,
                }
                for v, link in zip(visuals, links)
            ],
        },
    )
    from validate import validate

    validate(
        doc,
        assembly,
        links,
        visuals,
        references,
        mesh_checks,
        joint_rows,
        joint_objects,
        drives,
        rows,
    )
    App.closeDocument(source_doc.Name)
    App.setActiveDocument(doc.Name)
    if App.GuiUp:
        apply_presentation(doc)
    doc.recompute()
    doc.saveAs(str(OUTPUT / "RUKA-V1.FCStd"))
    print(
        f"Gespeichert: {len(links)} Instanzen, {len(joint_objects)} Drehgelenke",
        flush=True,
    )


if __name__ == "__main__":
    main()
