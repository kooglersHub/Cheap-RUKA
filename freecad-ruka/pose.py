"""Set verified local joint angles in a FreeCAD document, with URDF limit checks.

Run in the FreeCAD Python console on an open copy of the reference assembly:
    import sys
    sys.path.insert(0, r"C:\\path\to\freecad-ruka")
    from pose import PoseController
    controller = PoseController(App.ActiveDocument)
    controller.set_angles({"Joint_revolute_1": 10.0})
    controller.set_angles({})
"""

import math

import FreeCAD as App


class PoseController:
    def __init__(self, document):
        self.document = document
        self.assembly = document.getObject("Assembly")
        self.joints = {
            obj.Name: obj
            for obj in document.getObject("Joints").Group
            if hasattr(obj, "JointType") and obj.JointType == "Revolute"
        }
        self.home = {
            obj.Name: obj.Placement
            for obj in self.assembly.Group
            if obj.TypeId == "App::Part"
        }

    def check_angle(self, joint, angle):
        if not math.isfinite(angle):
            raise ValueError(f"{joint.Name}: Winkel muss endlich sein")
        if joint.EnableAngleMin and angle < joint.AngleMin.Value - 1e-10:
            raise ValueError(
                f"{joint.Name}: {angle}° unterschreitet {joint.AngleMin.Value}°"
            )
        if joint.EnableAngleMax and angle > joint.AngleMax.Value + 1e-10:
            raise ValueError(
                f"{joint.Name}: {angle}° überschreitet {joint.AngleMax.Value}°"
            )

    def set_angles(self, angles):
        """Set degrees relative to the reference pose, leaving unspecified joints at zero."""
        for name, angle in angles.items():
            if name not in self.joints:
                raise ValueError(f"Unbekanntes Drehgelenk: {name}")
            self.check_angle(self.joints[name], angle)
        downstream = {}
        for joint in self.joints.values():
            downstream.setdefault(joint.Reference1[0].Name, []).append(joint)
        child_names = {joint.Reference2[0].Name for joint in self.joints.values()}
        positions = {}

        def place(parent_name, parent_pose):
            positions[parent_name] = parent_pose
            for joint in downstream.get(parent_name, []):
                child = joint.Reference2[0]
                spin = App.Placement(
                    App.Vector(),
                    App.Rotation(App.Vector(0, 0, 1), angles.get(joint.Name, 0.0)),
                )
                place(
                    child.Name,
                    parent_pose * joint.Placement1 * spin * joint.Placement2.inverse(),
                )

        for root, placement in self.home.items():
            if root not in child_names:
                place(root, placement)
        if set(positions) != set(self.home):
            raise ValueError("Gelenkgraph ist unvollständig oder enthält einen Zyklus.")
        self.document.openTransaction("RUKA Gelenkwinkel")
        try:
            for name, placement in positions.items():
                self.document.getObject(name).Placement = placement
            self.document.recompute()
        except Exception:
            self.document.abortTransaction()
            raise
        self.document.commitTransaction()
