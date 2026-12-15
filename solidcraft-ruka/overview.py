"""Label the model's actual neutral polylines, with optional hover isolation."""

import csv

import numpy as np

from cables import fixed, study
from routing import HERE, paths
from solidcables import VIA, moving_nodes, winding


def text(x, y, value, size=17, weight=400, color="#142e43"):
    return f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}">{value}</text>'


def profile(p, pose, view, offset):
    section = fixed(p, VIA[p.number - 1])
    i = 2 + len(p.wrist)
    j = i + len(VIA[p.number - 1]) + 1
    points = [
        np.vstack([winding(p, pose), section[: i + 1]]),
        section[i : j + 1],
        np.vstack([section[j:], moving_nodes(p, pose)]),
    ]
    svg = []
    for number, curve in enumerate(points):
        xy = np.c_[offset + 2.1 * (curve @ view), 933 - 2.1 * curve[:, 2]]
        coords = " ".join(f"{u:.2f},{v:.2f}" for u, v in xy)
        dash = 'stroke-dasharray="6 4"' if number == 1 else ""
        svg.append(
            f'<polyline points="{coords}" {dash} stroke="{p.color}" fill="none" stroke-width="2.7"/>'
        )
        if number != 1:
            x, y = xy[0 if number == 0 else -1]
            svg.append(f'<circle cx="{x}" cy="{y}" r="4.25" fill="{p.color}"/>')
    return "".join(svg)


def draw():
    svg = [
        """<svg xmlns="http://www.w3.org/2000/svg" width="1360" height="1000" viewBox="0 0 1360 1000">
    <title>RUKA • Seile und Antriebe der rechten Hand</title>
    <style>text{font-family:Segoe UI,Arial,sans-serif;font-variant-numeric:tabular-nums}
    .lines:has(.line:hover) .line:not(:hover),.lines:has(.line:focus) .line:not(:focus){opacity:.12}
    .line:hover polyline,.line:focus polyline{stroke-width:4}
    .line:hover rect,.line:focus rect{fill:#e2eef4}</style>
    <rect width="1360" height="1000" fill="#f3f7fa"/>
    <rect x="22" y="106" width="614" height="800" rx="18" fill="white"/>
    <rect x="652" y="106" width="684" height="800" rx="18" fill="white"/>""",
        text(42, 56, "RUKA    /    Seilwege der rechten Hand", 33, 650),
        text(
            43,
            85,
            "SolidCraft   •   Ausgangslage und Griff   /   Linien oder Tabellenzeilen zum Hervorheben auswählen",
            17,
        ),
        text(50, 143, "01    Ausgangslage", 19, 600),
        text(392, 143, "02    Griff · Schritt 10", 19, 600),
        text(682, 151, "Einbauplätze und erforderlicher Seilhub", 23, 650),
    ]
    for x, label in zip(
        [710, 770, 818, 967, 1060, 1164, 1254],
        ["Platz", "ID", "Finger", "Zug", "PTFE W/P", "Min.", "Max."],
        strict=True,
    ):
        svg.append(text(x, 199, label, 16, 650, "#45667c"))
    for y, z in [(933 - 2.1 * 152.6, "Deckplatte"), (933 - 2.1 * 262.3, "Knöchel")]:
        svg.append(f'<path d="M37 {y}h584" stroke="#cfdae2" stroke-dasharray="3 4"/>')
        svg.append(text(313, y - 6, z, 13, 400, "#52697c"))
    svg.append('<g class="lines">')
    with (HERE / "Antriebe.csv").open(encoding="utf-8-sig") as file:
        records = list(csv.DictReader(file, delimiter=";"))
    for i, (p, row) in enumerate(zip(paths(), records, strict=True)):
        y = 237 + 43 * i
        svg.append(
            f'<g class="line" tabindex="0"><title>{p.label} · {row["Finger"]} {row["Zug"]}</title>'
        )
        svg.append(profile(p, study("Griff")[0], [0.88, 0.475, 0], 176))
        svg.append(profile(p, study("Griff")[10], [0.32, 0.947, 0], 488))
        svg.append(
            f'<rect x="666" y="{y - 27}" width="654" height="40" fill="{("#f4f8fa" if i % 2 == 0 else "#fff")}"/>'
        )
        svg.append(f'<circle cx="689" cy="{y - 6}" r="7" fill="{p.color}"/>')
        values = [
            p.label + ("*" if p.number == 7 else ""),
            row["ID"],
            row["Finger"],
            row["Zug"],
            row["PTFE_Wrist"] + " / " + row["PTFE_Palm"],
            *[
                f"{float(row[key]):.2f}".replace(".", ",")
                for key in ["Hub_min_mm", "Hub_max_mm"]
            ],
        ]
        for x, value in zip(
            [710, 770, 818, 967, 1060, 1164, 1254], values, strict=True
        ):
            svg.append(text(x, y, value, 17, 600 if x == 710 else 400))
        svg.append("</g>")
    svg.extend(
        [
            "</g>",
            text(682, 724, "Hub in mm ab neutral · positiv = Einziehen", 18, 650),
            text(
                682,
                759,
                "W/P = Einfädelnummer am Handgelenk und an der Handfläche.",
                16,
            ),
            text(
                682,
                788,
                "* A07 durch Ausschluss. Die Anleitung zeigt zweimal ID 6.",
                16,
            ),
            text(682, 817, "Daumenbelegung und Lage der Knoten am Aufbau prüfen.", 16),
            text(
                682,
                855,
                "Die Extrema gelten für unabhängig variierte Gelenkwinkel.",
                16,
            ),
            text(
                682, 881, "Sie sind keine gemessenen Anschläge oder Freigabewerte.", 16
            ),
            text(
                42,
                945,
                "Gestrichelt   ·   angenommener Schlauchweg im Hohlraum    /    Punkte   ·   modellierte Anker",
                18,
                600,
            ),
            text(
                42,
                974,
                "Schrägprojektionen aus den Seilkoordinaten. Fingerführungen und Umschlingungen sind geometrische Näherungen.",
                16,
            ),
            "</svg>",
        ]
    )
    (HERE / "Seilplan.svg").write_text("\n".join(svg), encoding="utf-8")


if __name__ == "__main__":
    draw()
