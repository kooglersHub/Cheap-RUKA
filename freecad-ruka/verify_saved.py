"""Reopen the delivered FCStd and verify its embedded geometry and placements."""

import json
import math
import sys
from pathlib import Path

import FreeCAD as App

OUTPUT = Path(__file__).resolve().parent
INSTALLATION = Path(App.getHomePath())
sys.path[:0] = [str(OUTPUT), str(INSTALLATION / "Mod" / "Assembly")]

from Assembly import AssemblyApp  # noqa: F401 - registers native assembly types


def check_document(doc, data):
    from validate import delta, joint_reference_checks, motion_test_passed, solver_check

    assembly = doc.getObject("Assembly")
    doc.recompute(None, True)
    for expected in data["instances"]:
        obj = doc.getObject(expected["freecad_name"])
        body = obj.getLinkedObject()
        if body is None or body.Document != doc or body.Shape.isNull():
            raise ValueError(f"{obj.Name}: Volumenkörper fehlt")
        group = obj.getParentGeoFeatureGroup()
        pose = group.getGlobalPlacement() * obj.LinkPlacement
        placement = expected["placement"]
        original = App.Placement(
            App.Vector(*placement["xyz_mm"]),
            App.Rotation(*placement["quaternion_xyzw"]),
        )
        mm, deg = delta(original, pose)
        if mm > 1e-6 or deg > 1e-5:
            raise ValueError(
                f"{obj.Name}: Lage nach Wiederöffnen abweichend: {mm} mm, {deg}°"
            )
    for expected in data["joints"]:
        joint = doc.getObject(expected["freecad"])
        limits = expected["limits_rad"]
        if (
            joint.JointType != "Revolute"
            or (joint.EnableAngleMin, joint.EnableAngleMax) != (limits is not None,) * 2
        ):
            raise ValueError(f"{joint.Name}: Gelenktyp oder Grenzen fehlen")
        if limits is not None and not all(
            math.isclose(value, math.degrees(target), abs_tol=1e-8)
            for value, target in zip(
                (joint.AngleMin.Value, joint.AngleMax.Value), limits
            )
        ):
            raise ValueError(f"{joint.Name}: gespeicherte Winkelgrenzen abweichend")
    for expected in data["drive_axes"]:
        if doc.getObject(expected["freecad_joint"]).JointType != "Revolute":
            raise ValueError(f"{expected['id']}: native Motorachse fehlt")
    expected_names = {row["freecad"] for row in data["joints"]} | {
        row["freecad_joint"] for row in data["drive_axes"]
    }
    joints = {
        joint.Name: joint for joint in doc.Joints.Group if hasattr(joint, "JointType")
    }
    if set(joints) != expected_names:
        raise ValueError(
            "Die gespeicherten Drehgelenke stimmen nicht mit mechanik.json überein."
        )
    references = joint_reference_checks(assembly, joints)
    solver = solver_check(doc, assembly, joints)
    if solver["neutral_status"] != 0 or not all(
        map(motion_test_passed, solver["motion_tests"])
    ):
        raise RuntimeError(
            "Die native Solverprüfung der gespeicherten Baugruppe ist fehlgeschlagen."
        )
    if any(
        len(test["rejected_outside_deg"]) != 2
        for test in solver["scripted_limit_tests"]
    ):
        raise RuntimeError(
            "Die Prüfung der gespeicherten Winkelgrenzen ist fehlgeschlagen."
        )
    return {
        "instance_count": len(data["instances"]),
        "joint_references": references,
        "native_solver": solver,
    }


def verify():
    data = json.loads((OUTPUT / "mechanik.json").read_text(encoding="utf-8"))
    doc = App.openDocument(str(OUTPUT / "RUKA-V1.FCStd"))
    try:
        results = check_document(doc, data)
        print(
            f"Wieder geöffnet und geprüft: {results['instance_count']} interne B-Rep-Instanzen, "
            f"{len(results['joint_references'])} Gelenkreferenzen, "
            f"{len(results['native_solver']['motion_tests'])} bewegliche Drehgelenke."
        )
    finally:
        App.closeDocument(doc.Name)


if __name__ == "__main__":
    verify()
