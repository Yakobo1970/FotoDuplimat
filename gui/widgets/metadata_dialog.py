import re
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QDateTime, Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QCompleter, QDateTimeEdit, QDialog, QDialogButtonBox, QHBoxLayout,
    QLabel, QLineEdit, QListWidget, QListWidgetItem, QPushButton, QVBoxLayout,
)

from engine.metadata import read_metadata
from i18n import tr

# Bei BulkMetadataDialog haengt an bereits vorhandenen, aber nicht bei ALLEN
# markierten Dateien auftretenden Namen diese rein visuelle Anmerkung an --
# muss beim Vergleichen/Umbenennen/Schreiben immer erst abgetrennt werden,
# sonst wuerde z.B. "Max Mustermann (nur in 3 von 12 Bildern vorhanden)" als
# eigener, neuer Name missverstanden.
_COVERAGE_SUFFIX_RE = re.compile(r" \(nur in \d+ von \d+ Bildern vorhanden\)$")
# Anzeige-Zusatz, sobald ein nur teilweise vorhandener Name erneut ueber "+X"
# eingegeben wurde -- signalisiert, dass er beim Speichern auf ALLE markierten
# Dateien nachgetragen wird (siehe _add_tag/_diff_tags).
_BACKFILL_SUFFIX_RE = re.compile(r" \(wird ergänzt\)$")

# Zweite, zusaetzliche Datenrolle an einem Listeneintrag (neben Qt.UserRole,
# das den urspruenglichen Namen bzw. None traegt): True, wenn ein bereits
# vorhandener, aber nur teilweise abgedeckter Name bewusst zum Nachtragen auf
# alle markierten Dateien markiert wurde.
_BACKFILL_ROLE = Qt.UserRole + 1


def _item_value(item) -> str:
    """Der tatsaechliche Name eines Listeneintrags, ohne optionale Anmerkungen
    (Abdeckungs-Hinweis bzw. "wird ergänzt")."""
    text = _COVERAGE_SUFFIX_RE.sub("", item.text())
    return _BACKFILL_SUFFIX_RE.sub("", text)


def _build_tag_section(parent, layout, heading, initial_items, add_label, prompt_label, suggestions, coverage=None):
    """Gemeinsam von MetadataDialog (Einzeldatei) und BulkMetadataDialog
    (mehrere markierte Dateien) genutzt -- eine alphabetisch sortierte Liste mit
    "+X"/"Umbenennen"/"Entfernen". Jeder Eintrag traegt in Qt.UserRole seinen
    urspruenglichen Namen (bei bereits vorhandenen Eintraegen) oder None (bei
    neu hinzugefuegten) -- BulkMetadataDialog nutzt das, um beim Speichern zu
    unterscheiden, was wirklich veraendert wurde, statt jeden angezeigten
    (unveraendert gelassenen) Eintrag auf alle Dateien zu uebertragen.

    coverage (nur BulkMetadataDialog): {name: (anzahl_dateien_mit_diesem_namen,
    gesamtzahl_markierter_dateien)} -- Namen, die nicht bei ALLEN markierten
    Dateien vorkommen, bekommen einen Anzeige-Zusatz "(nur in X von Y Bildern
    vorhanden)", rein informativ (siehe _item_value)."""
    layout.addWidget(QLabel(heading))
    list_widget = QListWidget()
    for name in sorted(initial_items, key=str.casefold):
        item = QListWidgetItem(_display_text(name, coverage))
        item.setData(Qt.UserRole, name)
        list_widget.addItem(item)
    layout.addWidget(list_widget)

    btn_row = QHBoxLayout()
    add_btn = QPushButton(add_label)
    add_btn.clicked.connect(
        lambda: _add_tag(parent, list_widget, add_label, prompt_label, suggestions, coverage)
    )
    btn_row.addWidget(add_btn)
    rename_btn = QPushButton(tr("Umbenennen…"))
    rename_btn.clicked.connect(
        lambda: _rename_selected(parent, list_widget, tr("Umbenennen"), prompt_label, suggestions)
    )
    btn_row.addWidget(rename_btn)
    remove_btn = QPushButton(tr("Entfernen"))
    remove_btn.clicked.connect(lambda: _remove_selected(list_widget))
    btn_row.addWidget(remove_btn)
    layout.addLayout(btn_row)
    return list_widget


def _display_text(name, coverage):
    if coverage and name in coverage:
        count, total = coverage[name]
        if count < total:
            return tr(
                "{name} (nur in {count} von {total} Bildern vorhanden)",
                name=name, count=count, total=total,
            )
    return name


def _add_tag(parent, list_widget, title, prompt_label, suggestions, coverage=None):
    dialog = _SuggestTextDialog(title, prompt_label, suggestions, parent)
    if dialog.exec() != QDialog.Accepted:
        return
    name = dialog.text()
    if not name:
        return
    for i in range(list_widget.count()):
        item = list_widget.item(i)
        if _item_value(item) != name:
            continue
        # Name steht schon in der Liste. Ist es ein urspruenglicher, aber nur
        # TEILWEISE abgedeckter Eintrag (Anzeige "nur in X von Y Bildern
        # vorhanden"), gilt das erneute Eintragen als bewusste Aufforderung,
        # ihn auf ALLE markierten Dateien nachzutragen -- sonst gaebe es keine
        # Moeglichkeit, genau das ueber die Bulk-Bearbeitung zu erledigen.
        # Bereits ueberall vorhandene Eintraege (oder Eintraege in Dialogen
        # ohne coverage, z.B. Einzeldatei) bleiben unveraendert (kein Duplikat).
        if coverage and name in coverage:
            count, total = coverage[name]
            if count < total:
                item.setData(_BACKFILL_ROLE, True)
                item.setText(tr("{name} (wird ergänzt)", name=name))
        return
    item = QListWidgetItem(name)
    item.setData(Qt.UserRole, None)  # neu hinzugefuegt, nicht bereits vorhanden
    list_widget.addItem(item)
    list_widget.sortItems()


def _rename_selected(parent, list_widget, title, prompt_label, suggestions):
    items = list_widget.selectedItems()
    if not items:
        return
    item = items[0]
    current_value = _item_value(item)
    dialog = _SuggestTextDialog(title, prompt_label, suggestions, parent, initial_text=current_value)
    if dialog.exec() != QDialog.Accepted:
        return
    new_name = dialog.text()
    if not new_name or new_name == current_value:
        return
    others = [_item_value(list_widget.item(i)) for i in range(list_widget.count()) if list_widget.item(i) is not item]
    if new_name in others:
        # Zielname existiert im selben Dialog schon als eigener Eintrag --
        # umbenannten Eintrag stattdessen entfernen, kein Duplikat in der Liste.
        list_widget.takeItem(list_widget.row(item))
        return
    # Anzeige-Zusatz faellt beim Umbenennen bewusst weg: die Abdeckung galt fuer
    # den ALTEN Namen und laesst sich nicht einfach auf den neuen uebertragen.
    item.setText(new_name)
    list_widget.sortItems()


def _remove_selected(list_widget):
    for item in list_widget.selectedItems():
        list_widget.takeItem(list_widget.row(item))


class _SuggestTextDialog(QDialog):
    """Kleiner Eingabedialog mit Autovervollstaendigung -- QInputDialog.getText()
    bietet dafuer keine Schnittstelle, daher dieser schlanke Ersatz. Mit
    initial_text auch fuers Umbenennen nutzbar (vorausgefuellt, Text markiert)."""

    def __init__(self, title, label, suggestions, parent=None, initial_text=""):
        super().__init__(parent)
        self.setWindowTitle(title)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(label))

        self.edit = QLineEdit(initial_text)
        completer = QCompleter(suggestions, self)
        completer.setCaseSensitivity(Qt.CaseInsensitive)
        completer.setFilterMode(Qt.MatchContains)
        self.edit.setCompleter(completer)
        layout.addWidget(self.edit)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.edit.setFocus()
        self.edit.selectAll()

    def text(self) -> str:
        return self.edit.text().strip()


class MetadataDialog(QDialog):
    """Bearbeitet Aufnahmedatum, Personen- und Ort-Tags einer einzelnen
    Bilddatei. Personen und Orte werden bewusst OHNE Gesichtsrahmen/Koordinaten
    verwaltet -- einfache Namenseintraege fuers ganze Foto (XMP-IPTC
    PersonInImage / LocationShownSublocation). Eingaben schlagen bereits
    bekannte Namen aus fruehreren Eintraegen vor (db.known_persons/-locations)."""

    def __init__(self, path: str, db, parent=None):
        super().__init__(parent)
        self.path = path
        self.db = db
        self.setWindowTitle(tr("Metadaten anpassen"))
        self.resize(380, 0)

        layout = QVBoxLayout(self)

        name_label = QLabel(f"<b>{Path(path).name}</b>")
        layout.addWidget(name_label)

        existing = read_metadata(path)

        layout.addWidget(QLabel(tr("Aufnahmedatum:")))
        self.date_edit = QDateTimeEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("dd.MM.yyyy HH:mm")
        initial = existing["capture_date"] or datetime.now()
        self.date_edit.setDateTime(QDateTime(initial))
        layout.addWidget(self.date_edit)

        self.person_list = _build_tag_section(
            self, layout, tr("Personen:"), existing["persons"],
            tr("+ Person"), tr("Name der Person:"), db.get_known_persons(),
        )
        self.location_list = _build_tag_section(
            self, layout, tr("Orte:"), existing["locations"],
            tr("+ Ort"), tr("Name des Ortes:"), db.get_known_locations(),
        )

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_capture_date(self) -> datetime:
        return self.date_edit.dateTime().toPython()

    def get_persons(self) -> list:
        return [_item_value(self.person_list.item(i)) for i in range(self.person_list.count())]

    def get_locations(self) -> list:
        return [_item_value(self.location_list.item(i)) for i in range(self.location_list.count())]


class BulkMetadataDialog(QDialog):
    """Bearbeitet Personen/Orte fuer ALLE markierten Dateien auf einmal -- z.B.
    nachdem per "Ordner de-/markieren" alle Bilder eines Unterordners markiert
    wurden. Zeigt die Vereinigung der bei den markierten Dateien bereits
    vorhandenen Personen/Orte an (alphabetisch sortiert), damit man sieht, was
    schon da ist, statt blind draufzuschreiben.

    Ein unveraendert gelassener, bereits vorhandener Eintrag loest bewusst
    KEINE Aktion aus -- er wird NICHT auf Dateien uebertragen, die ihn noch
    nicht haben (das waere ein ueberraschendes Verteilen). Nur explizite
    Aktionen wirken: "+X" fuegt einen Namen bei ALLEN markierten Dateien hinzu,
    "Entfernen" entfernt einen (bereits vorhandenen) Namen bei jeder markierten
    Datei, die ihn hat, "Umbenennen" ersetzt ihn dort entsprechend. Ein nur
    TEILWEISE vorhandener Name (Anzeige "nur in X von Y Bildern vorhanden")
    laesst sich ueber erneutes "+X" mit demselben Namen gezielt nachtragen --
    dabei fuer Dateien, die ihn schon haben, ein reines No-Op (siehe _diff_tags/
    _BACKFILL_ROLE). Das Aufnahmedatum wird nur gesetzt, wenn die Checkbox
    aktiviert ist (Default: unangetastet, um bestehende Aufnahmedaten nicht
    versehentlich zu ueberschreiben)."""

    def __init__(self, file_paths: list, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle(tr("Metadaten der Markierten ändern"))
        self.resize(380, 0)

        # Nicht nur DASS ein Name vorkommt, sondern auch BEI WIE VIELEN der
        # markierten Dateien -- Namen, die nicht ueberall vorkommen (z.B. eine
        # Person nur auf einem Teil der markierten Fotos), bekommen unten einen
        # Anzeige-Hinweis, statt unbemerkt so auszusehen, als gaelten sie fuer alle.
        person_counts = {}
        location_counts = {}
        for path in file_paths:
            meta = read_metadata(path)
            for name in set(meta["persons"]):
                person_counts[name] = person_counts.get(name, 0) + 1
            for name in set(meta["locations"]):
                location_counts[name] = location_counts.get(name, 0) + 1
        total = len(file_paths)
        self.person_coverage = {name: (count, total) for name, count in person_counts.items()}
        self.location_coverage = {name: (count, total) for name, count in location_counts.items()}
        self.initial_persons = set(person_counts.keys())
        self.initial_locations = set(location_counts.keys())

        layout = QVBoxLayout(self)

        intro = QLabel(tr("Wird auf {n} markierte Datei(en) angewendet.", n=len(file_paths)))
        intro.setWordWrap(True)
        layout.addWidget(intro)

        date_row = QHBoxLayout()
        self.date_checkbox = QCheckBox(tr("Aufnahmedatum setzen:"))
        date_row.addWidget(self.date_checkbox)
        self.date_edit = QDateTimeEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("dd.MM.yyyy HH:mm")
        self.date_edit.setDateTime(QDateTime(datetime.now()))
        self.date_edit.setEnabled(False)
        self.date_checkbox.toggled.connect(self.date_edit.setEnabled)
        date_row.addWidget(self.date_edit)
        layout.addLayout(date_row)

        hint = QLabel(tr(
            "Unveränderte Einträge werden nicht angetastet. Nur \"+X\", "
            "\"Umbenennen\" und \"Entfernen\" wirken sich auf die Dateien aus, "
            "die den jeweiligen Namen haben bzw. erhalten sollen. Ein Zusatz "
            "\"(nur in X von Y Bildern vorhanden)\" zeigt, wenn ein Name nicht "
            "bei allen markierten Dateien vorkommt. Über \"+X\" erneut denselben "
            "Namen eingeben, um ihn auf allen markierten Dateien nachzutragen."
        ))
        hint.setWordWrap(True)
        layout.addWidget(hint)

        self.person_list = _build_tag_section(
            self, layout, tr("Personen:"), self.initial_persons,
            tr("+ Person"), tr("Name der Person:"), db.get_known_persons(),
            coverage=self.person_coverage,
        )
        self.location_list = _build_tag_section(
            self, layout, tr("Orte:"), self.initial_locations,
            tr("+ Ort"), tr("Name des Ortes:"), db.get_known_locations(),
            coverage=self.location_coverage,
        )

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def wants_date_set(self) -> bool:
        return self.date_checkbox.isChecked()

    def get_capture_date(self) -> datetime:
        return self.date_edit.dateTime().toPython()

    @staticmethod
    def _diff_tags(list_widget, initial_set):
        """Liefert (to_add, to_remove, to_rename) aus dem aktuellen Listenzustand.
        to_add: komplett neue Eintraege (Qt.UserRole ist None) SOWIE urspruenglich
        nur teilweise vorhandene Eintraege, die bewusst zum Nachtragen auf alle
        markierten Dateien markiert wurden (_BACKFILL_ROLE, siehe _add_tag) --
        fuer Dateien, die den Namen schon haben, ist das beim Anwenden ein reines
        No-Op (siehe _apply_tag_changes: "if name not in result").
        to_remove: urspruengliche Namen, die aus der Liste entfernt wurden.
        to_rename: (alter_name, neuer_name)-Paare fuer umbenannte, urspruenglich
        vorhandene Eintraege. Unveraenderte, nicht zum Nachtragen markierte
        vorhandene Eintraege erscheinen in KEINER der drei Listen -- sie loesen
        bewusst keine Datei-Aenderung aus."""
        to_add = []
        to_rename = []
        surviving_originals = set()
        for i in range(list_widget.count()):
            item = list_widget.item(i)
            original = item.data(Qt.UserRole)
            current = _item_value(item)
            if original is None:
                to_add.append(current)
            else:
                surviving_originals.add(original)
                if current != original:
                    to_rename.append((original, current))
                elif item.data(_BACKFILL_ROLE):
                    to_add.append(current)
        to_remove = list(initial_set - surviving_originals)
        return to_add, to_remove, to_rename

    def get_person_changes(self):
        return self._diff_tags(self.person_list, self.initial_persons)

    def get_location_changes(self):
        return self._diff_tags(self.location_list, self.initial_locations)


class MetadataSearchDialog(QDialog):
    """Fragt Feld (Personen/Orte) und gesuchten Namen fuer die globale
    Metadaten-Suche ab -- durchsucht ALLE erfassten Dateien (unabhaengig von
    Gruppen/Ordnern) und markiert Treffer. Typischer Ablauf: ein vorlaeufig
    ueberall gleich eingegebener Platzhaltername (z.B. "Unbekannt") wird so
    gefunden und anschliessend ueber "Metadaten der Markierten aendern…" in
    einem Rutsch auf den richtigen Namen korrigiert."""

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle(tr("Nach Metadaten suchen und markieren"))
        self.resize(380, 0)

        layout = QVBoxLayout(self)

        field_row = QHBoxLayout()
        field_row.addWidget(QLabel(tr("Feld:")))
        self.field_combo = QComboBox()
        self.field_combo.addItem(tr("Personen"), "persons")
        self.field_combo.addItem(tr("Orte"), "locations")
        self.field_combo.currentIndexChanged.connect(self._update_completer)
        field_row.addWidget(self.field_combo)
        layout.addLayout(field_row)

        layout.addWidget(QLabel(tr("Gesuchter Name:")))
        self.query_edit = QLineEdit()
        layout.addWidget(self.query_edit)
        self._update_completer()

        hint = QLabel(tr(
            "Durchsucht die Metadaten ALLER erfassten Dateien (unabhängig von "
            "Gruppen/Ordnern) nach einer exakten Übereinstimmung und markiert "
            "jede Fundstelle. Praktisch, um einen vorläufigen Namen zu finden "
            "und anschließend über \"Metadaten der Markierten ändern…\" in "
            "einem Rutsch zu korrigieren."
        ))
        hint.setWordWrap(True)
        layout.addWidget(hint)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText(tr("Suchen und markieren"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.query_edit.setFocus()

    def _update_completer(self):
        field = self.field_combo.currentData()
        suggestions = self.db.get_known_persons() if field == "persons" else self.db.get_known_locations()
        completer = QCompleter(suggestions, self)
        completer.setCaseSensitivity(Qt.CaseInsensitive)
        completer.setFilterMode(Qt.MatchContains)
        self.query_edit.setCompleter(completer)

    def get_field(self) -> str:
        return self.field_combo.currentData()

    def get_query(self) -> str:
        return self.query_edit.text().strip()


class KnownNamesDialog(QDialog):
    """Verwaltet NUR die intern gemerkte Vorschlagsliste fuer "+ Person"/"+ Ort"
    (Autovervollstaendigung) -- ruehrt NIE an den eigentlichen Bilddateien.
    Gedacht, um einen bereits korrigierten, veralteten Namen (z.B. nach einer
    Umbenennung ueber "Metadaten der Markierten ändern…") aus den kuenftigen
    Vorschlägen zu entfernen, damit er nicht versehentlich wieder ausgewaehlt
    und erneut eingetragen wird."""

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle(tr("Gespeicherte Namen verwalten"))
        self.resize(380, 0)

        layout = QVBoxLayout(self)

        hint = QLabel(tr(
            "Verwaltet nur die intern gemerkte Vorschlagsliste für \"+ Person\"/"
            "\"+ Ort\" — ändert NICHTS an den Bilddateien selbst. Praktisch, um "
            "einen bereits korrigierten, veralteten Namen aus den künftigen "
            "Vorschlägen zu entfernen."
        ))
        hint.setWordWrap(True)
        layout.addWidget(hint)

        self.person_list = _build_tag_section(
            self, layout, tr("Personen:"), db.get_known_persons(),
            tr("+ Person"), tr("Name der Person:"), db.get_known_persons(),
        )
        self.location_list = _build_tag_section(
            self, layout, tr("Orte:"), db.get_known_locations(),
            tr("+ Ort"), tr("Name des Ortes:"), db.get_known_locations(),
        )

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_persons(self) -> list:
        return [_item_value(self.person_list.item(i)) for i in range(self.person_list.count())]

    def get_locations(self) -> list:
        return [_item_value(self.location_list.item(i)) for i in range(self.location_list.count())]
