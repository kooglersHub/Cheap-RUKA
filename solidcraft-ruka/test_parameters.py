"""Re-evaluate the seven hidden interface masters without saving changes."""

import json
import subprocess

from solidcables import CACHE, HERE, MODEL
from test_cables import MASTERS


def test_parameters():
    CACHE.mkdir(exist_ok=True)
    reference = json.loads((HERE / "Modellpruefung.json").read_bytes())["master_mm3"]
    result = {}
    for direction in [-1, 1]:
        params = {
            "XL_B": 20.2 + 0.05 * direction,
            "XM_B": 46.8 + 0.05 * direction,
            "Sitz_D": 3 + 0.05 * direction,
            "Boden_T": 6 + 0.05 * direction,
            "XL_R": 8.9 + 0.025 * direction,
            "XM_R": 11.35 + 0.025 * direction,
        }
        args = [
            a for key, val in params.items() for a in ("--param", f"{key}={val:.4f} mm")
        ]
        target = CACHE / f"params{direction}.json"
        subprocess.run(
            ["solidcraft-cli", "run", "--in", MODEL, *args, "--json-out", target],
            check=True,
        )
        measured = json.loads(target.read_bytes())["bodies"]
        volumes = {
            b["name"]: b["volume_mm3"]
            for b in measured
            if b["name"] in MASTERS and b["closed"]
        }
        assert set(volumes) == set(MASTERS)
        for part, v in volumes.items():
            increasing = part in ("Bodenplatte", "Muster XL", "Muster XM")
            assert (v - reference[part]) * direction * (1 if increasing else -1) > 0, (
                part,
                v,
                reference[part],
            )
        result[direction] = {"params_mm": params, "volumes_mm3": volumes}
    (HERE / "Parameterpruefung.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    test_parameters()
