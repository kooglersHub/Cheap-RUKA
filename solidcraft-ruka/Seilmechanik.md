# RUKA rechts · Seilantriebe der XM430/XL330-Hand

**Arbeitsstand für den Umbau.** [RUKA-Seilmechanik.sc](RUKA-Seilmechanik.sc) ist eine Erweiterung von [RUKA-Mechanik.sc](RUKA-Mechanik.sc) aus 9635898. Die Finger, Motoren und Gehäuse der bewegten Baugruppe bleiben Originalimporte. Es gibt keine MG996R-Basis. Die Antriebswerte beschreiben einen begrenzten Bewegungsbereich. Für die spätere Dimensionierung ist der Unterschied zu den wesentlich längeren Software-Stellwegen wichtig.

[Seilplan mit Hervorhebung](Seilplan.svg) · [Antriebe](Antriebe.csv) · [Koordinaten](Stationen.csv) · [Prüfbericht](Pruefbericht.md)

![Übersicht der elf Einbauplätze, Seile und Hübe](Seilplan.svg)

## Bedienung in SolidCraft

1. Im Baugruppenbrowser die elf Komponenten **Seil A01 … Seil A11** einzeln am Auge schalten. Die jeweilige untergeordnete Marke zeigt den Materialtransport an. Die Kugeln an beiden Enden markieren die angenommene Anbindung. Die Farben unterscheiden die Seile im Modell und im Seilplan. Die Bauanleitung verwendet eine eigene Farbfolge.
2. **Griff** oder **DIP zuerst** in den Bewegungsstudien auswählen. Schritt 0 startet neutral, Schritt 10 zeigt die größte Studienbeugung, Schritt 20 stellt die Ausgangslage wieder her. Nur die ganzzahligen Schritte sind berechnet. Beim Wechsel zuerst zu 0 oder 20 zurückkehren. Die 13 Studien mit „Alt -“ und das manuelle Drehen eines Einzelgelenks bewegen die Seilgeometrie nicht synchron.
3. **V1 Schnittstellen** ist ausgeblendet. Zum Bearbeiten diese Komponente mit ihren beiden Unterkomponenten isolieren. Sie liegt am Einbauort der Originalteile. Bei Exporten, Massen- und Kollisionsauswertungen Referenzmuster, Anzeigeseile und Marken bewusst aus der Auswahl lassen. Ausblenden allein kann bei einer Gesamtauswertung Körper mitzählen.

[Neutrale Seilansicht](Seilansicht.png) · [Griff mit Gehäuse](Griff.png) · [Seile von der Seite](Seilbeugung.png) · [Native Schnittstellen](Schnittstellen.png)

## Zuordnung und Nachweis

A bezeichnet den physischen Platz der bestehenden SolidCraft-Datei. ID bezeichnet die DYNAMIXEL-Busadresse im [Steuercode](https://github.com/ruka-hand/RUKA/blob/main/ruka_hand/control/hand.py). Die [Fingerlisten](https://github.com/ruka-hand/RUKA/blob/main/ruka_hand/utils/constants.py) sind nullbasiert. W und P bezeichnen die **Einfädelreihenfolge** der [PTFE-Skizzen](https://ruka.gitbook.io/instructions/hardware/ptfe-tubes) an Wrist und Palm. Die gleichfarbigen Kanäle übernehmen, besonders bei 9 und 10. Die Tabelle verwendet die Sicht von außen auf die jeweilige Motorplatte, Z nach oben.

| Platz | Platte und Lage | ID | W → P | Deckfläche | Ziel und Endglied | s min … max mm | r bei 180° mm | r aus Softwareweg mm |
|---|---|---:|---|---:|---|---:|---:|---:|
| A01 | 1 unten rechts | 11 | 2 → 2 | 32 | Klein PIP/DIP, J3 | −2,71 … 6,57 | 2,95 | 5,89 |
| A02 | 1 oben links | 8 | 3 → 3 | 28 | Ring MCP, J1 | 0 … 2,75 | 0,88 | 4,53 |
| A03 | 1 oben rechts | 10 | 1 → 1 | 36 | Klein MCP, J1 | 0 … 2,82 | 0,90 | 5,43 |
| A04 | 1 unten links | 9 | 4 → 4 | 24 | Ring PIP/DIP, J3 | −2,71 … 6,59 | 2,96 | 5,75 |
| A05 | 2 unten links | 5 | 5 → 5 | 54 | Zeige MCP, J1 | 0 … 2,72 | 0,86 | 4,21 |
| A06 | 2 oben rechts | 6 | 8 → 8 | 51 | Mitte PIP/DIP, J3 | −2,71 … 6,92 | 3,06 | 6,07 |
| A07 | 2 unten rechts | 7* | 7 → 7 | 62 | Mitte MCP, J1 | 0 … 2,71 | 0,86 | 4,79 |
| A08 | 2 oben links | 4 | 6 → 6 | 58 | Zeige PIP/DIP, J3 | −2,71 … 6,59 | 2,96 | 6,48 |
| A09 | Daumen Mitte | 1 | 10 → 9 | 44 | CMC, J1 | 0 … 1,68 | 0,54 | 5,15 |
| A10 | Daumen oben | 2 | 11 → 11 | 48 | MCP, J2 | 0 … 2,74 | 0,87 | 3,44 |
| A11 | Daumen unten | 3 | 9 → 10 | 40 | IP, J3 | −1,51 … 2,53 | 1,29 | 3,22 |

**Beleggrenze.** Die [Motorbasis-Anleitung](https://ruka.gitbook.io/instructions/hardware/motor-base-assembly) beschriftet beide rechten Plätze von Platte 2 mit 6. Oben führt der passende Ausgang zum distalen Mittelfingerzug. Unten bleibt ID 7 für dessen MCP. Das ist eine begründete Zuordnung durch Ausschluss. Die Anleitung nennt im Materialabschnitt elf XL330. Maßgeblich für diese Variante sind die [geöffnete Onshape-Kopie](https://cad.onshape.com/documents/c08e5dd09364a01d6262be0f/w/4f7a671b15c56326b9b9396a/e/262a80db94be27685887cd79), die ursprünglichen Einzelexporte und das Blatt „Single Hand BOM“ der [Stückliste](https://ruka.gitbook.io/instructions/hardware/bill-of-materials) mit acht XL und drei XM. Die Daumenzuordnung folgt der lokalen Topologie, den Farbwegen, Auslässen und Ankersegmenten. Das Steuerprogramm nennt für den Daumen die Dreiergruppe. Es belegt die einzelne Bindung am aufgebauten Exemplar nur eingeschränkt. ID 6/7 und alle drei Daumenseile vor der Umrüstung am realen Aufbau durch Verfolgen der Seile bestätigen.

### Woher die Punkte kommen

Die Indizes in [routing.py](routing.py) bezeichnen für Flächen die Nummer im Analytikexport und für Splines die nullbasierte Reihenfolge im STEP. [kanaele.json](kanaele.json) enthält die daraus berechneten räumlichen Stationen in mm im STEP-Baugruppenrahmen der Neutralstellung. [freilauf.json](freilauf.json) ergänzt je zwölf geschätzte Stützpunkte zwischen Wrist und Palm. Die Positionen sind abschnittsweise unterschiedlich belastbar.

- **Rolle.** A01–A08 verwenden Pulley, A09–A11 die drei Vorkommen von Part 1 auf den XM430. Der ältere Topologieexport erfasst die großen Rollen unvollständig. Der XL-Nutgrund stammt aus dem Torus, der XM-Nutgrund aus der gemeinsamen Kreiskante der Splineflanken bei lokal z = 1,983325 mm. Einheitsachse n und Zentrum C bestimmen die Ebene n·(X−C) = 0. Die Querbohrung Ø 1,8 mm ist durch beide FeatureScripts gestützt. Eine Mündung wird aus der Bohrungsachse am Nutgrund angenähert. Bohrungswahl, Knoten im Material, Ausgangswicklung und Vorspannung sind am Original offen. Siehe [Rollenmontage](https://ruka.gitbook.io/instructions/hardware/mount-pulleys).
- **Abgang.** Die Seilachse liegt für Ø 0,75 mm auf r = 8,9 + 0,375 = 9,275 mm bzw. 11,35 + 0,375 = 11,725 mm. Die [Stückliste](https://docs.google.com/spreadsheets/d/1bi4XM1knMoRTz975P-abTXNx2L5BT7-KNwVOGFRxrvw/edit) nennt auch Ø 0,68 mm. Einschichtige Wicklung. Der aus dem Lager in die Wickelebene projizierte Punkt liefert die Kreistangente. Zum tatsächlichen Deckdurchlass besteht ein kleiner axialer Versatz. Austritt, untere Öffnung bei Z = 147,6 und Gegenlager bei Z = 152,6 stehen in [Stationen.csv](Stationen.csv).
- **PTFE.** Für Wrist werden Gegenpole und die STEP-Knotenvektoren der Kanalflächen benutzt. Bei A01–A03 endet der verwendete Abschnitt vor der Beschnittkante. Palm und Daumenanschluss nutzen geschätzte Querschnittsmitten der Loft-Kontrollnetze. Die offene Kammer enthält im Export keine Schläuche. Dort wurde die Biegung eines Polygonzugs mit Strafkosten für Wand- und Nachbarabstand minimiert. Der letzte Suchlauf endete ohne Konvergenznachweis. Das gespeicherte Ergebnis ist eine mögliche Verlegung mit dokumentierten Engstellen. Die farbigen Körper zeigen durchgehend die Seilachse, keine massiv ausgefüllten Schläuche.
- **Finger.** Knöchelauslässe und Querbohrungen stammen aus den analytischen Flächen. Zwischenpunkte im Kanal sind anhand von Schnitten und Netzabständen gesetzt. Die Seile zum dritten Glied laufen dorsal über MCP und anschließend beugeseitig über PIP und DIP. Am Daumen führt der IP-Zug auch über CMC und MCP. Der Ansatz am Querloch ersetzt die nicht bekannte Knotenform und Rückschlaufe. Die Spalte Polylinie_0_mm enthält die modellierte Länge einschließlich Anfangswicklung ohne Knotenzuschlag. Keine Zuschnittlänge. Quellen sind [Finger](https://ruka.gitbook.io/instructions/hardware/finger-assembly), [Daumen](https://ruka.gitbook.io/instructions/hardware/thumb-assembly) und [Verbindung zur Basis](https://ruka.gitbook.io/instructions/hardware/attach-wrist-and-motorbase).

## Rechnung und Grenzen

Die vier Langfinger werden jeweils in MCP 0…45°, PIP 0…60° und DIP 0…40° untersucht. Beim Daumen gelten CMC 0…15°, MCP 0…25° und IP 0…30°. Die Zahlen bezeichnen positive Beugung. [cables.py](cables.py) berücksichtigt die Vorzeichen der einzelnen Gelenkachsen. Die Studien beschreiben einen Teilgriff. Die weiteren URDF-Grenzen sind Sollwertgrenzen, für CMC fehlt eine Begrenzung. Sie garantieren keine kollisionsfreie Bewegung.

Ein Abschnitt zwischen zwei Gliedern hat zwei mitbewegte Führungspunkte. Bei Kontakt ergibt sich die Länge aus zwei Tangenten und dem dazwischenliegenden Kreisbogen, abgewickelt mit axialem Versatz. Als Ersatz für die örtlichen Konturen dienen 3,08 mm, beim Daumen-IP 2,15 mm, jeweils zuzüglich Seilradius. Diese Werte wurden aus den Gliedkonturen angenähert und mit den Netzabständen abgeglichen. Nach Abheben und am CMC wird eine Gerade benutzt. Die inneren Führungen jedes Glieds bleiben starr.

- s(q) = Σ [Lⱼ(0) − Lⱼ(qⱼ)]. Positiv bedeutet Aufwickeln. Negative Werte erfordern Abgeben und eine geeignete Neutralstellung. Für ein Gelenk heben sich vorgeschaltete Starrkörperbewegungen heraus. Damit lassen sich die Einzelminima und -maxima im unabhängigen Winkelbereich addieren. Das 0,25°-Raster liefert eine geometrische Hülle. Nicht jede Kombination muss physikalisch erreichbar sein.
- Wirksamer Hebel hⱼ = ∂s/∂qⱼ in mm je Radiant. [Kennlinien](Kennlinien.csv) und [Hebelarme](Hebelarme.csv) enthalten auch die Rückwirkung der vorgelagerten Gelenke. Beispielsweise zieht bei A06 die PIP-Beugung bis 4,50 mm und DIP bis 2,41 mm ein. MCP allein gibt bis 2,71 mm frei. Die Spanne beträgt 9,63 mm. Ein einziger Seilhub legt die Aufteilung auf PIP/DIP nicht fest.
- Originalwinkel in rad = s/r. Bei nutzbarem Stellwinkel α in rad ist der kinematisch kleinste wirksame Radius (s_max − s_min)/α. Für den Nutgrund ist d/2 abzuziehen. Die 180° sind ein Rechenbeispiel. Manche Radien lassen keinen Platz für Nabe oder Anker. Sie sind keine Konstruktionsmaße. Die Neutralstellung muss mindestens −s_min/r vom unteren Ende entfernt liegen.
- Seilkraft F in N = 1000 η M / r bei M in Nm und r in mm. Das ideale Gelenkmoment beträgt F hⱼ/1000 Nm je Zug. Die Tabelle normiert auf 1 Nm und η = 1. Das entspricht am Original 107,82 bzw. 85,29 N/Nm. Kein zugesichertes MG996R-Drehmoment. Reibung, Dehnung, Wärmelast, Wickelaufbau, Biegeradius und Reserve müssen separat berücksichtigt werden.
- Als zweite Auslegungshilfe dient MOTOR_RANGES_RIGHT aus dem [offiziellen Repository](https://github.com/ruka-hand/RUKA/blob/main/ruka_hand/utils/constants.py). Die Rückfallwerte bei fehlender Kalibration ergeben mit 4096 Schritten/Umdrehung nach [XL330](https://emanual.robotis.com/docs/en/dxl/x/xl330-m288/) und [XM430](https://emanual.robotis.com/docs/en/dxl/x/xm430-w350/) einen äquivalenten Weg 2πr·Ticks/4096. Das sind 10,13 bis 20,35 mm. Der große Unterschied zur Studie verlangt vor der Rollenwahl einen Abgleich mit den realen Spann- und Endpositionen. Die Werte sind keine Messung der abgebildeten Hand.

**Bewegungsannahme.** Für den normierten, wieder abfallenden Verlauf u folgt im Griff PIP dem Wert u und DIP dem Wert u². In DIP zuerst folgen PIP dem Wert u² und DIP dem Wert √u. Alle anderen Winkel folgen u. Damit variieren die beiden Beispiele die zeitliche Aufteilung, die Berechnung behandelt alle Winkel unabhängig. [Bewegung.csv](Bewegung.csv) enthält die vollständigen 42 Stellungen mit Einzelhüben und Rollenwinkeln. Die Rückfahrt ist vorgegeben. Federn sind starre importierte Darstellungen und können bei Beugung aus der Kontur ragen. Federkennlinien, Vorspannung, Reibung, Nachgiebigkeit und Objektkontakte fehlen. Physikalisch validierte Bewegungen liegen nicht vor.
