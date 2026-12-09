"""Initialize the FreeCAD Assembly GUI view providers and model view."""

import re

import FreeCAD as App


def name_fingers(doc):
    proximal_groups = {
        "finger___joint_1_1": "Zeigefinger",
        "finger___joint_1": "Mittelfinger",
        "finger___joint_1_2": "Ringfinger",
        "pinky___joint_1": "Kleiner Finger",
        "dowel_pin_3": "Daumen",
    }
    children = {}
    for joint in doc.getObject("Joints").Group:
        if getattr(joint, "Source", None) == "URDF":
            parent, child = joint.Reference1[0], joint.Reference2[0]
            children.setdefault(parent.Name, []).append((joint, child))

    def label(joint, child, finger, segment):
        joint.Label = (
            f"{finger} · Gelenk {segment} · {joint.Name.removeprefix('Joint_')}"
        )
        child.Label = f"{finger} · Segment {segment}"
        for next_joint, next_child in children.get(child.Name, []):
            label(next_joint, next_child, finger, segment + 1)

    for connections in children.values():
        for joint, child in connections:
            if child.UrdfRootLink in proximal_groups:
                label(joint, child, proximal_groups[child.UrdfRootLink], 1)


def color(name):
    name = name.lower()
    if "panel" in name or "base plate" in name or "wrist" in name:
        return (0.25, 0.32, 0.41)
    if "insert" in name:
        return (0.76, 0.55, 0.22)
    if re.search(r"screw|spring|dowel", name):
        return (0.63, 0.68, 0.73)
    if re.search(r"xm430|dc15|b3b", name):
        return (0.15, 0.17, 0.20)
    if "pulley" in name:
        return (0.28, 0.50, 0.64)
    return (0.66, 0.75, 0.81)


def apply_presentation(doc):
    import FreeCADGui as Gui
    import JointObject

    doc.Label = "RUKA V1 · XM430 + XL330"
    name_fingers(doc)
    catalog = doc.getObject("ComponentLibrary")
    for component in catalog.Group:
        component.ViewObject.ShapeColor = color(component.Label)
        component.ViewObject.DisplayMode = "Shaded"
        component.Visibility = False
    catalog.Visibility = False
    for joint in doc.getObject("Joints").Group:
        view = joint.ViewObject
        if hasattr(joint, "JointType"):
            if not isinstance(view.Proxy, JointObject.ViewProviderJoint):
                JointObject.ViewProviderJoint(view)
            provider = view.Proxy
            if not hasattr(provider, "switch_JCS1"):
                provider.attach(view)
            provider.redrawJointPlacements(joint)
            joint.Visibility = False
        elif hasattr(joint, "ObjectToGround"):
            if not isinstance(view.Proxy, JointObject.ViewProviderGroundedJoint):
                JointObject.ViewProviderGroundedJoint(view)
            joint.Visibility = False
    assembly = doc.getObject("Assembly")
    assembly.Visibility = True
    for obj in doc.Objects:
        if obj.TypeId in {"App::Part", "App::Link"}:
            obj.ViewObject.show()
    App.setActiveDocument(doc.Name)
    view = Gui.activeDocument().activeView()
    view.viewAxonometric()
    view.fitAll()
    doc.recompute()
