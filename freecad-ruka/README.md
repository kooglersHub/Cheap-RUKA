# RUKA V1 in FreeCAD

Die Datei `RUKA-V1.FCStd` enthält die Baugruppe XM430 + XL330 für FreeCAD 1.1. Die Baugruppe besteht aus wiederverwendbaren STEP-Volumenkörpern in einer internen Bibliothek, verknüpften Instanzen, starren Teilbaugruppen und Gelenken des FreeCAD-Arbeitsbereichs Assembly. Die Datei enthält ihre Geometrie und lässt sich ohne die Quelldateien öffnen.

## Aufbau reproduzieren

Unter Windows mit der zu FreeCAD 1.1 gehörenden Python-Installation aus dem Quellordner aufrufen. Bei einer abweichenden Installation den Pfad zur mitgelieferten `python.exe` anpassen.

```powershell
& 'C:/Program Files/FreeCAD 1.1/bin/python.exe' -u ./freecad-ruka/build.py
```

Die gespeicherte Baugruppe lässt sich unabhängig wieder einlesen. Das Prüfsystem erzwingt eine Neuberechnung und kontrolliert die internen Volumenkörper, Instanzlagen, alle 52 Gelenkreferenzen, die gespeicherten Winkelgrenzen und die Beweglichkeit aller 26 Drehgelenke im nativen Solver.

```powershell
& 'C:/Program Files/FreeCAD 1.1/bin/python.exe' -u ./freecad-ruka/verify_saved.py
```

Die Quellen bleiben im bestehenden Verzeichnisbaum. Erwartet werden die Baugruppen-STEP und die einzelnen STEP-Dateien im Projektordner, das URDF samt STL-Dateien unter `Full assembly parts` und die 49 Part Studios unter `RUKA-FeatureScript`. Der Aufbau schreibt seine Ergebnisse unter `freecad-ruka`. `featurescript.py` kann die FeatureScript-Auswertung separat regenerieren. Die eigenständigen MG996-Modelle im Ordner `MG999` gehören laut URDF und Baugruppen-STEP zu keiner Komponenteninstanz dieser Variante.

## Bezugssystem und Quellenabgleich

Die Baugruppen-STEP liefert 194 geometrische Instanzen. Die 314 visuellen URDF-Instanzen lassen sich mit Einzel-STEP-Volumenkörpern aufbauen. Für die 194 zugeordneten Instanzen gilt die STEP-Pose. Weitere 120 Instanzen erhalten ihre Pose aus der URDF-Kette. Die Zuordnung nutzt Geometrie, lokale Hüllboxen und Weltlagen. STL-Referenzen dienen der Kontrolle des lokalen Koordinatensystems und der Geometrievarianten. In der Baumansicht zeigt die Eigenschaft `PoseSource` die Herkunft jeder Instanz. `OriginalAssemblyPath` enthält den ursprünglichen Pfad der STEP-Instanz.

Die 297 festen URDF-Verbindungen sind in den starren Teilbaugruppen und in `mechanik.json` abgebildet. Acht im URDF fest exportierte Motorhorn-Verbindungen wurden für die Bewegungsprüfung als geometrische Abtriebsachsen eingerichtet. Motorhorn und zugehörige Seilrolle bleiben dabei starr verbunden. Die 15 beweglichen URDF-Gelenke verwenden die jeweiligen Eltern-Kind-Frames, gerichteten Drehachsen und Winkelgrenzen. Als Nullstellung dient die Exportpose. Die einzelnen dynamischen Teile können im Arbeitsbereich Assembly bewegt werden.

`pose.py` setzt reproduzierbare Winkel im Modell. Dazu die FCStd-Referenzpose öffnen und in der FreeCAD-Python-Konsole den Ordner `freecad-ruka` zu `sys.path` hinzufügen. Danach `from pose import PoseController` und `controller = PoseController(App.ActiveDocument)` ausführen. `controller.set_angles({"Joint_revolute_1": 10.0})` setzt das Beispielgelenk auf 10°. `controller.set_angles({})` stellt die Nullstellung wieder her. Der Controller prüft die gespeicherten Grenzen vor jeder Änderung.

## Motoren und Seilmechanik

- **Acht XL330-Abtriebe.** Die native Drehachse folgt jeweils der zentralen Hornbohrung. Die Zuordnung von Motorgehäuse, Horn und Seilrolle stammt aus dem URDF. Die koaxiale Nut und die Einbaulagen sind in `mechanik.json` je Abtrieb dokumentiert. Die Seilrolle misst nominal 20 × 6 × 20 mm im eigenen STEP-Koordinatensystem. Die toroidale Nut hat einen geometrischen Grundradius von rund 8,9 mm. Für den effektiven Wickelradius sind Seildurchmesser, Lage unter Last und Wickelaufbau erforderlich.
- **Drei XM430-Abtriebe.** Die Motorpositionen stammen aus STEP. Der Abtrieb ist über die konzentrische zentrale Bohrung lokalisiert. Pro Abtrieb bewegt sich ein geometrisches Datum. Jeder Motor liegt als einzelnes Volumen vor, einschließlich Gehäusebereich und Abtriebsdetail. Die B-Rep-Geometrie bleibt erhalten.
- **Seilführungen und Anlenkpunkte.** `mechanik.json` enthält die lokalen Zylinder-, Kegel- und Torusflächen aller verwendeten Teile samt Achsen, Radien und Flächenmittelpunkten. Die Instanzmatrix transformiert diese Daten ins Baugruppenkoordinatensystem. Zusätzlich stehen die räumlichen Mittelpunkte der modellierten Ösen der Zugfedern zur Verfügung. Die Daten belegen Einbau- und Anschlussgeometrie. Die endgültige Zuordnung einer Bohrung oder Öse zu einem bestimmten Seil bleibt offen.
- **Befestigungen und mechanische Schnittstellen.** Die feste URDF-Verbindungsliste dokumentiert, welche Teile aneinander positioniert sind. Flächen der Schraub-, Stift-, Motor- und Adaptergeometrie sind über Bauteilschlüssel und lokale Koordinaten auffindbar. Die Stückliste nennt Mengen, Exportbezeichnungen, vorhandene Artikelnummern und drei lokale Außenmaße. Außenmaße beschreiben die gesamte B-Rep-Geometrie einschließlich Schraubenkopf und entsprechen nur dort einem Gewindenennmaß, wo der Quellname dieses ausdrücklich nennt.
- **Kopplungen und Bewegungsgrenzen.** An jedem Langfinger teilen sich PIP und DIP ein Seil für die Beugung. Ein zweites Seil betätigt das MCP-Gelenk. Beim Daumen hat jedes der drei Gelenke einen eigenen Antrieb. Die native Baugruppe enthält diese Zuordnung als Gelenkeigenschaft. Federkraft öffnet die Finger. Weil URDF kein Übertragungsgesetz enthält und die Konstruktion unteraktuiert ist, bleiben die nativen Drehgelenke für die unabhängige Geometrieprüfung frei. [RUKA-Publikation](https://arxiv.org/html/2504.13165v1#S3.SS2)
- **Dokumentierter Seilverlauf.** Die elf Leitungswege sind in `mechanik.json` mit Gelenken, Befestigungssegmenten, Führungsstationen und Software-IDs dokumentiert. Die vier Langfinger werden an Segment 1 beziehungsweise Segment 3 verankert. Am Daumen laufen drei Seile zu den drei Segmenten, das proximale Seil hängt mit einer Schlaufe an einer Schraube. Die Anleitungen zeigen PTFE-Führungen und die Weiterführung zur Deckplatte und in die Motorrollen. Exakte räumliche Seilkurven, die Zuordnung der physischen Motorpositionen zu den Software-IDs, Wickelsinn, Vorspannung, Seilhübe, Motorgrenzen und numerische Kopplungsgesetze lassen sich daraus nicht bestimmen. [Finger](https://ruka.gitbook.io/instructions/hardware/finger-assembly) · [Daumen](https://ruka.gitbook.io/instructions/hardware/thumb-assembly) · [PTFE-Führungsplan](https://ruka.gitbook.io/instructions/hardware/ptfe-tubes) · [Motorbasis](https://ruka.gitbook.io/instructions/hardware/attach-wrist-and-motorbase) · [Rollen](https://ruka.gitbook.io/instructions/hardware/mount-pulleys)
- **Übersetzungen und Hardware außerhalb des CAD-Exports.** Horn und kleine Seilrolle sitzen auf derselben Achse und haben eine Winkelübersetzung von 1:1. Die Herstellerwerte 288,4:1 beziehungsweise 212,6:1 gelten für die in der Veröffentlichung genannten XL330-M288-T und XM430-W210-T. Sie beschreiben die internen Servogetriebe. Die exakten Servountervarianten sind in den STEP-Namen nicht angegeben. Die drei großen Abtriebsrollen laut Anleitung sowie Zugschnüre und PTFE-Führungen fehlen als eigene CAD-Instanzen. Sie sind im JSON mit Quellen dokumentiert. [XL330-M288-T](https://emanual.robotis.com/docs/en/dxl/x/xl330-m288/) · [XM430-W210](https://emanual.robotis.com/docs/en/dxl/x/xm430-w210/) · [Rollenmontage](https://ruka.gitbook.io/instructions/hardware/mount-pulleys)

## FeatureScript-Parameter

`featurescript-parameter.json` erschließt jedes bereitgestellte Studio über Dateiname, Zeilennummer, Feature-ID und Feature-Name. Der Export enthält Variablenzuweisungen, Sketch-Bemaßungen, Feature-Ausdrücke und Abhängigkeiten. Ein Zahlenfeld ist nur bei einem direkten numerischen Literal gesetzt. Gemessene Variablen und Referenzausdrücke behalten ihre Quelle und ihren Ausdruck.

- Die Motorbasis `RUKA Motorbase W- Swappable Thumb Motors.fs` enthält `pulley_string_offset = 1.5 mm` als zugewiesenen Konstruktionsparameter. `XL330 Motorbase.fs` enthält einen eigenen Parameter gleichen Namens. Die Werte sind als Studio-Parameter dokumentiert.
- `Palm.fs` berechnet `knuckle_pulley_offset` als Messvariable und verwendet sie in versetzten Skizzierebenen. Der exportierte Platzhalter enthält keinen Zahlenwert für das Messergebnis.
- Für jeden Langfinger beschreibt `Palm.fs` zwei PTFE-Loft-Führungen mit Anschlägen. Die Anschlagskizzen enthalten Durchmesser von 3 mm. Der variable Führungsdurchmesser referenziert `#ptfe_tube_hole`. Für diese Skizzen werden Kreis-IDs, Bezugsausdrücke und exportierte Startwerte der Skizzenberechnung ausgegeben. Die Startwerte liegen im jeweiligen Skizzenbezugssystem.
- Die Finger- und Daumenstudios enthalten konstruktive Dübelloch-, Aktuatoranschluss- und Rollenfeatures. `#string_hole` erscheint als Lookup, wo der Wert aus dem Konfigurationskontext stammt. Solche Verweise sind im Inventar explizit aufgeführt.
- Die vorhandenen Geometrien wurden als B-Rep übernommen. Die Parameterliste gibt die Konstruktionsdaten für spätere Überarbeitung wieder. Die Gelenkrahmen und Winkelgrenzen sind im FreeCAD-Modell bearbeitbare Assembly-Eigenschaften.

## Dateien

| Datei | Inhalt |
|---|---|
| `RUKA-V1.FCStd` | Native und eigenständige FreeCAD-Baugruppe |
| `build.py`, `sources.py`, `mechanics.py`, `featurescript.py`, `tendons.py`, `validate.py`, `verify_saved.py`, `pose.py`, `presentation.py` | Aufbau, Analyse, Validierung und Gelenksteuerung über die FreeCAD-Python-API |
| `mechanik.json` | Instanzen, Gelenke, Abtriebsachsen, statische Verbindungen und Schnittstellen |
| `featurescript-parameter.json` | Parameterauswertung sämtlicher Studio-Exporte |
| `stueckliste.csv` | Identische Komponenten, Varianten, Verbindungselemente, Mengen und lokale Außenmaße |
| `VALIDIERUNG.md`, `validierungsdaten.json` | Ergebnisse und detaillierte Prüfwerte |
