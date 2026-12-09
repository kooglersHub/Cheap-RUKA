# Validierung der RUKA-V1-Baugruppe

FreeCAD 1.1.4. Die Einzelergebnisse und Prüfmessungen stehen in `validierungsdaten.json`.

## Geometrie, Lage und Abmessungen

| Prüfung | Ergebnis |
|---|---:|
| Erfasste Original-STEP-Instanzen | 194 |
| Instanzen in der vollständigen FCStd-Datei | 314 |
| Ergänzungen aus Einzel-STEP und URDF | 120 |
| Stücklistenpositionen nach Geometrie | 52 |
| Verschiedene STEP-Geometrien mit direkter B-Rep-Gegenprobe | 42 |
| Größte gemessene B-Rep-Stichprobenabweichung | 0.00000000 mm |
| Größte Abweichung der Welt-Hüllbox im STEP-Umfang | 0.00000000 mm |
| Größte Instanzabweichung von der jeweils verwendeten Quellpose | 0.00000000 mm / 0.00000000° |
| Größte URDF-Abweichung in den zugeordneten STEP-Instanzen | 0.002154 mm / 0.000878° |
| Größter Abstand der STL-Stichprobenpunkte zum Einzel-STEP | 0.004419 mm |

Die B-Rep-Gegenprobe erfasst Topologie, lokale Hüllbox, Volumen, Fläche und bis zu 14 Scheitelpunkte je Richtung. Der Stichprobentest bestimmt keine globale Hausdorff-Distanz. Die vollständige Baugruppe enthält zusätzlich STEP-Volumenkörper für die Instanzen, deren Position nur durch URDF belegt ist. Ihre Lage wurde gegen die URDF-Kette geprüft.

Die Stückliste übernimmt die Exportnamen. Beispielsweise heißt ein Verbindungselement `M5 x 6`. Seine modellierte Außenlänge einschließlich Kopf beträgt 13,00 mm. Quellname und gemessenes Außenmaß stehen deshalb in getrennten Spalten.

## Gelenke und Antriebe

| Prüfung | Ergebnis |
|---|---:|
| Native URDF-Drehgelenke | 15 |
| Gültige native Komponentenreferenzen | 52 |
| Gelenke mit URDF-Winkelgrenzen | 14 |
| Ergänzte geometrische Motorabtriebsachsen | 11 |
| Gelenkachsen mit Stift-Gegenprobe | 15 |
| Größte Quer- und Winkelabweichung zur Stiftachse | 0.001196 mm / 0.000329° |
| Native Solver-Rückgabe in Referenzlage | 0 |
| Größte Korrektur des Solvers in Referenzlage | 0.00000000 mm / 0.00000000° |
| Einzelne Schwenkproben in zulässigem Bereich | 26 / 26 |
| Skriptprüfung beider Grenzen einschließlich Ablehnung außerhalb | 14 / 14 |

Für jedes Gelenk prüft der native Solver zuerst eine zulässige Drehung um ±5°. Eine zweite Probe prüft, ob der Solver einen absichtlich eingebrachten axialen Versatz von 0,125 mm auf weniger als 0,000001 mm korrigiert. Die URDF-Winkelgrenzen wurden unverändert in FreeCAD übernommen. Der direkte Assembly-Solver nimmt in einem separaten Probeaufbau auch vorgegebene Winkel außerhalb der Grenzen an. `pose.py` prüft die Grenzen deshalb vor der Poseänderung. Kollisionsfreiheit über den Bewegungsbereich, mechanische Anschläge, Motorgrenzwinkel und Seillasten bleiben offen.

## Wiederöffnen und erneutes Speichern

`migrationScript4()` in der installierten FreeCAD-Version 1.1.4 liest die Unterelemente an den Positionen 0 und 1. Die vorangegangene FCStd-Datei speicherte bei jeder Referenz nur einen Eintrag. Ein mit `Assembly_CreateJointRevolute` in der FreeCAD-GUI erzeugtes Referenzgelenk speicherte je `App::PropertyXLinkSub` zwei Einträge. Bei einer Auswahl der ganzen Komponente sind Element- und Vertex-Untername beide leer. Der Generator verwendet dieses Format und behält die expliziten Gelenkrahmen bei.

| GUI-Prüfung | Referenzen | Bewegungsproben | Winkelgrenzen | Warnungen und Fehler im FreeCAD-Log |
|---|---:|---:|---:|---:|
| Frische Sitzung, neu erzeugte FCStd geöffnet, neu berechnet und gespeichert | 52/52 | 26/26 | 14/14 | 0 |
| Weitere frische Sitzung, erneut gespeicherte FCStd geöffnet und neu berechnet | 52/52 | 26/26 | 14/14 | 0 |

FreeCAD wurde zwischen den Prüfungen vollständig beendet. Gegenüber der Ausgangsdatei sind die referenzierten Komponenten, die 52 lokalen Gelenkrahmen einschließlich ihrer Orientierungen und die Winkelgrenzen identisch. Bei den Korrekturproben hat der native Solver an jedem Gelenk den eingebrachten axialen Versatz beseitigt. Die Einzelwerte stehen unter `joint_reference_roundtrip` in `validierungsdaten.json`.

## Offene Angaben

Der STEP-Export enthält keine zusammenhängenden Seilkörper. URDF enthält keine Mimic- oder Transmission-Tags. Die qualitative PIP/DIP-Kopplung, die Segmente mit Seilbefestigung und die Führungsstationen sind aus Veröffentlichung und Montageanleitung belegt. Exakte räumliche Seilverläufe, Zuordnung der CAD-Motorpositionen zu einzelnen Seilen, gespannte Seillängen, Seilhübe, Vorspannung, effektive Wickelradien und numerische Kopplungsgesetze bleiben offen. Die drei XM430-Modelle sind jeweils ein B-Rep-Körper. In FreeCAD sind ihre Abtriebsachsen geometrische Bewegungsdaten ohne separaten Rotorkörper. [RUKA-Publikation](https://arxiv.org/html/2504.13165v1#S3.SS2) · [PTFE-Führungsplan](https://ruka.gitbook.io/instructions/hardware/ptfe-tubes)
