from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QPushButton, QTextBrowser, QVBoxLayout,
)

from i18n import tr
from version import APP_VERSION

WEBSITE_URL = "https://www.undabtanzbar.de"
DONATE_URL = "https://paypal.me/yakobo"
GITHUB_URL = "https://github.com/Yakobo1970"

HELP_SECTIONS = [
    ("Ordner & Suche", [
        "Über \"Ordner hinzufügen…\" Quellordner auswählen. Sie werden dauerhaft gemerkt, auch nach einem Neustart.",
        "Der Ähnlichkeits-Regler bestimmt, wie streng verglichen wird — von \"Bestätigt ähnlich\" bis \"Überrasch mich\". Bei zu wenigen Treffern eine lockerere Stufe probieren.",
        "\"Suche starten\" beginnt den Scan, \"Pause\" unterbricht ihn (Fortschritt bleibt erhalten), \"Stop\" beendet ihn sauber.",
        "\"Zurücksetzen…\" löscht alle bisherigen Scan-Ergebnisse für einen kompletten Neuanfang — Quellordner und Einstellungen bleiben erhalten, es werden keine Dateien gelöscht.",
    ]),
    ("Während der Suche", [
        "Das gerade untersuchte Bild wird live mit Vorschau angezeigt, auch wenn noch keine Dublette gefunden wurde.",
        "Gefundene Treffergruppen erscheinen sofort in der Liste, nicht erst am Ende.",
    ]),
    ("Trefferliste", [
        "Klick auf eine Spaltenüberschrift (Markiert, Gruppe, Anz. Bilder, Größe, Ordner) sortiert danach — nochmaliger Klick auf dieselbe Spalte kehrt die Richtung um.",
        "Klick in die \"M\"-Spalte einer Zeile markiert bzw. entmarkiert ALLE Bilder dieser Gruppe auf einmal, ohne sie erst öffnen zu müssen — ein sauberer Alles-an/Alles-aus-Wechsel.",
        "Rechtsklick + Mausrad navigiert durch die Liste, normales Scrollen bleibt erhalten.",
        "Bereits bearbeitete Gruppen werden farblich hervorgehoben.",
        "Ein Neusortieren passiert nur, wenn Sie selbst auf eine Spaltenüberschrift klicken — Löschen, Ablehnen usw. verändert die Reihenfolge nicht.",
    ]),
    ("Detailbereich", [
        "\"Markieren\"-Checkbox oder Mausrad-Klick auf das Vorschaubild markiert ein Bild zur weiteren Aktion.",
        "\"Nur dieses behalten\" markiert automatisch alle anderen Bilder der Gruppe und springt zur nächsten Gruppe.",
        "Markierungen gelten gruppenübergreifend — mehrere Gruppen durchgehen, markieren, und erst am Ende gesammelt handeln.",
        "Doppelklick auf ein Vorschaubild öffnet das Zoom-Fenster.",
        "\"Weitere Aktionen…\" bietet je Bild: alle Bilder desselben Ordners de-/markieren, nur dieses eine Bild umbenennen, seine Metadaten anpassen, oder den Quellordner im Windows-Explorer öffnen (die Datei wird dort direkt markiert ausgewählt).",
    ]),
    ("Metadaten anpassen", [
        "Aufnahmedatum sowie Personen- und Ortsangaben lassen sich direkt bearbeiten — ohne Gesichtsrahmen oder Koordinaten, einfach als Namen fürs ganze Foto.",
        "Bereits eingetragene Personen/Orte werden immer alphabetisch sortiert angezeigt.",
        "\"+ Person\" / \"+ Ort\" schlagen bereits früher eingegebene Namen zur Auswahl vor, sobald man zu tippen beginnt.",
        "\"Umbenennen…\" ändert einen vorhandenen Eintrag direkt, statt ihn entfernen und neu eintragen zu müssen.",
        "Beim gemeinsamen Bearbeiten mehrerer markierter Dateien werden unveränderte, bereits vorhandene Einträge NICHT auf andere Dateien übertragen — nur \"+X\", \"Umbenennen…\" und \"Entfernen\" wirken sich tatsächlich aus (bei den Dateien, die den jeweiligen Namen haben bzw. erhalten sollen).",
        "Kommt ein Name nicht bei allen markierten Dateien vor, zeigt der Zusatz \"(nur in X von Y Bildern vorhanden)\" das direkt an der Liste an. Über \"+X\" denselben Namen erneut eingeben, um ihn gezielt auf allen markierten Dateien nachzutragen — bei Dateien, die ihn schon haben, passiert dabei nichts.",
        "Änderungen werden direkt in die Bilddatei geschrieben (über das mitgelieferte ExifTool) — es entsteht keine separate Metadaten-Datei.",
        "Personen und Orte werden zusätzlich als \"Person|Name\" / \"Ort|Name\" in das klassische IPTC-Schlagwörter-Feld gespiegelt, da manche Programme (z.B. ACDSee) das moderne Personen-Feld nicht anzeigen. Andere, selbst gesetzte Schlagwörter bleiben davon unberührt.",
        "Beim Schreiben darf sich das Dateidatum (letzte Änderung) jetzt ändern — damit Programme wie ACDSee die Aktualisierung überhaupt bemerken. Fehlt einem Bild noch ein Aufnahmedatum, wird beim allerersten Schreibvorgang automatisch das bisherige Dateidatum als Aufnahmedatum dauerhaft übernommen, bevor es sich ändert — die Information geht also nicht verloren, sondern zieht ins Aufnahmedatum um.",
        "\"Metadaten suchen und markieren…\" (unten bei den globalen Aktionen) durchsucht die Metadaten ALLER erfassten Dateien — unabhängig von Gruppen/Ordnern — nach einem Personen- oder Ortsnamen und markiert jede Fundstelle. Praktisch, um einen vorläufig überall gleich eingegebenen Namen zu finden und anschließend über \"Metadaten der Markierten ändern…\" in einem Rutsch zu korrigieren. Bei großen Sammlungen kann die Suche einige Zeit dauern, lässt sich aber jederzeit abbrechen.",
    ]),
    ("Zoom-Fenster", [
        "Mausrad zoomt, Ziehen mit der linken Maustaste verschiebt den Ausschnitt.",
        "Rechtsklick + Mausrad wechselt zum nächsten/vorherigen Bild der Gruppe — Zoom und Bildausschnitt bleiben dabei erhalten (bei kleineren Duplikaten entsprechend stärker vergrößert, für den direkten Vergleich).",
        "Dasselbe geht per Linksklick auf die Knöpfe \"<\" und \">\" neben \"Bild x von y\" oder mit den Cursortasten links/rechts. Am Ende der Gruppe geht es wieder von vorn los.",
        "Mausrad-Klick markiert das aktuelle Bild, genau wie im Hauptfenster.",
    ]),
    ("Globale Aktionen", [
        "\"Markierte löschen\" verschiebt die markierten Dateien in den Windows-Papierkorb (mit Rückfrage) — bei Bedarf von dort wiederherstellbar.",
        "\"Markierte umbenennen\" öffnet den Umbenennen-Dialog: fester Name (bei einer Datei) oder ein Muster aus Präfix, altem Dateinamen, fortlaufender Nummerierung und Suffix. Einstellungen und die nächste Nummer werden gemerkt.",
        "\"Markierte verschieben\" verschiebt die markierten Dateien in einen gewählten Zielordner.",
        "\"Metadaten der Markierten ändern…\" zeigt die bei den markierten Dateien bereits vorhandenen Personen/Orte an und trägt Aufnahmedatum, Personen und/oder Orte bei allen markierten Dateien auf einmal ein. Unveränderte Einträge werden nicht angetastet — nur \"+X\", \"Umbenennen…\" und \"Entfernen\" wirken sich auf die jeweils betroffenen Dateien aus. Praktisch in Kombination mit \"Alle Bilder dieses Ordners de-/markieren\": erst den Ordner markieren, dann gemeinsam den Ort/die Personen eintragen oder korrigieren.",
        "\"Markierungen aufheben\" demarkiert alle markierten Bilder auf einmal, gruppenübergreifend — ohne sie zu löschen, umzubenennen oder zu verschieben.",
        "\"Kein Duplikat (ablehnen)\" merkt sich die Gruppe als falschen Treffer und blendet sie aus.",
        "\"Später entscheiden\" springt ohne Aktion zur nächsten Gruppe.",
    ]),
    ("Einstellungen", [
        "CPU-Kerne: wie viele Rechenkerne beim Scannen frei bleiben sollen.",
        "Sprache: Deutsch, English oder Français (wird nach einem Neustart vollständig übernommen).",
        "Darstellung: Dunkel oder Hell, wechselt sofort.",
        "\"Gespeicherte Namen verwalten…\" bearbeitet nur die interne Vorschlagsliste für \"+ Person\"/\"+ Ort\" — nicht die Bilddateien selbst. Praktisch, um einen bereits korrigierten, veralteten Namen aus den künftigen Vorschlägen zu entfernen, damit er nicht versehentlich wieder ausgewählt wird.",
        "Hilfe → \"Nach Updates suchen\": FotoDuplimat fragt höchstens einmal am Tag bei GitHub nach, ob es eine neue Version gibt (dabei wird nur die Versionsnummer abgefragt, nichts von Ihren Fotos oder Daten übertragen). Gibt es eine, erscheint rechts in der Statusleiste ein grüner Knopf mit Download-Link; die Funktion lässt sich dort abschalten.",
    ]),
    ("Unterstützte Formate", [
        "JPG, PNG, GIF, BMP, TIFF, PCX, PSD sowie die neueren Formate WebP, JXL, HEIC/HEIF.",
    ]),
]


class HelpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Anleitung"))
        self.resize(640, 640)

        layout = QVBoxLayout(self)

        browser = QTextBrowser()
        browser.setOpenExternalLinks(False)
        browser.setHtml(self._build_html())
        layout.addWidget(browser)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)

    def _build_html(self):
        parts = []
        for heading, bullets in HELP_SECTIONS:
            parts.append(f"<h3>{tr(heading)}</h3><ul>")
            for bullet in bullets:
                parts.append(f"<li>{tr(bullet)}</li>")
            parts.append("</ul>")
        return "".join(parts)


class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Über FotoDuplimat"))
        self.resize(420, 0)

        layout = QVBoxLayout(self)

        title = QLabel(f"<b>FotoDuplimat</b> — {tr('Version {v}', v=APP_VERSION)}")
        layout.addWidget(title)

        description = QLabel(tr(
            "Findet doppelte und ähnliche Fotos per Perceptual Hashing — das zweite Werkzeug "
            "einer kleinen Foto-Werkzeug-Serie, nach FotoRepomat, inspiriert von VisiPics."
        ))
        description.setWordWrap(True)
        layout.addWidget(description)

        credit = QLabel(tr(
            "FotoDuplimat entstand in enger Zusammenarbeit mit Claude (Anthropic) — "
            "von der ersten Zeile Code bis zur letzten Fehlerbehebung (und den paar "
            "Bugs, die sich zwischendurch selbst wieder eingebaut haben)."
        ))
        credit.setWordWrap(True)
        layout.addWidget(credit)

        support = QLabel(tr(
            "FotoDuplimat ist kostenlos. Wer die Entwicklung unterstützen möchte, kann über "
            "den Knopf unten eine kleine Spende per PayPal schicken – vielen Dank!"
        ))
        support.setWordWrap(True)
        layout.addWidget(support)

        links = QLabel(f'<a href="{GITHUB_URL}">github.com/Yakobo1970</a>')
        links.setTextFormat(Qt.RichText)
        links.setOpenExternalLinks(True)
        layout.addWidget(links)

        tech = QLabel("Python · PySide6 (Qt)")
        tech.setStyleSheet("font-size: 10px; color: #888;")
        layout.addWidget(tech)

        buttons = QHBoxLayout()
        self.donate_btn = QPushButton("♥  " + tr("Spenden via PayPal"))
        self.donate_btn.setToolTip(DONATE_URL)
        self.donate_btn.setStyleSheet("QPushButton { padding: 6px 14px; font-weight: bold; }")
        self.donate_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(DONATE_URL)))
        self.web_btn = QPushButton("www.undabtanzbar.de")
        self.web_btn.setToolTip(WEBSITE_URL)
        self.web_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(WEBSITE_URL)))
        close_btn = QPushButton(tr("Schließen"))
        close_btn.setDefault(True)
        close_btn.clicked.connect(self.accept)
        buttons.addWidget(self.donate_btn)
        buttons.addWidget(self.web_btn)
        buttons.addStretch(1)
        buttons.addWidget(close_btn)
        layout.addLayout(buttons)
