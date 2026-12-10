# Motor Panel 1 – Right für MG996R

Die FreeCAD-Datei enthält die bearbeitete RUKA-Motorplatte und vier Instanzen des vorhandenen Modells `MG999/mg996R_v2.step`. Die Originalplatte und der Materialabtrag sind im Modellbaum hinterlegt. Die benachbarten Teile und die Seilrollen sind ausblendbare Prüfreferenzen. Das STL enthält die einzelne bearbeitete Platte im Koordinatensystem der RUKA-Baugruppe.

## Einbaulage

Die Abtriebsachsen bleiben parallel zu den ursprünglichen Achsen. Die obere Reihe ist um 180° um die Abtriebsachsen gedreht. Die bestehende Verteilung auf zwei Reihen bleibt erhalten. Die ursprünglichen Einbaupositionen führten zu Überschneidungen zwischen den MG996R-Gehäusen sowie mit der Deckplatte, der Bodenplatte oder benachbarten Antrieben. Die zurückgesetzten Bereiche um die ursprünglichen Anschlussbohrungen bleiben erhalten. Die Platte hat integrierte Auflagen für die größeren Servolaschen und bleibt ein einziger Volumenkörper.

| Antrieb | ΔY der Achse | ΔZ der Achse | Wickelebene nach außen |
| --- | ---: | ---: | ---: |
| A01 | −1,31 mm | −7,69 mm | 17,20 mm |
| A02 | −0,51 mm | −13,69 mm | 34,20 mm |
| A03 | −13,56 mm | −13,69 mm | 31,70 mm |
| A04 | +11,69 mm | −9,19 mm | 17,20 mm |

Die Hüllmaße der Platte in Baugruppenkoordinaten X × Y × Z betragen vorher 17,50 × 55,00 × 99,60 mm und nachher 46,50 × 80,55 × 109,30 mm. Die Wickelebenen beziehen sich auf die geometrisch versetzten alten Rollen als Referenz.

## Lokale CAD-Prüfungen

### Gehäusekollisionen und Anschlussbohrungen

Die eingesetzten MG996R einschließlich der modellierten Kabelenden haben keine Volumenüberschneidungen untereinander, mit der bearbeiteten Platte oder mit der geprüften Nachbargeometrie der Motorbasis. Der Materialvergleich in den ursprünglichen Anschlussbohrungen der Deckplatte, Bodenplatte und seitlichen Anschlüsse ergibt keinen Abtrag in den geprüften Bohrungszonen.

### Schraubenzugang

Die Platte hat 16 Kernbohrungen Ø 2,05 mm für nachzuschneidende M2,5-Gewinde. In der CAD-Prüfung wurde der Werkzeugweg für alle Schrauben entsprechend der Montagereihenfolge geprüft. Die ursprünglichen Schrauben der Motorbasis werden vor den Servos eingesetzt.

### Montageweg

A01 und A04 von der Abtriebsseite entlang der Achsen einsetzen und verschrauben. Danach A02 und A03 auf demselben Weg einsetzen und verschrauben. Die in dieser Reihenfolge geprüften Einschubwege sind im CAD frei. Der kleinste gemessene Abstand zu bereits montierten Komponenten oder benachbarten Teilen beträgt rund 0,25 mm. Eine physische Montageprüfung steht aus.

### Spulenfreiraum

Für die vorhandenen Rollen mit einem Drehumschlag von Ø 20 × 6 mm bleiben mindestens 4,92 mm zur bearbeiteten Platte und 0,40 mm zum jeweiligen Servogehäuse. Die alte XL330-Nabe überschneidet sich mit der MG996R-Welle. Die Rollen im FreeCAD-Dokument und im Bild dienen daher als Freiraumreferenz. Die mechanische Kopplung der Rollen und die Seilführung bei den geänderten Wickelebenen sind offen.
