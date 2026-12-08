# FotoDuplimat

Ein eigenes Werkzeug zum Finden doppelter und aehnlicher Fotos per
perceptual hashing - inspiriert von VisiPics, aber mit zusaetzlicher
Metadaten-Verwaltung (Personen/Orte je Foto) fuer die Zusammenfuehrung
grosser, ueber Jahre gewachsener Familienarchive.

Website: https://www.undabtanzbar.de/software/ - GitHub: https://github.com/yakobo1970

## Download

Fertiger Windows-Installer (kein separates Python noetig):
[**Neueste Version herunterladen**](https://github.com/Yakobo1970/FotoDuplimat/releases/latest)

Installiert pro Benutzer (keine Admin-Rechte noetig) nach
`%LOCALAPPDATA%\Programs\FotoDuplimat`.

**Hinweis zu Virenscannern:** Die EXE ist mit PyInstaller gebaut und (noch)
nicht code-signiert. Solche Programme loesen bei einzelnen Scannern (z. B.
Avira) gelegentlich einen Fehlalarm aus. Der komplette Quellcode liegt in
diesem Repository, der Installer laesst sich mit den Anleitungen unten selbst
nachbauen. Bei einem Fehlalarm bitte das betroffene Programm beim jeweiligen
Hersteller als Fehlalarm melden und in der Quarantaene wiederherstellen.

## Entstehung

Dieses Projekt ist in enger Zusammenarbeit mit **Claude (Anthropic)**
entstanden - von der ersten Zeile Code bis zur laufenden Weiterentwicklung
anhand eines echten, rund 59.000 Dateien umfassenden Fotoarchivs. Das
zweite Werkzeug einer kleinen Foto-Werkzeug-Serie, nach FotoRepomat.

## Funktionen

### Suche

- Perceptual Hashing (phash, inkl. Rotationserkennung) ueber
  `ProcessPoolExecutor`, parallelisiert auf mehrere CPU-Kerne
- Fuenfstufiger Aehnlichkeits-Regler (angelehnt an VisiPics), von
  "Bestaetigt aehnlich" bis "Ueberrasch mich"
- Fortsetzbar: ein gestoppter/unterbrochener Scan macht beim naechsten
  Start dort weiter, wo er aufgehoert hat - Fortschritt, verstrichene
  Zeit und ETA beziehen sich auf den gesamten Bestand, nicht nur den
  aktuellen Lauf
- Live-Vorschau des gerade untersuchten Bilds waehrend des Scans

### Trefferliste & Markieren

- Gruppenweise Uebersicht mit Sortierung nach Anzahl, Groesse oder Ordner
- Markierungen gelten gruppenuebergreifend: mehrere Gruppen durchgehen,
  markieren, und erst am Ende gesammelt loeschen/umbenennen/verschieben
- Klick in die "M"-Spalte einer Zeile markiert/entmarkiert eine komplette
  Gruppe auf einmal
- Ganze Ordner ueber ein einzelnes Bild heraus de-/markieren (z.B. um
  anschliessend gemeinsam Personen/Orte einzutragen)
- Bereits bearbeitete bzw. komplett markierte (loeschungsgefaehrdete)
  Gruppen werden farblich hervorgehoben

### Metadaten (Personen & Orte)

- Aufnahmedatum, Personen und Orte direkt am Bild bearbeiten - einfache
  Namenslisten ohne Gesichtsrahmen/Koordinaten (XMP-iptcExt
  PersonInImage/LocationShownSublocation)
- Gemeinsames Bearbeiten mehrerer markierter Dateien auf einmal, mit
  Anzeige, bei wie vielen der markierten Bilder ein Name bereits vorkommt
  ("nur in X von Y Bildern vorhanden") und gezieltem Nachtragen fehlender
  Eintraege
- Globale Suche ueber alle erfassten Dateien nach einem Personen-/Ortsnamen
  und automatisches Markieren der Treffer - praktisch, um einen vorlaeufig
  ueberall gleich eingegebenen Namen zu finden und in einem Rutsch zu
  korrigieren
- Zusaetzliche Spiegelung in das klassische IPTC-Schlagwoerter-Feld
  (`Person|Name` / `Ort|Name`), da Programme wie ACDSee das moderne
  Personen-Feld nicht anzeigen
- Persistente ExifTool-Session (statt eines Einzelaufrufs je Datei) fuer
  spuerbar schnellere Lese-/Schreibzugriffe bei grossen Bestaenden

### Sonstiges

- Zoom-Fenster: durch die Bilder einer Gruppe blaettern per Rechtsklick +
  Mausrad, per Linksklick auf "<" / ">" neben "Bild x von y" oder mit den
  Cursortasten links/rechts - Zoom und Ausschnitt bleiben dabei erhalten
- "Markierte loeschen" verschiebt in den Windows-Papierkorb (kein
  endgueltiges Loeschen)
- "Quellordner oeffnen" direkt aus der Bildkarte, mit automatischer
  Auswahl der Datei im Windows-Explorer
- Update-Pruefung: hoechstens einmal am Tag fragt die App bei GitHub nach
  einer neueren Version (nur die Versionsnummer, abschaltbar unter
  Hilfe -> "Nach Updates suchen"); eine neue Version zeigt ein gruener
  Knopf in der Statusleiste
- Hell/Dunkel-Theme, mehrsprachig (Deutsch/Englisch/Franzoesisch)

## Unterstuetzte Formate

JPG, PNG, GIF, BMP, TIFF, PCX, PSD sowie WebP, JPEG XL und HEIC/HEIF.

## Verwendete Bibliotheken

| Komponente | Zweck | Lizenz |
|---|---|---|
| PySide6 (Qt) | GUI | LGPL |
| Pillow / imagehash / numpy | Bildverarbeitung, perceptual hashing | HPND / BSD |
| pillow-heif / pillow-jxl-plugin | HEIC/HEIF- und JPEG-XL-Unterstuetzung | BSD / BSD |
| ExifTool (Phil Harvey) | Lesen/Schreiben von Metadaten, mitgeliefert unter `assets/exiftool/` | siehe dort |

## Lizenz

Eigener Code: MIT, siehe [LICENSE](LICENSE). Das mitgelieferte ExifTool
unter `assets/exiftool/` steht unter seiner eigenen Lizenz (siehe
`assets/exiftool/exiftool_files/LICENSE`).

## Aus dem Quellcode starten

```bash
pip install -r requirements.txt
python main.py
```

## Installer selbst bauen

```bash
pip install pyinstaller
python -m PyInstaller --noconfirm FotoDuplimat.spec
```

Erzeugt `dist/FotoDuplimat/`. Daraus baut Inno Setup 7
(`installer/FotoDuplimat.iss`) den fertigen `Setup.exe`-Installer.
