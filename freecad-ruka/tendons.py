"""Published RUKA V1 tendon topology tied to the exported URDF joint names."""

PAPER = "https://arxiv.org/html/2504.13165v1#S3.SS2"
FINGER_ASSEMBLY = "https://ruka.gitbook.io/instructions/hardware/finger-assembly"
THUMB_ASSEMBLY = "https://ruka.gitbook.io/instructions/hardware/thumb-assembly"
PTFE = "https://ruka.gitbook.io/instructions/hardware/ptfe-tubes"
PALM = "https://ruka.gitbook.io/instructions/hardware/palm-assembly"
BASE = "https://ruka.gitbook.io/instructions/hardware/attach-wrist-and-motorbase"
PULLEYS = "https://ruka.gitbook.io/instructions/hardware/mount-pulleys"
CONTROL = "https://github.com/ruka-hand/RUKA/blob/main/ruka_hand/control/hand.py"
CONSTANTS = "https://github.com/ruka-hand/RUKA/blob/main/ruka_hand/utils/constants.py"


def published_tendons():
    fingers = (
        ("Zeigefinger", (5, 4), ("revolute_1_4", "revolute_1_5", "revolute_2_5"), "1"),
        ("Mittelfinger", (7, 6), ("revolute_4", "revolute_1", "revolute_2"), ""),
        ("Ringfinger", (8, 9), ("revolute_3", "revolute_1_2", "revolute_2_3"), "2"),
        (
            "Kleiner Finger",
            (10, 11),
            ("revolute_2_1", "revolute_1_1", "revolute_2_2"),
            "pinky",
        ),
    )
    common_route = [
        "PTFE-Führung in Handfläche und Handgelenk",
        "Durchführung in der Motorbasis-Deckplatte",
        "Knoten in der Abtriebsrolle",
    ]
    studio_prefixes = {
        "Zeigefinger": "Index",
        "Mittelfinger": "Middle",
        "Ringfinger": "Ring",
        "Kleiner Finger": "Pinky",
    }
    routes = []
    for finger, motor_ids, (mcp, pip, dip), suffix in fingers:
        family = "pinky" if suffix == "pinky" else "finger"
        link_suffix = f"_{suffix}" if suffix in {"1", "2"} else ""
        for joint_set, joint_ids, index, motor_id in (
            ("MCP", [mcp], 1, motor_ids[0]),
            ("PIP/DIP", [pip, dip], 3, motor_ids[1]),
        ):
            routes.append(
                {
                    "finger": finger,
                    "role": joint_set,
                    "urdf_joints": joint_ids,
                    "tendon_anchor_link": f"{family}___joint_{index}{link_suffix}",
                    "tendon_anchor": "Knoten in Seilbohrung des Segmentes",
                    "documented_stations": [
                        "Fingergelenkkörper",
                        "Knöchelführung",
                        *common_route,
                    ],
                    "upstream_motor_id": motor_id,
                    "motor_family": "XL330",
                    "cad_guide_evidence": {
                        "part_studio": "Palm.fs",
                        "feature_name_prefix": f"{studio_prefixes[finger]} - PTFE",
                        "guide_features": [
                            "Kreise in Versatzebene",
                            "zwei Loft-Führungen",
                            "Anschläge",
                        ],
                        "hole_expression": "#ptfe_tube_hole",
                        "stopper_sketch_diameter_mm": 3.0,
                        "note": "Führungspaar je Finger. Die Zuordnung der beiden Kanäle zu MCP und PIP/DIP ist hier nicht verifiziert.",
                    },
                    "source": [
                        PAPER,
                        FINGER_ASSEMBLY,
                        PTFE,
                        BASE,
                        PULLEYS,
                        CONTROL,
                        CONSTANTS,
                    ],
                }
            )
    for index, (role, joint) in enumerate(
        (("CMC", "revolute_5"), ("MCP", "revolute_1_3"), ("IP", "revolute_2_4")), 1
    ):
        routes.append(
            {
                "finger": "Daumen",
                "role": role,
                "urdf_joints": [joint],
                "tendon_anchor_link": f"thumb___joint_{index}",
                "tendon_anchor": "Seilschlaufe an M3-Schraube"
                if index == 1
                else "Knoten in Seilbohrung des Segmentes",
                "documented_stations": [
                    "Daumengelenkkörper",
                    "Daumenaufnahme und Handgelenk",
                    "Durchführung in der Motorbasis-Deckplatte",
                    "Knoten in der Abtriebsrolle",
                ],
                "upstream_motor_id": index,
                "motor_family": "XM430",
                "source": [
                    PAPER,
                    THUMB_ASSEMBLY,
                    PALM,
                    BASE,
                    PULLEYS,
                    CONTROL,
                    CONSTANTS,
                ],
            }
        )
    for route in routes:
        route.update(
            export_drive_id=None,
            anchor_xyz_mm=None,
            guide_channel_centrelines_mm=None,
            tensioned_length_mm=None,
            tendon_stroke_mm=None,
            transfer_ratio=None,
            relation_type="gemeinsamer Seilzug mit Federrückstellung"
            if len(route["urdf_joints"]) > 1
            else "ein Seil je Gelenk",
        )
    return {
        "status": "Topologie aus publizierter V1-Montage und Kinematik, mit den URDF-Gelenknamen abgeglichen",
        "scope": "Die Software-IDs belegen die Kanalbelegung der veröffentlichten Steuerung. Eine Zuordnung zu den einzelnen CAD-Einbaupositionen und ein numerisches Übertragungsgesetz sind unbelegt.",
        "routes": routes,
        "source_publication": PAPER,
        "routing_diagrams": PTFE,
        "spring_return": "Federbelastete Öffnung der Finger",
        "motor_range_calibration": "https://github.com/ruka-hand/RUKA#calibrating-motor-ranges",
        "unmodeled_hardware": [
            {
                "part": "Geflochtene Zugschnur",
                "functional_count": 11,
                "diameter_mm": None,
                "paper_rating_lbf": 200,
                "source": "https://arxiv.org/html/2504.13165v1#S3.SS3.SSS2",
            },
            {
                "part": "PTFE-Führungsrohr",
                "functional_count": None,
                "dimensions_mm": None,
                "source": PTFE,
            },
            {
                "part": "Große Abtriebsrolle",
                "functional_count": 3,
                "part_studio": "XM-430 Pulley.fs",
                "source": PULLEYS,
            },
        ],
        "servo_catalog_data": [
            {
                "published_variant": "XL330-M288-T",
                "internal_ratio": 288.4,
                "source": "https://emanual.robotis.com/docs/en/dxl/x/xl330-m288/",
            },
            {
                "published_variant": "XM430-W210-T",
                "internal_ratio": 212.6,
                "source": "https://emanual.robotis.com/docs/en/dxl/x/xm430-w210/",
            },
        ],
    }


def label_joint_couplings(document):
    """Keep the evidenced shared-tendon connection on both native joints."""
    for route in published_tendons()["routes"]:
        for joint_id in route["urdf_joints"]:
            joint = document.getObject(f"Joint_{joint_id}")
            if "TendonTopology" not in joint.PropertiesList:
                joint.addProperty(
                    "App::PropertyString", "TendonTopology", "Seilmechanik"
                )
                joint.addProperty(
                    "App::PropertyInteger", "PublishedMotorId", "Seilmechanik"
                )
            joint.TendonTopology = f"{route['finger']} / {route['role']}"
            joint.PublishedMotorId = route["upstream_motor_id"]
            joint.setEditorMode("TendonTopology", 1)
            joint.setEditorMode("PublishedMotorId", 1)


if __name__ == "__main__":
    import json
    from pathlib import Path

    path = Path(__file__).with_name("mechanik.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    data["transmission"]["published_topology"] = published_tendons()
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
