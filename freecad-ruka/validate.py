"""Verify exported geometry, assembly placements, joint axes, and native solving."""

import json
import math
from pathlib import Path

import FreeCAD as App
import numpy as np
from mechanics import exact_pose
from pose import PoseController
from sources import box_values, placement_deltas, sample_distances
from tendons import label_joint_couplings, published_tendons


def delta(first, second):
    translation, angle = placement_deltas(first, second)
    return translation, min(angle, 360 - angle)


def joint_reference_checks(assembly, joints):
    results = []
    for joint in joints.values():
        for attr in ("Reference1", "Reference2"):
            reference = getattr(joint, attr)
            if (
                not reference
                or joint.getTypeIdOfProperty(attr) != "App::PropertyXLinkSub"
            ):
                raise ValueError(f"{joint.Name}.{attr}: ungültiger Referenztyp")
            component, subnames = reference
            if component not in assembly.Group or list(subnames) != ["", ""]:
                raise ValueError(
                    f"{joint.Name}.{attr}: ungültige Komponentenreferenz {reference}"
                )
            if any(component.getSubObject(name, 1) != component for name in subnames):
                raise ValueError(f"{joint.Name}.{attr}: Komponente nicht auflösbar")
            results.append(
                {
                    "joint": joint.Name,
                    "property": attr,
                    "component": component.Name,
                    "subelements": list(subnames),
                }
            )
    return results


def shape_check(reference, definition):
    original, imported = reference.shape, definition.shape
    points = np.array([list(v.Point) for v in original.Vertexes])
    reverse = np.array([list(v.Point) for v in imported.Vertexes])
    return {
        "single_step": definition.files[0].name,
        "topology_equal": reference.topology == definition.topology,
        "local_box_max_mm": float(np.max(np.abs(reference.bounds - definition.bounds))),
        "volume_delta_mm3": abs(original.Volume - imported.Volume),
        "area_delta_mm2": abs(original.Area - imported.Area),
        "bidirectional_vertex_to_surface_max_mm": max(
            sample_distances(original, reverse, 14)
            + sample_distances(imported, points, 14)
        ),
        "sample_count_per_direction_max": 14,
    }


def solver_check(doc, assembly, joints):
    movable = [obj for obj in assembly.Group if obj.TypeId == "App::Part"]
    initial = {obj.Name: obj.Placement for obj in movable}
    descendants = {}
    for joint in joints.values():
        parent, child = joint.Reference1[0], joint.Reference2[0]
        descendants.setdefault(parent.Name, []).append(child.Name)

    def subtree(name):
        return [name] + [
            item for child in descendants.get(name, []) for item in subtree(child)
        ]

    def restore():
        for obj in movable:
            obj.Placement = initial[obj.Name]
        doc.recompute()

    def relative_frame(joint, parent, child):
        return (parent.Placement * joint.Placement1).inverse() * (
            child.Placement * joint.Placement2
        )

    def signed_angle_deg(placement):
        q = placement.Rotation.Q
        return (math.degrees(2 * math.atan2(q[2], q[3])) + 180) % 360 - 180

    neutral_result = assembly.solve()
    neutral = [delta(initial[obj.Name], obj.Placement) for obj in movable]
    tests = []
    for name, joint in joints.items():
        restore()
        parent, child = joint.Reference1[0], joint.Reference2[0]
        frame = parent.Placement * joint.Placement1
        axis = frame.Rotation.multVec(App.Vector(0, 0, 1))
        angle = -5 if joint.EnableAngleMax and joint.AngleMax.Value < 5 else 5
        transform = App.Placement(App.Vector(), App.Rotation(axis, angle), frame.Base)
        # A translation along the axis violates a revolute constraint while
        # keeping the intended input angle unchanged.
        axial_offset = App.Placement(axis * 0.125, App.Rotation())
        expected = {}
        for part_name in subtree(child.Name):
            part = doc.getObject(part_name)
            target = transform * initial[part_name]
            expected[part_name] = target
            part.Placement = target
        status = assembly.solve()
        errors = [
            delta(expected[part_name], doc.getObject(part_name).Placement)
            for part_name in expected
        ]
        actual = relative_frame(joint, parent, child)
        for part_name in expected:
            part = doc.getObject(part_name)
            part.Placement = axial_offset * part.Placement
        initial_gap = relative_frame(joint, parent, child).Base.Length
        correction_status = assembly.solve()
        corrected = relative_frame(joint, parent, child)
        tests.append(
            {
                "joint": name,
                "solver_status": status,
                "input_deg": angle,
                "result_deg": signed_angle_deg(actual),
                "correction_solver_status": correction_status,
                "corrected_angle_deg": signed_angle_deg(corrected),
                "connector_gap_before_solve_mm": initial_gap,
                "connector_gap_after_solve_mm": corrected.Base.Length,
                "max_movement_residual_mm": max(v[0] for v in errors),
                "max_rotation_residual_deg": max(v[1] for v in errors),
            }
        )
    restore()
    controller = PoseController(doc)
    limit_tests = []
    for joint in joints.values():
        if not joint.EnableAngleMin:
            continue
        lower, upper = joint.AngleMin.Value, joint.AngleMax.Value
        controller.set_angles({joint.Name: lower})
        controller.set_angles({joint.Name: upper})
        rejected = []
        for outside in (lower - 1, upper + 1):
            try:
                controller.set_angles({joint.Name: outside})
            except ValueError:
                rejected.append(outside)
        limit_tests.append(
            {
                "joint": joint.Name,
                "min_deg": lower,
                "max_deg": upper,
                "rejected_outside_deg": rejected,
            }
        )
    controller.set_angles({})
    restore()
    return {
        "neutral_status": neutral_result,
        "neutral_max_mm": max(row[0] for row in neutral),
        "neutral_max_deg": max(row[1] for row in neutral),
        "motion_tests": tests,
        "scripted_limit_tests": limit_tests,
    }


def motion_test_passed(test):
    return (
        test["solver_status"] == 0
        and abs(test["result_deg"] - test["input_deg"]) < 0.01
        and test["correction_solver_status"] == 0
        and test["connector_gap_before_solve_mm"] > 0.1
        and test["connector_gap_after_solve_mm"] < 1e-6
    )


def pin_check(joints, visuals):
    by_name = {v.link: v for v in visuals}
    result = []
    for joint in joints:
        pin_name = next(
            (
                name
                for name in (joint["parent"], joint["child"])
                if name.startswith("dowel_pin")
            ),
            None,
        )
        if pin_name is None:
            continue
        visual = by_name[pin_name]
        pose = exact_pose(visual)
        cylinders = [
            face
            for face in visual.definition.shape.Faces
            if type(face.Surface).__name__ == "Cylinder"
        ]
        surface = max(cylinders, key=lambda face: face.Area).Surface
        origin = pose.multVec(surface.Center)
        pin_direction = pose.Rotation.multVec(surface.Axis)
        direction = App.Vector(*joint["axis_step"])
        offset = (origin - App.Vector(*joint["origin_step_mm"])).cross(direction).Length
        angle = math.degrees(math.asin(min(pin_direction.cross(direction).Length, 1.0)))
        result.append(
            {
                "joint": joint["id"],
                "pin": pin_name,
                "axis_offset_mm": offset,
                "axis_angle_deg": angle,
            }
        )
    return result


def validate(
    doc,
    assembly,
    links,
    visuals,
    references,
    meshes,
    joint_rows,
    joint_objects,
    drives,
    bom,
):
    joint_references = joint_reference_checks(assembly, joint_objects)
    label_joint_couplings(doc)
    output = Path(__file__).parent
    parameter_file = output / "mechanik.json"
    parameters = json.loads(parameter_file.read_text(encoding="utf-8"))
    parameters["transmission"]["published_topology"] = published_tendons()
    parameter_file.write_text(
        json.dumps(parameters, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    geometry = {}
    positions = []
    matched_world_boxes, model_world_boxes = [], []
    for visual, link in zip(visuals, links):
        current = (
            link.getParentGeoFeatureGroup().getGlobalPlacement() * link.LinkPlacement
        )
        source = exact_pose(visual)
        mm, deg = delta(source, current)
        row = {
            "instance": link.Name,
            "urdf_link": visual.link,
            "model_vs_source_mm": mm,
            "model_vs_source_deg": deg,
            "matched_step": visual.reference is not None,
        }
        if visual.reference:
            reference = visual.reference
            urdf_mm, urdf_deg = delta(reference.placement, visual.placement)
            row.update(urdf_vs_step_mm=urdf_mm, urdf_vs_step_deg=urdf_deg)
            if visual.definition.digest not in geometry:
                geometry[visual.definition.digest] = shape_check(
                    reference, visual.definition
                )
            original = reference.shape.copy()
            original.Placement = reference.placement
            model = visual.definition.shape.copy()
            model.Placement = current
            matched_world_boxes.append(box_values(original.BoundBox))
            model_world_boxes.append(box_values(model.BoundBox))
        positions.append(row)
    pins = pin_check(joint_rows, visuals)
    solver = solver_check(doc, assembly, joint_objects)
    original_box = np.r_[
        np.min(matched_world_boxes, axis=0)[:3], np.max(matched_world_boxes, axis=0)[3:]
    ]
    model_box = np.r_[
        np.min(model_world_boxes, axis=0)[:3], np.max(model_world_boxes, axis=0)[3:]
    ]
    max_translation = max(item["model_vs_source_mm"] for item in positions)
    max_rotation = max(item["model_vs_source_deg"] for item in positions)
    max_urdf_translation = max(item.get("urdf_vs_step_mm", 0) for item in positions)
    max_urdf_rotation = max(item.get("urdf_vs_step_deg", 0) for item in positions)
    max_stl_distance = max(
        item["mesh_vertex_surface_max_mm"] for item in meshes.values()
    )
    max_brep_distance = max(
        item["bidirectional_vertex_to_surface_max_mm"] for item in geometry.values()
    )
    max_pin_distance = max(item["axis_offset_mm"] for item in pins)
    max_pin_angle = max(item["axis_angle_deg"] for item in pins)
    box_delta = float(np.max(np.abs(model_box - original_box)))
    count_solved = sum(motion_test_passed(row) for row in solver["motion_tests"])
    limits_passed = sum(
        len(row["rejected_outside_deg"]) == 2 for row in solver["scripted_limit_tests"]
    )
    details = {
        "freecad_version": App.Version(),
        "counts": {
            "full_step": len(references),
            "native_instances": len(links),
            "bom_positions": len(bom),
            "step_geometry_checks": len(geometry),
            "urdf_joints": len(joint_rows),
            "drives": len(drives),
        },
        "assembly_bounding_box_step_mm": original_box.tolist(),
        "assembly_bounding_box_model_step_subset_mm": model_box.tolist(),
        "geometry_comparison": geometry,
        "mesh_comparison": meshes,
        "positions": positions,
        "pin_axis_comparison": pins,
        "native_solver": solver,
        "joint_references": joint_references,
    }
    (output / "validierungsdaten.json").write_text(
        json.dumps(details, indent=2) + "\n", encoding="utf-8"
    )
    (output / "VALIDIERUNG.md").write_text(
        f"""# Validierung der RUKA-V1-Baugruppe

FreeCAD {".".join(App.Version()[:3])}. Die Einzelergebnisse und Prüfmessungen stehen in `validierungsdaten.json`.

## Geometrie, Lage und Abmessungen

| Prüfung | Ergebnis |
|---|---:|
| Erfasste Original-STEP-Instanzen | {len(references)} |
| Instanzen in der vollständigen FCStd-Datei | {len(links)} |
| Ergänzungen aus Einzel-STEP und URDF | {len(links) - len(references)} |
| Stücklistenpositionen nach Geometrie | {len(bom)} |
| Verschiedene STEP-Geometrien mit direkter B-Rep-Gegenprobe | {len(geometry)} |
| Größte gemessene B-Rep-Stichprobenabweichung | {max_brep_distance:.8f} mm |
| Größte Abweichung der Welt-Hüllbox im STEP-Umfang | {box_delta:.8f} mm |
| Größte Instanzabweichung von der jeweils verwendeten Quellpose | {max_translation:.8f} mm / {max_rotation:.8f}° |
| Größte URDF-Abweichung in den zugeordneten STEP-Instanzen | {max_urdf_translation:.6f} mm / {max_urdf_rotation:.6f}° |
| Größter Abstand der STL-Stichprobenpunkte zum Einzel-STEP | {max_stl_distance:.6f} mm |

Die B-Rep-Gegenprobe erfasst Topologie, lokale Hüllbox, Volumen, Fläche und bis zu 14 Scheitelpunkte je Richtung. Der Stichprobentest bestimmt keine globale Hausdorff-Distanz. Die vollständige Baugruppe enthält zusätzlich STEP-Volumenkörper für die Instanzen, deren Position nur durch URDF belegt ist. Ihre Lage wurde gegen die URDF-Kette geprüft.

Die Stückliste übernimmt die Exportnamen. Beispielsweise heißt ein Verbindungselement `M5 x 6`. Seine modellierte Außenlänge einschließlich Kopf beträgt 13,00 mm. Quellname und gemessenes Außenmaß stehen deshalb in getrennten Spalten.

## Gelenke und Antriebe

| Prüfung | Ergebnis |
|---|---:|
| Native URDF-Drehgelenke | {len(joint_rows)} |
| Gültige native Komponentenreferenzen | {len(joint_references)} |
| Gelenke mit URDF-Winkelgrenzen | {sum(row["limits_rad"] is not None for row in joint_rows)} |
| Ergänzte geometrische Motorabtriebsachsen | {len(drives)} |
| Gelenkachsen mit Stift-Gegenprobe | {len(pins)} |
| Größte Quer- und Winkelabweichung zur Stiftachse | {max_pin_distance:.6f} mm / {max_pin_angle:.6f}° |
| Native Solver-Rückgabe in Referenzlage | {solver["neutral_status"]} |
| Größte Korrektur des Solvers in Referenzlage | {solver["neutral_max_mm"]:.8f} mm / {solver["neutral_max_deg"]:.8f}° |
| Einzelne Schwenkproben in zulässigem Bereich | {count_solved} / {len(joint_objects)} |
| Skriptprüfung beider Grenzen einschließlich Ablehnung außerhalb | {limits_passed} / {len(solver["scripted_limit_tests"])} |

Für jedes Gelenk prüft der native Solver zuerst eine zulässige Drehung um ±5°. Eine zweite Probe prüft, ob der Solver einen absichtlich eingebrachten axialen Versatz von 0,125 mm auf weniger als 0,000001 mm korrigiert. Die URDF-Winkelgrenzen wurden unverändert in FreeCAD übernommen. Der direkte Assembly-Solver nimmt in einem separaten Probeaufbau auch vorgegebene Winkel außerhalb der Grenzen an. `pose.py` prüft die Grenzen deshalb vor der Poseänderung. Kollisionsfreiheit über den Bewegungsbereich, mechanische Anschläge, Motorgrenzwinkel und Seillasten bleiben offen.

## Offene Angaben

Der STEP-Export enthält keine zusammenhängenden Seilkörper. URDF enthält keine Mimic- oder Transmission-Tags. Die qualitative PIP/DIP-Kopplung, die Segmente mit Seilbefestigung und die Führungsstationen sind aus Veröffentlichung und Montageanleitung belegt. Exakte räumliche Seilverläufe, Zuordnung der CAD-Motorpositionen zu einzelnen Seilen, gespannte Seillängen, Seilhübe, Vorspannung, effektive Wickelradien und numerische Kopplungsgesetze bleiben offen. Die drei XM430-Modelle sind jeweils ein B-Rep-Körper. In FreeCAD sind ihre Abtriebsachsen geometrische Bewegungsdaten ohne separaten Rotorkörper. [RUKA-Publikation](https://arxiv.org/html/2504.13165v1#S3.SS2) · [PTFE-Führungsplan](https://ruka.gitbook.io/instructions/hardware/ptfe-tubes)
""",
        encoding="utf-8",
    )
    print(
        f"Validiert: {len(positions)} Lagen, {count_solved}/{len(joint_objects)} Schwenkproben",
        flush=True,
    )
    if (
        max_translation > 1e-6
        or max_rotation > 1e-5
        or count_solved != len(joint_objects)
        or limits_passed != len(solver["scripted_limit_tests"])
    ):
        raise ValueError(
            "Die Lage- oder Solverprüfung ist fehlgeschlagen. Siehe validierungsdaten.json."
        )
