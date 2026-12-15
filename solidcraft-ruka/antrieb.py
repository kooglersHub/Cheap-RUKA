"""Reproducible drive calculation for the right-hand RUKA reference assembly."""

import argparse
import csv

import numpy as np

from cables import bridge, chain, envelope, fixed, length, limit, spool, stroke, study
from routing import HERE, ROUTES, paths
from solidcables import STUDIES, VIA, moving_nodes, winding

# Fallback travel in motor ticks from RUKA/ruka_hand/utils/constants.py.
# Index by bus ID - 1, never by occurrence or tube insertion order.
RIGHT = [900, 600, 563, 1430, 930, 1340, 1058, 1000, 1270, 1200, 1300]


def save(name, headers, rows):
    with (HERE / name).open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, delimiter=";", lineterminator="\n")
        writer.writerow(headers)
        for row in rows:
            writer.writerow([round(x, 6) if isinstance(x, float) else x for x in row])


def drive(p, angle, torque, efficiency):
    if not (0 < angle <= 360 and torque >= 0 and 0 < efficiency <= 1):
        raise ValueError(
            "Stellwinkel (0,360], Drehmoment ≥ 0 und Wirkungsgrad (0,1] erforderlich."
        )
    motor, wrist, palm = ROUTES[p.number - 1][:3]
    _, _, r, _, _ = spool(p)
    low, high, arms = envelope(p)
    span = high - low
    travel = np.deg2rad(angle)
    equivalent = span / travel
    ticks = RIGHT[motor - 1]
    command = r * 2 * np.pi * ticks / 4096
    factor = 1000 * torque * efficiency
    neutral = study("Griff")[0]
    polyline = sum(
        map(
            length,
            [
                fixed(p, VIA[p.number - 1]),
                winding(p, neutral),
                moving_nodes(p, neutral),
            ],
        )
    )
    row = [
        p.label,
        motor,
        wrist,
        palm,
        p.route["finger"],
        p.route["role"],
        p.color,
        p.diameter,
        p.core,
        r,
        polyline,
        low,
        high,
        span,
        np.rad2deg(span / r),
        angle,
        equivalent,
        equivalent - p.diameter / 2,
        torque,
        efficiency,
        factor / r,
        factor / equivalent,
        ticks,
        command,
        command / travel,
    ]
    return row, arms


def export(angle=180, torque=1, efficiency=1):
    drives, levers, curves, poses, stations = [], [], [], [], []
    for p in paths():
        row, arms = drive(p, angle, torque, efficiency)
        drives.append(row)
        center, axis, r, t, e = spool(p)
        stations.append(
            [p.label, *center, *axis, *p.bore, *t, *e, *p.top, *p.moving[-1][1][-1]]
        )
        for i, joint in enumerate(chain(p)):
            levers.append([p.label, joint, limit(joint), *arms[joint]])
            q = np.arange(0, limit(joint) + 0.25, 0.25)
            samples = [bridge(p, i, v) for v in q]
            lengths = np.array([v[0] for v in samples])
            y = lengths[0] - lengths
            for v, (distance, arc), s, arm in zip(
                q, samples, y, np.gradient(y, np.deg2rad(q)), strict=True
            ):
                curves.append(
                    [
                        p.label,
                        joint,
                        v,
                        distance,
                        s,
                        arm,
                        "frei" if not len(arc) else "Bogen",
                    ]
                )
        for name in STUDIES:
            for k, q in enumerate(study(name)):
                s = stroke(p, q)
                poses.append([name, k, p.label, s, np.rad2deg(s / r), *q.values()])
    save(
        "Antriebe.csv",
        [
            "Platz",
            "ID",
            "PTFE_Wrist",
            "PTFE_Palm",
            "Finger",
            "Zug",
            "Farbe",
            "d_mm",
            "Nutgrund_mm",
            "r_eff_mm",
            "Polylinie_0_mm",
            "Hub_min_mm",
            "Hub_max_mm",
            "Spanne_mm",
            "Original_Spanne_deg",
            "MG_Winkel_deg",
            "MG_r_eff_min_mm",
            "MG_Nutgrund_rechnerisch_mm",
            "M_Nm",
            "eta",
            "F_Original_N",
            "F_MG_rechnerisch_N",
            "RUKA_Fallback_Ticks",
            "Fallback_mm",
            "MG_r_Fallback_mm",
        ],
        drives,
    )
    save(
        "Hebelarme.csv",
        [
            "Platz",
            "Gelenk",
            "q_max_deg",
            "h_min_mm",
            "h_0_mm",
            "h_max_mm",
            "s_min_mm",
            "s_max_mm",
        ],
        levers,
    )
    save(
        "Kennlinien.csv",
        [
            "Platz",
            "Gelenk",
            "q_deg",
            "Gelenkabschnitt_mm",
            "Hub_mm",
            "Hebel_mm",
            "Kontaktmodell",
        ],
        curves,
    )
    save(
        "Bewegung.csv",
        [
            "Studie",
            "Schritt",
            "Platz",
            "Hub_mm",
            "Rolle_deg",
            *[n + "_deg" for n in study("Griff")[0]],
        ],
        poses,
    )
    save(
        "Stationen.csv",
        [
            "Platz",
            *[
                f"{name}_{a}"
                for name in (
                    "Wickelzentrum",
                    "Achse",
                    "Bohrungsmund",
                    "Tangente",
                    "Deck_unten",
                    "Gegenlager",
                    "Anker",
                )
                for a in "xyz"
            ],
        ],
        stations,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--winkel", type=float, default=180)
    cli.add_argument("--moment", type=float, default=1)
    cli.add_argument("--eta", type=float, default=1)
    opts = cli.parse_args()
    export(opts.winkel, opts.moment, opts.eta)
