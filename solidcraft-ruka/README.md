# RUKA XM430 + XL330 in SolidCraft

[RUKA-XM430-XL330.sc](RUKA-XM430-XL330.sc) direkt in SolidCraft öffnen. Die Datei enthält die STEP-Geometrien und benötigt keine externen Verknüpfungen. [Frontansicht](Front.png) und [Isometrie](Iso.png) zeigen das wieder geöffnete Modell.

Die 52 Komponenten haben 314 fixierte Vorkommen. 194 Einbaulagen stammen aus der Onshape-Baugruppen-STEP, 120 aus der URDF. Die Zuordnung folgt dem geprüften Stand in [mechanik.json](../freecad-ruka/mechanik.json). Die Baugruppe enthält keine beweglichen Gelenke, Seilkopplungen oder parametrischen Onshape-Featurebäume.

## Prüfung und Neuaufbau

Python 3.12 mit NumPy und SciPy sowie solidcraft-cli im PATH verwenden. Im Verzeichnis solidcraft-ruka prüft `python test_model.py` die gespeicherte Datei auf 314 geschlossene Körper mit positivem Volumen, Komponenten und alle Einbaulagen.

Für `python build.py` werden zusätzlich die in mechanik.json genannten Onshape-Einzel-STEP-Dateien im Projektstamm und FreeCAD 1.1 benötigt. FREECAD_PYTHON kann den Pfad zum mitgelieferten Python-Interpreter überschreiben. Der Aufbau prüft die STEP-Daten per SHA-256 und ersetzt die SC-Datei. Drei Teile werden wegen Problemen mit beschnittenen Flächen über FreeCAD erneut als STEP geschrieben. Der Kinova-Adapter verwendet den cadmpeg-Importer. Die Vorkommen werden im SolidCraft-JSON-Format 88 ergänzt.

## Grenzen des Vergleichs

SolidCraft meldet beim Rendern einzelner Splineflächen Warnungen zur Triangulierung. Die Volumina der 52 Geometrien weichen von den zugeordneten Onshape-STL-Netzen um maximal 0,65 % ab. Die direkte Volumenberechnung aus STEP in FreeCAD liefert teils abweichende Werte, insbesondere bei 92000A013 mit 8,91 mm³ gegenüber 30,08 mm³ in SolidCraft und 29,96 mm³ im STL. Eine exakte Übereinstimmung aller Flächen ist damit nicht belegt.
