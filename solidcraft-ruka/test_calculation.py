"""Independent checks for payout, lever signs and synchronization."""

import json

import numpy as np

from antrieb import drive
from cables import chain, length, limit, spool, stroke, study
from routing import HERE, paths
from solidcables import STUDIES, moving_nodes, winding


def test_sizing():
    # The radius must double at half travel. Force scales with eta * torque / r.
    for p in paths():
        base, arms = drive(p, 180, 1, 1)
        small, _ = drive(p, 90, 0.5, 0.8)
        np.testing.assert_allclose(small[16], base[16] * 2)
        np.testing.assert_allclose(small[21], base[21] * 0.2)
        np.testing.assert_allclose(small[20], base[20] * 0.4)
        np.testing.assert_allclose(base[13], base[12] - base[11])
        np.testing.assert_allclose(base[13], base[16] * np.pi)
        if p.route["role"] == "PIP/DIP":
            mcp, pip, dip = chain(p)
            assert arms[mcp][2] < 0 and arms[pip][0] > 0 and arms[dip][0] > 0
            assert stroke(p, {mcp: limit(mcp)}) < 0
            np.testing.assert_allclose(
                stroke(p, {pip: limit(pip), dip: limit(dip)}), base[12], atol=1e-6
            )


def test_balance():
    # Sampling the display geometry introduces a small chord error.
    results = {}
    for p in paths():
        errors = []
        for name in STUDIES:
            frames = study(name)
            totals = [
                length(winding(p, q)) + length(moving_nodes(p, q)) for q in frames
            ]
            errors.append(max(abs(np.array(totals) - totals[0])))
            assert abs(totals[-1] - totals[0]) < 1e-8
        _, _, r, _, _ = spool(p)
        results[p.label] = {
            "r_mm": float(r),
            "max_display_drift_mm": float(max(errors)),
        }
        assert max(errors) < 0.15, (p.label, errors)
    (HERE / "Laengenbilanz.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    test_balance()
    test_sizing()
