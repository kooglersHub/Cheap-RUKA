# Prüfbericht zur SolidCraft-Seilmechanik

Stand 15.12.2026 · [Modell und Bedienung](Seilmechanik.md) · [Prüfsummen und Messwerte](Modellpruefung.json)

**Freigabestand.** Die Datei eignet sich für geometrische Untersuchungen im angegebenen Teilgriff und zum Bearbeiten der Schnittstellen. Eine kollisionsfreie Gesamtbaugruppe, ein vollständiger physischer Arbeitsbereich und die Auslegung der künftigen MG996R-Rollen sind noch offen.

## Was tatsächlich geprüft wurde

| Gegenstand | Verfahren | Befund |
|---|---|---|
| Bestehende Modelle | test_mechanism.py mit CLI-Solver | Referenz und Mechanik bestanden, einschließlich der vorhandenen Gelenkgrenzen und Rollenstudie |
| Neuaufbau | SolidCraft CLI 0.61.0, Format 88 | 1.161 geschlossene Körper mit positivem Volumen inklusive Anzeigesegmenten und Musterteilen. Warnungen bei der Triangulierung importierter Splineflächen |
| Erneutes Öffnen | test_cables.py, joint.list und Vergleich mit RUKA-Mechanik.sc | 52 identische Importfeatures, 314 ursprüngliche Einbaulagen. 287 starre Verbindungen, 26 Drehgelenke, 11 Schieber. Keine schwebenden Komponenten oder Solver-Konflikte |
| Belegung | Motoren, W, P und Deckdurchlässe auf Eindeutigkeit, Ankerlinks gegen Topologie, Komponenten und Farbcodes gegen gespeichertes Modell | elf unterschiedliche Plätze und Farben. ID 7, Daumenzuordnung und Anschlussdetails bleiben am Aufbau zu bestätigen |
| Studien | 2 × 21 × 37 gespeicherte Stützwerte gegen Python und sechs tatsächliche motion.play-Stellungen | 1.554 Werte geprüft. Schritte 5, 10 und 20 je Studie ohne Antriebsfehler über 0,000001° bzw. mm |
| Mitlaufende Geometrie | inspect.measure für 33 Markierungen pro Stellung, Finger- und Rollenknoten gegen die vom Solver bewegten Originalteile, Schieber gegen Sollhub | größte Abweichung 0,00000262 mm. In Schritt 20 maximale Abweichung der 314 Transformationsmatrizen in beiden Studien null. Das ist numerische Übereinstimmung innerhalb des Modells |
| [Längenbilanz](Laengenbilanz.json) | test_calculation.py für beide Folgen, halben Stellwinkel und verändertes Drehmoment | maximale Drift der dargestellten Polygonlänge 0,0122 mm durch Kreissehnen. Der feste Anteil hebt sich auf |
| Sichtprüfung | erneut geöffnetes SC-Modell in [Front](Seilansicht.png), [Seitenansicht](Seilbeugung.png), [Isometrie](Griff.png) sowie [Schnittstellen](Schnittstellen.png) und [Rollen](Rollenmuster.png) | Wicklungen und Anker zu sehen, bei Überdeckung einzelne Seile isolieren. Starre Federn können an gebeugten Fingern sichtbar hervorstehen |

Die Prüfung der tatsächlichen gespeicherten Posen deckt die Studienfenster einschließlich der maximalen Beugungen ab. Bei Einzelbewegungen außerhalb dieser Studien bleibt die native Seilgeometrie auf dem zuletzt eingestellten Studienwert. SolidCraft steuert die Schieber, Drehgelenke und Parameter. Für einen gekoppelten Seil-, Feder- und Reibkontakt mit wanderndem Angriffspunkt war im geprüften CLI-Umfang keine native Lösung verfügbar. Python liefert die Längen und Stützpunkte, die Datei speichert die Bewegungen und darstellenden Körper selbst.

## Kollisionen

Ausgewählte Strukturkörper, keine flächendeckende Kollisionsprüfung sämtlicher Verbindungselemente. Die Studien stoppen nicht automatisch an diesen Treffern. Beide Kollisionspläne liefen ohne Zeitabbruch. Die Begriffe Tiefe und Volumen beziehen sich auf die SolidCraft-Ausgabe.

- **Hand** · [Protokoll](Kollisionen.json). Pro Studie 20 Körper, 190 Paare und Schritte 0, 5, 10, 15, 20. Palm und Backhand gegen Tophand Index/Middle liefern rund 0,028 und 0,031 mm in allen Stichproben. Die Schnittvolumenberechnung scheitert dort. In Null- und Rückkehrstellung zusätzlich Daumen J1 gegen Anschluss 1,023 mm bzw. 27,43 mm³ und J1 gegen J2 0,034 mm bzw. 0,028 mm³. Für die Beugestellungen keine weiteren Paare in dieser Gruppe.
- **Rollen und XM** · 18 Körper und 153 Paare bei 0, 10, 20. Motor Panel 1 gegen XM430:2 rund 0,261 mm bzw. 51,19 mm³. Jeweils Part 1 gegen XM430 rund 0,050 mm bzw. 8,52 mm³. Alle bereits in der Ausgangslage vorhanden.
- **XL mit Abdeckungen** · [Protokoll](XL-Kollisionen.json). 46 Körper, 1.035 Paare bei 0, 10, 20. 40 gemeldete Paare. Achtmal Mittelgehäuse gegen Motorplatte um 0,208 mm. Je acht Treffer innerhalb der vereinfachten Motoren zwischen Rückteil und Mitte, Front und Mitte sowie Front und Horn. Zusätzlich achtmal Mitte gegen Horn nur bei Schritt 10 um 0,009 bis 0,013 mm. Bei 24 Paaren fehlt ein belastbares Schnittvolumen. Diese Befunde der importierten Dummys erlauben keine Aussage über reale Presspassungen.

Hand und XM sowie die Parameterstudie wurden vor der letzten Korrektur des inneren A10-Seilwegs geprüft. Es änderten sich ausschließlich zwei Anzeigesegmente des Seils. Die in diesen Prüfungen betrachteten Bauteile und Gelenkverläufe blieben gleich. Am zuletzt gespeicherten Stand wurden die Seilabstände, XL-Gruppe, Wiederöffnung, Studien, Einbaulagen und Ansichten geprüft.

## Kanal- und Schlauchprüfung

[Kanalpruefung.json](Kanalpruefung.json) protokolliert minimale **Achsabstände**, die Koordinaten der jeweils engsten Stelle und den Bewegungszustand. Die Seilachse wurde entlang jedes Abschnitts mit höchstens 0,15 mm Schrittweite gegen Dreiecksflächen geprüft. Für Abstände zwischen Seilen gelten 0,18 mm und zwischen freien PTFE-Verläufen 0,2 mm. Je Zug 20 verschiedene Posen beider Studien, identische Rückfahrt ausgelassen.

| Stichprobe | kleinster Abstand | Einordnung |
|---|---:|---|
| Fester Weg ab Tangente gegen Platten, Wrist, Palm, Backhand, Knöchel und Daumenansatz | 0,553 mm | Seilradius 0,375 mm. Die Wicklung, Einfädelung durch die Rolle und Knoten sind ausgenommen |
| Beweglicher Weg gegen Anschluss und beteiligte eigene Glieder | 0,388 mm | Nur ca. 0,013 mm Reserve. Unterhalb der nominellen Netzauflösung von 0,02 mm |
| Seilachse zu anderer Seilachse | 0,789 mm | A01/A03. A10/A11 nach Korrektur 0,911 mm |
| Freie Schlauchachse zur nächsten Schlauchachse | 4,04 mm | Sehr geringe rechnerische Reserve gegenüber Ø 4 mm |
| Freie Schlauchachse zur Wand | 1,720 mm | Mindestmaß 2 mm in der Stichprobe bei A02, A04, A09 und A10 unterschritten. A10 fehlen lokal rund 0,28 mm |

Der Befund beruht auf kürzesten Oberflächenabständen. Er ist kein durchgehender Volumen-, Biegeradius- oder Toleranznachweis. Die engeren Seilaustritte sind Anschläge für das 2/4-mm-PTFE. Eine vollständige 4-mm-Hülle in sämtlichen gekrümmten Einführungen bleibt offen. Der aus der Baseline bekannte doppelte Wrist-Import ist berücksichtigt. Für Daumen J1 scheitert der strikte Austauschmesher an Face 30. Das ursprüngliche URDF-STL desselben Teils ersetzt dort das SolidCraft-Prüfnetz. Die CAD-Geometrie blieb unverändert. Aus den Abständen folgt keine Freigabe zur Fertigung.

## Parametrik

Die Komponente **V1 Schnittstellen** enthält sieben native Referenzkörper. Zwei YZ-Profile mit je vier Fenstern wurden vom Skizzensolver mit null Freiheitsgraden gelöst. Extrusionen, Taschen, Zylinder, Bohrungen und Torusschnitte bilden die funktionalen Bereiche nach. Die drei XM-Rollen sind am Original als drehbare Part-1-Importe geführt. Die nativen Rollenmuster liegen bei A01 und A09. Die Muster werden separat bearbeitet, sie ersetzen die importierten Teile in der Bewegung nicht automatisch.

| Körper | Auswahl der Maße | Volumen nativ / Original in mm³ |
|---|---|---:|
| Motorplatten 1 und 2 | XL_B, XL_H, XL_D, Seiten-, Boden- und Frontanschlüsse | je 38.563 / 39.796 |
| Daumenplatte | XM_B, Ausschnitte, Bolzen- und Senkbohrungen | 23.405 / 23.389 |
| Deck mit elf Durchlässen | Deck_T, Sitz_D, Schlitz, Handgelenk- und Plattenanschlüsse | 57.159 / 56.588 |
| Boden | Boden_T, Laschen und Gegenbohrungen | 29.479 / 29.518 |
| XL- und XM-Rolle | XL_R, XM_R, XL_LK, XM_LK, Anker_D | 932 / 948 und 1.378 / 1.408 |

[Parameterpruefung.json](Parameterpruefung.json) enthält zwei Varianten mit jeweils sechs geänderten Maßen. Alle sieben Volumina änderten sich wie erwartet, alle Körper blieben geschlossen. Vereinfachte Freistellungen, Ecken, Rundungen und die angenäherte torische XM-Nut erklären, warum die Muster nicht als formgleiche Ersatzteile freigegeben sind. Die Frontabdeckung bleibt importiert. Änderungen an den Mustern ändern weder die Referenzachsen noch die Vorberechnung der Studien. AnzeigeD steuert nur die Darstellung.

## Reproduktion

Im Verzeichnis solidcraft-ruka mit Python 3.12, NumPy, SciPy und solidcraft-cli im PATH. Für die Netzprüfung außerdem libigl, trimesh und das originale URDF-STL installieren bzw. bereitstellen. Die Geometriedaten unter freecad-ruka werden ausschließlich gelesen. Für die vorliegende Erweiterung wird kein FreeCAD-Prozess benötigt.

```powershell
py test_mechanism.py
py test_cables.py
py test_calculation.py
py test_parameters.py
py antrieb.py --winkel 180 --moment 1 --eta 1
py overview.py
py views.py
solidcraft-cli run Kollisionsplan.json --in RUKA-Seilmechanik.sc --results --json-out Kollisionen.json
solidcraft-cli run XL-Pruefplan.json --in RUKA-Seilmechanik.sc --results --json-out XL-Kollisionen.json
py -c "from clearance import snapshots; snapshots()"
py clearance.py
```

Die Rechenbefehle aktualisieren Tabellen, Prüfprotokolle und Ansichten. Andere Stellwinkel ändern die Berechnung in Antriebe.csv. Die Dokumentation zeigt das 180°-Beispiel. Die SolidCraft-Studien verwenden stets die beiden ursprünglichen Rollenradien.

**Neuaufbau nur bei Bedarf.** Mit den lokal vorhandenen, nicht mitversionierten, in mechanik.json genannten Einzel-STEP-Dateien im Projektstamm erzeugt `py routing.py` die Kanaldatei erneut. Der Extraktor verifiziert die für die Spline- und Kreisauswertung gelesenen STEP-Daten anhand ihres SHA-256 nach dem Header. Die aufbereiteten Dateien kanaele.json und freilauf.json liegen bereits bei. `py solidcables.py` erzeugt die SC-Erweiterung daraus neu und überschreibt RUKA-Seilmechanik.sc. Vorher eigene Änderungen sichern. Die CLI erstellt Achsen, Verbindungen und Studien. Das Skript ergänzt die nativen Features im Format 88 und lässt sie vom SolidCraft-Kernel neu auswerten. Nach Änderungen des Modellformats die Struktur und alle Tests erneut prüfen.
