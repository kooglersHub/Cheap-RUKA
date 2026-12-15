import hashlib
import json
import os
import subprocess
from pathlib import Path

from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
REFERENCE = json.loads(
    (HERE.parent / "freecad-ruka/mechanik.json").read_text(encoding="utf8")
)
MODEL = HERE / "RUKA-XM430-XL330.sc"


def import_parts():
    commands = []
    conversions = []
    cache = HERE / "cache"
    cache.mkdir(exist_ok=True)
    for digest, part in REFERENCE["geometries"].items():
        source = HERE.parent / part["step_file"]
        data = source.read_bytes().split(b"ENDSEC;", 1)[1]
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"STEP geändert: {source}")
        params = {"link": False}
        # Preserve the small faces and thread trims lost in the direct STEP import.
        if part["part"] in {"Finger - Joint 3", "Pinky - Joint 1", "m3 8mm screw"}:
            conversions.append(source)
            source = cache / source.name
        if part["part"] == "kinova_ruka_adapter":
            params["reader"] = "cadmpeg"
        commands.append(
            {"command": "file.insert_step", "params": dict(params, path=str(source))}
        )
    freecad = os.getenv("FREECAD_PYTHON", "C:/Program Files/FreeCAD 1.1/bin/python.exe")
    subprocess.run([freecad, HERE / "reexport.py", *conversions], cwd=cache, check=True)
    (HERE / "imports.json").write_text(json.dumps(commands))
    with (HERE / "fixedlog.json").open("w") as log:
        subprocess.run(
            [
                "solidcraft-cli",
                "run",
                "imports.json",
                "--save",
                "parts.json",
                "--results",
            ],
            cwd=HERE,
            stdout=log,
            check=True,
        )


def transform(instance):
    pose = instance["placement"]
    rotation = Rotation.from_quat(pose["quaternion_xyzw"]).as_matrix().tolist()
    matrix = [row + [offset] for row, offset in zip(rotation, pose["xyz_mm"])] + [
        [0, 0, 0, 1]
    ]

    # SolidCraft stores the four columns of a homogeneous transform.
    return list(zip(*matrix))


def assemble():
    design = json.loads((HERE / "parts.json").read_text(encoding="utf8"))
    results = json.loads((HERE / "fixedlog.json").read_text(encoding="utf8"))
    components = {item["id"]: item for item in design["components"]}
    templates = {item["id"]: item for item in design["occurrences"]}
    design["name"] = MODEL.stem
    for (digest, part), result in zip(
        REFERENCE["geometries"].items(), results, strict=True
    ):
        if len(result["bodies"]) != 1 or result.get("surface_bodies"):
            raise ValueError(result["name"])
        feature = next(
            f for f in design["features"] if f["component"] == result["component"]
        )
        feature["name"] = part["part"]
        feature["body_names"] = [part["part"]]
        components[result["component"]]["name"] = part["part"]
        base = templates[result["occurrence"]]
        instances = [i for i in REFERENCE["instances"] if i["geometry"] == digest]
        for number, instance in enumerate(instances, 1):
            occurrence = base
            if number > 1:
                occurrence = dict(base, id=design["next_id"])
                design["next_id"] += 1
                design["occurrences"].append(occurrence)
            occurrence.update(
                name=f"{part['part']}:{number}",
                grounded=True,
                transform=transform(instance),
            )
    (HERE / "assembly.json").write_text(json.dumps(design), encoding="utf8")
    subprocess.run(
        ["solidcraft-cli", "run", "assembly.json", "--save", MODEL],
        cwd=HERE,
        check=True,
        stdout=subprocess.DEVNULL,
    )


if __name__ == "__main__":
    import_parts()
    assemble()
