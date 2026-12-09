"""Extract datum axes and analytic mechanical interfaces from native B-reps."""

import re
from collections import defaultdict

import FreeCAD as App
from sources import coordinates, placement_record


def parent_link(joint):
    return joint.find("parent").get("link")


def child_link(joint):
    return joint.find("child").get("link")


def exact_pose(visual):
    return visual.reference.placement if visual.reference else visual.placement


def mechanical_surfaces(shape):
    surfaces = []
    for index, face in enumerate(shape.Faces, 1):
        surface = face.Surface
        kind = type(surface).__name__
        if kind not in {"Cylinder", "Toroid", "Cone"}:
            continue
        row = {
            "face": f"Face{index}",
            "kind": kind,
            "origin_mm": coordinates(surface.Center),
            "axis": coordinates(surface.Axis),
            "surface_centroid_mm": coordinates(face.CenterOfMass),
            "area_mm2": face.Area,
        }
        if kind == "Toroid":
            row.update(
                major_radius_mm=surface.MajorRadius, minor_radius_mm=surface.MinorRadius
            )
        else:
            row["radius_mm"] = surface.Radius
            if kind == "Cone":
                row["semi_angle_rad"] = surface.SemiAngle
        surfaces.append(row)
    return surfaces


def axis_frame(center, direction):
    return App.Placement(center, App.Rotation(App.Vector(0, 0, 1), direction))


def drive_axes(joint_by_child, visuals, surfaces):
    by_link = {visual.link: visual for visual in visuals}
    children = defaultdict(list)
    for child, joint in joint_by_child.items():
        children[parent_link(joint)].append(child)
    drives = []
    for visual in sorted(visuals, key=lambda item: item.link):
        family = visual.definition.name
        if family not in {"DC15_A01_HORN_DUMMY", "XM430"}:
            continue
        xl330 = family.startswith("DC15")
        # The horn center bore and XM output-side center bore each occur once.
        radius = 1.3 if xl330 else 2.25
        (axis_face,) = [
            face
            for face in surfaces[visual.definition.digest]
            if face["kind"] == "Cylinder"
            and abs(face["radius_mm"] - radius) < 1e-6
            and abs(face["origin_mm"][0]) < 1e-6
            and abs(face["origin_mm"][2 if xl330 else 1]) < 1e-6
        ]
        pose = exact_pose(visual)
        frame = axis_frame(
            pose.multVec(App.Vector(*axis_face["origin_mm"])),
            pose.Rotation.multVec(App.Vector(*axis_face["axis"])),
        )
        child_parts = [visual.link, *children[visual.link]] if xl330 else []
        motor_link = parent_link(joint_by_child[visual.link]) if xl330 else visual.link
        drive = {
            "id": visual.link,
            "family": "XL330" if xl330 else "XM430",
            "axis_source": {"link": visual.link, **axis_face},
            "axis_frame": placement_record(frame),
            "motor_link": motor_link,
            "motor_position": placement_record(exact_pose(by_link[motor_link])),
            "mount_parent_urdf": parent_link(joint_by_child[motor_link]),
            "rotating_links": child_parts,
            "travel_limits_rad": None,
            "tendon_to_joint": None,
            "mechanical_ratio": None,
            "tendon_stroke_mm": None,
        }
        if xl330:
            (pulley,) = [
                by_link[link]
                for link in child_parts
                if by_link[link].definition.name == "Pulley"
            ]
            pulley_pose = exact_pose(pulley)
            pulley_surfaces = surfaces[pulley.definition.digest]
            groove = max(
                (f for f in pulley_surfaces if f["kind"] == "Toroid"),
                key=lambda f: f["area_mm2"],
            )
            groove_center = pulley_pose.multVec(App.Vector(*groove["origin_mm"]))
            groove_axis = pulley_pose.Rotation.multVec(App.Vector(*groove["axis"]))
            direction = frame.Rotation.multVec(App.Vector(0, 0, 1))
            drive["pulley"] = {
                "link": pulley.link,
                "axis_center_mm": coordinates(groove_center),
                "coaxial_offset_mm": (groove_center - frame.Base)
                .cross(direction)
                .Length,
                "axis_direction_error": groove_axis.cross(direction).Length,
                "groove": groove,
                "groove_bottom_radius_mm": groove["major_radius_mm"]
                - groove["minor_radius_mm"],
                "hardware_horn_to_pulley": "fixed im URDF; gemeinsame Rotorgruppe in FreeCAD",
                "effective_winding_radius_mm": None,
            }
        drives.append((drive, frame))
    return drives


def attachment_candidates(visuals, surfaces):
    records = []
    patterns = re.compile(
        r"dowel|spring|pulley|joint|palm|backhand|wrist|panel|adapter|thumb attachment",
        re.IGNORECASE,
    )
    for visual in visuals:
        if not patterns.search(visual.definition.name):
            continue
        pose = exact_pose(visual)
        records.append(
            {
                "link": visual.link,
                "part": visual.definition.name,
                "geometry": visual.definition.digest,
                "placement": placement_record(pose),
                "spring_loop_centers_mm": [
                    coordinates(pose.multVec(App.Vector(*face["origin_mm"])))
                    for face in surfaces[visual.definition.digest]
                    if visual.definition.name.startswith("8464N103")
                    and face["kind"] == "Toroid"
                ],
            }
        )
    return records
