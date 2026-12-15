"""Check the model after a full SolidCraft save/reopen cycle."""

import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.spatial.transform import Rotation

from build import MODEL, REFERENCE


def verify(design, metrics):
    components = {c["id"]: c["name"] for c in design["components"]}
    assert len(components) == len(design["features"]) == 52
    assert len(design["occurrences"]) == len(metrics["bodies"]) == 314
    assert all(b["closed"] and b["volume_mm3"] > 0 for b in metrics["bodies"])
    placements = {o["name"]: o for o in design["occurrences"]}
    assert len(placements) == 314
    for digest, part in REFERENCE["geometries"].items():
        name = part["part"]
        instances = [i for i in REFERENCE["instances"] if i["geometry"] == digest]
        for number, instance in enumerate(instances, 1):
            occurrence = placements[f"{name}:{number}"]
            assert (
                components[occurrence["component"]] == name and occurrence["grounded"]
            )
            matrix = np.asarray(occurrence["transform"]).T
            pose = instance["placement"]
            np.testing.assert_allclose(matrix[:3, 3], pose["xyz_mm"], atol=1e-8, rtol=0)
            expected = Rotation.from_quat(pose["quaternion_xyzw"])
            actual = Rotation.from_matrix(matrix[:3, :3])
            assert (expected.inv() * actual).magnitude() < 1e-9
    print("52 Komponenten, 314 geschlossene Körper, 314 Einbaulagen geprüft.")


def test_model():
    with TemporaryDirectory() as folder:
        path = Path(folder) / "reopened.json"
        metrics = subprocess.check_output(
            ["solidcraft-cli", "run", "--in", MODEL, "--save", path]
        )
        verify(json.loads(path.read_bytes()), json.loads(metrics))


if __name__ == "__main__":
    test_model()
