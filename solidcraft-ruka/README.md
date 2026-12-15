# RUKA XM430 + XL330 in SolidCraft

**Aktueller Stand mit elf Seilzügen** – [RUKA-Seilmechanik.sc](RUKA-Seilmechanik.sc) öffnen und die Studie **Griff** oder **DIP zuerst** wählen. [Seilplan](Seilplan.svg) · [Antriebstabelle](Antriebe.csv) · [Bedienung, Zuordnung und Berechnung](Seilmechanik.md) · [Prüfbericht und Reproduktion](Pruefbericht.md). Die freiliegenden Schlauchabschnitte sind angenähert. Der Prüfbericht nennt die offenen Engstellen und Kollisionen.

Für die ursprüngliche bewegliche Hand [RUKA-Mechanik.sc](RUKA-Mechanik.sc) öffnen. [Beugung](Beugung.png) und [Seitenansicht](Seite.png) zeigen Schritt 10. Die [Rückansicht](Rueckseite.png) zeigt die Grundstellung.

## Starre Ausgangsdatei

[RUKA-XM430-XL330.sc](RUKA-XM430-XL330.sc) direkt in SolidCraft öffnen. Die Datei enthält die STEP-Geometrien und benötigt keine externen Verknüpfungen. [Frontansicht](Front.png) und [Isometrie](Iso.png) zeigen das wieder geöffnete Modell.

Die 52 Komponenten haben 314 fixierte Vorkommen. 194 Einbaulagen stammen aus der Onshape-Baugruppen-STEP, 120 aus der URDF. Die Zuordnung folgt dem geprüften Stand in [mechanik.json](../freecad-ruka/mechanik.json). Die Baugruppe enthält keine beweglichen Gelenke, Seilkopplungen oder parametrischen Onshape-Featurebäume.

## Prüfung und Neuaufbau

Python 3.12 mit NumPy und SciPy sowie solidcraft-cli im PATH verwenden. Im Verzeichnis solidcraft-ruka prüft `python test_model.py` die gespeicherte Datei auf 314 geschlossene Körper mit positivem Volumen, Komponenten und alle Einbaulagen.

Für `python build.py` werden zusätzlich die in mechanik.json genannten Onshape-Einzel-STEP-Dateien im Projektstamm und FreeCAD 1.1 benötigt. FREECAD_PYTHON kann den Pfad zum mitgelieferten Python-Interpreter überschreiben. Der Aufbau prüft die STEP-Daten per SHA-256 und ersetzt die SC-Datei. Drei Teile werden wegen Problemen mit beschnittenen Flächen über FreeCAD erneut als STEP geschrieben. Der Kinova-Adapter verwendet den cadmpeg-Importer. Die Vorkommen werden im SolidCraft-JSON-Format 88 ergänzt.

## Grenzen des Vergleichs

SolidCraft meldet beim Rendern einzelner Splineflächen Warnungen zur Triangulierung. Die Volumina der 52 Geometrien weichen von den zugeordneten Onshape-STL-Netzen um maximal 0,65 % ab. Die direkte Volumenberechnung aus STEP in FreeCAD liefert teils abweichende Werte, insbesondere bei 92000A013 mit 8,91 mm³ gegenüber 30,08 mm³ in SolidCraft und 29,96 mm³ im STL. Eine exakte Übereinstimmung aller Flächen ist damit nicht belegt.
## Bewegliche SolidCraft-Dateien

[RUKA-Referenz.sc](RUKA-Referenz.sc) bildet die 297 festen URDF-Verbindungen und 15 Drehgelenke nach. Zwei Körper gehören zum gleichen URDF-Link und erhalten zusätzlich eine feste Verbindung. Die Grundplatte ist fixiert. Alle elf Motorachsen sind als Gelenkursprünge hinterlegt.

[RUKA-Mechanik.sc](RUKA-Mechanik.sc) ersetzt acht feste Hornverbindungen durch drehbare XL330-Abtriebe. Drei XM430 sind je ein einzelner Importkörper. Ihre Abtriebe bleiben als Referenzachsen erhalten. A01 bis A11 bezeichnen Einbauplätze und sind unabhängig von der Software-ID.

### Bedienung

Die Bewegungsstudie **Fingerbeugung** zeigt in Schritt 10 die gebeugte Hand und kehrt in Schritt 20 zur Ausgangslage zurück. Die Studien **ID 01** bis **ID 11** bewegen jeweils den zugeordneten Fingerabschnitt. **Rollen einzeln** in der Mechanikversion dreht nacheinander jede XL330-Rolle um 30° und zurück. Zum unabhängigen Verstellen das benannte Drehgelenk auswählen. 14 Winkelbereiche stammen aus der URDF. Die Daumenbasis CMC ist kontinuierlich.

| Kanal | Bewegung |
|---|---|
| 01, 02, 03 | Daumen CMC, MCP, IP gemäß lokaler Zuordnung |
| 04, 05 | Zeigefinger PIP/DIP, MCP |
| 06, 07 | Mittelfinger PIP/DIP, MCP |
| 08, 09 | Ringfinger MCP, PIP/DIP |
| 10, 11 | Kleiner Finger MCP, PIP/DIP |

Die [Kanalbelegung](https://github.com/ruka-hand/RUKA/blob/fe4f60805e7415bbeda8e7d49ef6fc094d653c41/ruka_hand/utils/constants.py) und [Motorgruppen](https://github.com/ruka-hand/RUKA/blob/fe4f60805e7415bbeda8e7d49ef6fc094d653c41/ruka_hand/control/hand.py) beschreiben die Steuerung. Die Studien verwenden gewählte Beispielwinkel. PIP und DIP werden darin gleichzeitig angesteuert. Es gibt keine kalibrierte Übersetzung, keine Verformung der Federn und keine Seilsimulation. Die Solverprüfung belegt keine Kollisionsfreiheit.

### Abgleich mit Onshape

Das Onshape-Dokument RUKA Robot Hand – Kopie, Main, enthält in der Hauptbaugruppe Motorbasis und Hand mit einer festen Verbindung. Die Hand enthält fünf Grundgelenke. Unter Thumb Assembly meldet Onshape bei Fastened 13 nicht auflösbare Verknüpfungsverbindungen. Die SolidCraft-Dateien verwenden die exportierten Einbaulagen und die URDF-Verbindungen in einer flachen Struktur. Die ursprünglichen Mate-Referenzen und die Ordnerhierarchie sind nicht vollständig rekonstruiert.

Alle 30 Maße aus VarStudio_hand stehen in beiden Dateien als Benutzerparameter. Sie dienen als Referenzwerte. Die STEP-Körper ändern sich bei einer Parameteränderung nicht automatisch. Die 49 lokalen Part Studios sind im [FeatureScript-Verzeichnis der Parameter und Features](../freecad-ruka/featurescript-parameter.json) erfasst. Der Ausdruck mit n1point5 in Palm.fs ist im Variablenstudio nicht definiert. Für diese Variable wurde kein Wert angenommen.

### Neuaufbau und Test

Mit der starren Datei im selben Ordner erzeugt `python mechanism.py` beide beweglichen Versionen. `python test_mechanism.py` öffnet beide Dateien mit SolidCraft, prüft die Gelenkstruktur und die Endwerte der 14 begrenzten Fingerachsen, fährt CMC auf ±10°, spielt die Gesamtbewegung sowie in der Mechanikversion die Rollenstudie und prüft die Rückkehr aller 314 Einbaulagen. Die Tests schreiben in cache.
