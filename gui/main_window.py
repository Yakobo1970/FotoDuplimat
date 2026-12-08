import os
import shutil
import subprocess
import time
from pathlib import Path

from send2trash import send2trash

from PySide6.QtCore import QByteArray, Qt, QTimer, QUrl
from PySide6.QtGui import QActionGroup, QColor, QDesktopServices
from PySide6.QtWidgets import (
    QApplication, QDialog, QDialogButtonBox, QFileDialog, QHBoxLayout, QHeaderView,
    QInputDialog, QLabel, QListWidget, QMainWindow, QMenu, QMessageBox,
    QProgressBar, QProgressDialog, QPushButton, QScrollArea, QSlider, QSpinBox, QSplitter,
    QStatusBar, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from engine.db import Database
from engine.formatting import format_bytes
from engine.metadata import read_metadata, write_metadata
from engine.scanner import ScanWorker, THRESHOLD_LEVELS
from gui.theme import DANGER_ROW_COLORS, TOUCHED_ROW_COLORS, apply_theme
from gui.update_check import RELEASES_URL, UpdateChecker
from gui.widgets.help_dialog import AboutDialog, HelpDialog
from gui.widgets.image_card import ImageCard
from gui.widgets.image_viewer import ImageViewerWindow
from gui.widgets.live_preview import LivePreviewCard
from gui.widgets.metadata_dialog import BulkMetadataDialog, KnownNamesDialog, MetadataDialog, MetadataSearchDialog
from gui.widgets.navigable_table import NavigableTableWidget
from gui.widgets.rename_dialog import RenameDialog
from i18n import LANGUAGES, get_language, set_language, tr

APP_DATA_DIR = Path.home() / "AppData" / "Local" / "FotoDuplimat"
DB_PATH = APP_DATA_DIR / "fotoduplimat.db"

# (Sortier-Schluessel, Spaltentitel, Standardbreite) -- Klick auf den Kopf
# sortiert, nochmaliger Klick auf dieselbe Spalte kehrt die Richtung um (wie
# Windows-Explorer/Excel). Die Breiten sind nur der Startwert beim allerersten
# Lauf; danach merkt sich die App die vom User eingestellten Breiten.
# Bei sehr grossen Gruppen (tausende Bilder, z.B. wenn ein ganzes Archiv
# gegen sich selbst dubliziert) wuerde das synchrone Bauen ALLER Bildkarten
# beim Auswaehlen der Gruppe die GUI je nach Anzahl fuer Sekunden bis Minuten
# blockieren -- verschaerft durch das 2s-Timeout in load_pixmap() pro nicht
# mehr erreichbarer Datei. Karten werden deshalb in kleinen Haeppchen ueber
# den Event-Loop nachgeladen (siehe _load_card_batch), damit das Fenster
# sofort erscheint und bedienbar bleibt.
CARD_BATCH_SIZE = 10

GROUP_COLUMNS = [
    ("marked", "M", 28),
    ("number", "Gruppe", 70),
    ("count", "Bilder", 60),
    ("size", "Größe", 90),
    ("folder", "Ordner", 220),
]


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FotoDuplimat")
        self.resize(1400, 900)

        APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.db = Database(DB_PATH)
        self.scan_worker = None
        # Aus der DB laden statt leer zu starten -- Markierungen sollen einen
        # Neustart (z.B. nach Stop mitten in einer laengeren Durchsicht) ueberleben.
        self.marked_file_ids = self.db.get_marked_file_ids()
        self.current_group_id = None
        self.image_cards = {}
        self._card_load_generation = 0
        self._open_viewers = []
        self.scan_active = False
        self.current_scan_path = None
        self._stop_was_requested = False
        self._last_preview_refresh = 0.0
        self._preview_refresh_interval = 0.15
        self._groups_dirty = False
        self.sort_mode = "count"
        self.sort_ascending = False
        self._group_order = []  # stabile Anzeige-Reihenfolge; wird NUR bei explizitem Sortieren neu berechnet
        self._touched_group_ids = set()  # Gruppen, an denen der User schon etwas veranlasst hat
        self._fully_marked_group_ids = set()  # Gruppen, bei denen ALLE Bilder markiert sind (Warnfarbe)
        self._group_row_index = {}  # group_id -> Zeilennummer, fuer schnelles _find_group_row()
        # Touched-/Gefahren-Faerbung aus den beim Start geladenen Markierungen
        # wiederherstellen (siehe get_marked_file_ids() oben) -- sonst waeren
        # zwar die Haekchen wieder da, aber die Zeilen blau/rot ungefaerbt.
        for group_id, (total, marked_count) in self.db.get_group_mark_status().items():
            if marked_count > 0:
                self._touched_group_ids.add(group_id)
            if marked_count == total:
                self._fully_marked_group_ids.add(group_id)
        self.current_theme = self.db.get_setting("theme", "dark")
        set_language(self.db.get_setting("language", "de"))

        self._group_reload_timer = QTimer(self)
        self._group_reload_timer.setInterval(400)
        self._group_reload_timer.timeout.connect(self._flush_group_reload)
        self._did_restore_layout = False

        # Vor _build_ui(): Menue und Statusleiste greifen schon darauf zu.
        self.updates = UpdateChecker(self.db, self)
        self.updates.found.connect(self._on_update_found)
        self._new_version = ""

        self._build_ui()
        self._load_roots()
        self._update_sort_indicator()
        self._reload_groups(force_resort=True)  # Startzustand: einmal nach der gewaehlten Standardsortierung anzeigen
        # Erst kurz nach dem Start pruefen, damit der Fensteraufbau nicht warten muss.
        QTimer.singleShot(3000, self.updates.start)

    # ---------------- UI-Aufbau ----------------
    def _build_ui(self):
        self._build_menu()

        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)

        outer.addLayout(self._build_top_bar())

        self.splitter = QSplitter(Qt.Horizontal)
        outer.addWidget(self.splitter, stretch=1)
        self.splitter.addWidget(self._build_group_list())
        self.splitter.addWidget(self._build_comparison_panel())
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setSizes([420, 980])

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        outer.addWidget(self.progress_bar)

        self.setStatusBar(QStatusBar())
        self.statusBar().showMessage(tr("Bereit."))
        # Gruener Knopf rechts in der Statusleiste, sobald es eine neuere Version gibt.
        self.btn_update = QPushButton("")
        self.btn_update.setStyleSheet(
            "QPushButton { background: #2f7d46; color: white; font-weight: bold; padding: 2px 10px; }"
        )
        self.btn_update.setVisible(False)
        self.btn_update.clicked.connect(self._update_menu)
        self.statusBar().addPermanentWidget(self.btn_update)

    def _build_menu(self):
        settings_menu = self.menuBar().addMenu(tr("Einstellungen"))

        cpu_action = settings_menu.addAction(tr("CPU-Kerne…"))
        cpu_action.triggered.connect(self._open_cpu_settings)

        language_menu = settings_menu.addMenu(tr("Sprache"))
        language_group = QActionGroup(self)
        language_group.setExclusive(True)
        for code, label in LANGUAGES:
            action = language_menu.addAction(label)
            action.setCheckable(True)
            action.setChecked(get_language() == code)
            action.triggered.connect(lambda _checked, c=code: self._change_language(c))
            language_group.addAction(action)

        theme_menu = settings_menu.addMenu(tr("Darstellung"))
        theme_group = QActionGroup(self)
        theme_group.setExclusive(True)
        for code, label in (("dark", tr("Dunkel")), ("light", tr("Hell"))):
            action = theme_menu.addAction(label)
            action.setCheckable(True)
            action.setChecked(self.current_theme == code)
            action.triggered.connect(lambda _checked, c=code: self._change_theme(c))
            theme_group.addAction(action)

        settings_menu.addSeparator()
        known_names_action = settings_menu.addAction(tr("Gespeicherte Namen verwalten…"))
        known_names_action.triggered.connect(self._open_known_names_dialog)

        help_menu = self.menuBar().addMenu(tr("Hilfe"))
        guide_action = help_menu.addAction(tr("Anleitung"))
        guide_action.triggered.connect(self._open_help_dialog)
        help_menu.addSeparator()
        self.act_updates = help_menu.addAction(tr("Nach Updates suchen"))
        self.act_updates.setCheckable(True)
        self.act_updates.setChecked(self.updates.enabled())
        self.act_updates.setToolTip(tr("Einmal am Tag auf GitHub nachsehen, ob es eine neue Version gibt"))
        self.act_updates.toggled.connect(self._toggle_updates)
        about_action = help_menu.addAction(tr("Über FotoDuplimat…"))
        about_action.triggered.connect(self._open_about_dialog)

    def _open_known_names_dialog(self):
        # Ruehrt bewusst NIE an den eigentlichen Bilddateien -- nur an der
        # intern gemerkten Vorschlagsliste (known_persons/known_locations).
        # Verhindert z.B., dass ein bereits korrigierter Name (etwa nach einer
        # Umbenennung ueber "Metadaten der Markierten ändern…") durch die
        # Autovervollstaendigung versehentlich wieder ausgewaehlt wird.
        dialog = KnownNamesDialog(self.db, self)
        if dialog.exec() != QDialog.Accepted:
            return
        self.db.replace_known_persons(dialog.get_persons())
        self.db.replace_known_locations(dialog.get_locations())

    def _open_help_dialog(self):
        HelpDialog(self).exec()

    def _open_about_dialog(self):
        AboutDialog(self).exec()

    def _toggle_updates(self, on):
        self.updates.set_enabled(on)
        if on:
            self.updates.start(force=True)
        else:
            self.btn_update.setVisible(False)

    def _on_update_found(self, version):
        self._new_version = version
        self.btn_update.setText(tr("Update {v} verfügbar", v=version))
        self.btn_update.setToolTip(
            tr("Version {v} steht auf GitHub bereit – klicken für Download", v=version)
        )
        self.btn_update.setVisible(True)

    def _update_menu(self):
        menu = QMenu(self)
        menu.addAction(tr("Download-Seite öffnen"), lambda: QDesktopServices.openUrl(QUrl(RELEASES_URL)))
        menu.addAction(tr("Diese Version ausblenden"), self._skip_update_version)
        menu.addAction(tr("Nicht mehr nach Updates suchen"), lambda: self.act_updates.setChecked(False))
        menu.exec(self.btn_update.mapToGlobal(self.btn_update.rect().bottomLeft()))

    def _skip_update_version(self):
        self.updates.skip(self._new_version)
        self.btn_update.setVisible(False)

    def _change_language(self, code):
        set_language(code)
        self.db.set_setting("language", code)
        QMessageBox.information(
            self, "FotoDuplimat",
            tr("Die Sprache wird vollständig erst nach einem Neustart der App übernommen."),
        )

    def _change_theme(self, code):
        self.current_theme = code
        self.db.set_setting("theme", code)
        apply_theme(QApplication.instance(), code)
        self._recolor_all_touched()  # Markierungsfarbe der "touched"-Zeilen ans neue Theme anpassen

    def _open_cpu_settings(self):
        total_cores = os.cpu_count() or 1
        current_reserved = int(self.db.get_setting("cpu_cores_reserved", 0) or 0)

        dialog = QDialog(self)
        dialog.setWindowTitle(tr("CPU-Kerne"))
        layout = QVBoxLayout(dialog)

        layout.addWidget(QLabel(tr("Verfügbare Kerne: {n}", n=total_cores)))

        row = QHBoxLayout()
        row.addWidget(QLabel(tr("Kerne freilassen (nicht nutzen):")))
        spin = QSpinBox()
        spin.setRange(0, max(0, total_cores - 1))
        spin.setValue(current_reserved)
        row.addWidget(spin)
        layout.addLayout(row)

        effective_label = QLabel()

        def update_effective(value):
            effective_label.setText(tr("Genutzte Kerne beim Scannen: {n}", n=max(1, total_cores - value)))

        spin.valueChanged.connect(update_effective)
        update_effective(current_reserved)
        layout.addWidget(effective_label)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)

        if dialog.exec() == QDialog.Accepted:
            self.db.set_setting("cpu_cores_reserved", spin.value())

    def _build_top_bar(self):
        row = QHBoxLayout()

        add_folder_btn = QPushButton(tr("Ordner hinzufügen…"))
        add_folder_btn.clicked.connect(self._add_folder)
        row.addWidget(add_folder_btn)

        self.roots_list = QListWidget()
        self.roots_list.setMaximumHeight(60)
        self.roots_list.setSelectionMode(QListWidget.ExtendedSelection)
        row.addWidget(self.roots_list, stretch=1)

        remove_folder_btn = QPushButton(tr("Ordner entfernen"))
        remove_folder_btn.clicked.connect(self._remove_selected_folder)
        row.addWidget(remove_folder_btn)

        reset_btn = QPushButton(tr("Zurücksetzen…"))
        reset_btn.setToolTip(tr(
            "Löscht Hashes, Gruppen und Ablehnungen für einen sauberen Neustart. "
            "Quellordner und Einstellungen bleiben erhalten, keine Dateien werden angefasst."
        ))
        reset_btn.clicked.connect(self._reset_database)
        row.addWidget(reset_btn)

        row.addSpacing(20)
        row.addWidget(QLabel(tr("Ähnlichkeit:")))
        self.similarity_slider = QSlider(Qt.Horizontal)
        self.similarity_slider.setMinimum(0)
        self.similarity_slider.setMaximum(len(THRESHOLD_LEVELS) - 1)
        self.similarity_slider.setValue(1)
        self.similarity_slider.setFixedWidth(160)
        self.similarity_slider.valueChanged.connect(self._update_similarity_label)
        row.addWidget(self.similarity_slider)

        self.similarity_label = QLabel()
        self.similarity_label.setMinimumWidth(180)
        row.addWidget(self.similarity_label)
        self._update_similarity_label(self.similarity_slider.value())

        row.addSpacing(20)
        self.start_btn = QPushButton(tr("Suche starten"))
        self.start_btn.clicked.connect(self._start_scan)
        row.addWidget(self.start_btn)

        self.pause_btn = QPushButton(tr("Pause"))
        self.pause_btn.clicked.connect(self._toggle_pause)
        self.pause_btn.setEnabled(False)
        row.addWidget(self.pause_btn)

        self.stop_btn = QPushButton(tr("Stop"))
        self.stop_btn.clicked.connect(self._stop_scan)
        self.stop_btn.setEnabled(False)
        row.addWidget(self.stop_btn)

        return row

    def _build_group_list(self):
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.addWidget(QLabel(tr("Gefundene Treffergruppen")))

        self.group_table = NavigableTableWidget()
        self.group_table.setColumnCount(len(GROUP_COLUMNS))
        self.group_table.setHorizontalHeaderLabels([tr(label) for _mode, label, _w in GROUP_COLUMNS])
        self.group_table.horizontalHeaderItem(0).setToolTip(
            tr("Markiert — Klick auf eine Zeile in dieser Spalte markiert/entmarkiert die ganze Gruppe.")
        )
        self.group_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.group_table.setSelectionMode(QTableWidget.SingleSelection)
        self.group_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.group_table.verticalHeader().setVisible(False)
        self.group_table.setShowGrid(False)

        header = self.group_table.horizontalHeader()
        header.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        # Alle Spalten frei per Hand verstellbar (Interactive), mit sinnvollen
        # Startbreiten -- die tatsaechlich genutzten Breiten merkt sich die App
        # danach selbst (siehe _restore_layout_state/_save_layout_state).
        for col, (_mode, _label, width) in enumerate(GROUP_COLUMNS):
            header.setSectionResizeMode(col, QHeaderView.Interactive)
            self.group_table.setColumnWidth(col, width)
        header.setSortIndicatorShown(True)
        header.sectionClicked.connect(self._on_header_clicked)

        self.group_table.currentCellChanged.connect(self._on_group_selected)
        self.group_table.cellClicked.connect(self._on_group_cell_clicked)
        layout.addWidget(self.group_table)
        return container

    def _build_comparison_panel(self):
        container = QWidget()
        layout = QVBoxLayout(container)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.cards_container = QWidget()
        self.cards_layout = QHBoxLayout(self.cards_container)
        self.cards_layout.setAlignment(Qt.AlignLeft)
        self.scroll_area.setWidget(self.cards_container)
        layout.addWidget(self.scroll_area, stretch=1)

        # Zwei Reihen statt einer, moeglichst gleichmaessig befuellt (4/4):
        # oben die reinen "auf Markierte anwenden"-Aktionen, unten Markierungs-
        # Verwaltung (erzeugen/aufheben -- andere Richtung als "anwenden") plus
        # die Entscheidungen ZUR gesamten Gruppe. Bei noch mehr Buttons kuenftig
        # entweder weiter aufteilen oder eine dritte Reihe ergaenzen -- die
        # Buttonleiste steckt dafuer zusaetzlich in einer scrollbaren Flaeche.
        marked_actions_row = QHBoxLayout()
        self.delete_marked_btn = QPushButton(tr("Markierte löschen"))
        self.delete_marked_btn.clicked.connect(self._delete_marked)
        marked_actions_row.addWidget(self.delete_marked_btn)

        self.rename_marked_btn = QPushButton(tr("Markierte umbenennen"))
        self.rename_marked_btn.clicked.connect(self._rename_marked)
        marked_actions_row.addWidget(self.rename_marked_btn)

        self.move_marked_btn = QPushButton(tr("Markierte verschieben"))
        self.move_marked_btn.clicked.connect(self._move_marked)
        marked_actions_row.addWidget(self.move_marked_btn)

        self.bulk_metadata_btn = QPushButton(tr("Metadaten der Markierten ändern…"))
        self.bulk_metadata_btn.clicked.connect(self._edit_marked_metadata)
        marked_actions_row.addWidget(self.bulk_metadata_btn)

        selection_and_decision_row = QHBoxLayout()
        search_mark_btn = QPushButton(tr("Metadaten suchen und markieren…"))
        search_mark_btn.setToolTip(tr(
            "Durchsucht die Metadaten ALLER erfassten Dateien nach einem Personen- "
            "oder Ortsnamen und markiert jede Fundstelle -- praktisch, um einen "
            "vorläufigen Namen zu finden und anschließend gesammelt zu korrigieren."
        ))
        search_mark_btn.clicked.connect(self._open_metadata_search)
        selection_and_decision_row.addWidget(search_mark_btn)

        self.clear_marks_btn = QPushButton(tr("Markierungen aufheben"))
        self.clear_marks_btn.clicked.connect(self._clear_all_marks)
        selection_and_decision_row.addWidget(self.clear_marks_btn)

        self.reject_group_btn = QPushButton(tr("Kein Duplikat (ablehnen)"))
        self.reject_group_btn.clicked.connect(self._reject_group)
        selection_and_decision_row.addWidget(self.reject_group_btn)

        self.skip_group_btn = QPushButton(tr("Später entscheiden"))
        self.skip_group_btn.clicked.connect(self._skip_group)
        selection_and_decision_row.addWidget(self.skip_group_btn)

        action_row = QVBoxLayout()
        action_row.addLayout(marked_actions_row)
        action_row.addLayout(selection_and_decision_row)

        # In eine horizontal scrollbare Leiste packen statt die Buttons direkt in
        # das Layout: auch zwei Reihen mit vollem Text koennen je nach Fenster-
        # breite noch mehr Platz brauchen, als der Splitter dem Detailbereich
        # einraeumt.
        action_container = QWidget()
        action_container.setLayout(action_row)
        action_scroll = QScrollArea()
        action_scroll.setWidgetResizable(True)
        action_scroll.setWidget(action_container)
        action_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        action_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        action_scroll.setFixedHeight(action_container.sizeHint().height() + 4)
        layout.addWidget(action_scroll)
        return container

    # ---------------- Ordnerverwaltung ----------------
    def _load_roots(self):
        self.roots_list.clear()
        for path in self.db.get_scan_roots():
            self.roots_list.addItem(path)

    def _add_folder(self):
        folder = QFileDialog.getExistingDirectory(self, tr("Ordner auswählen"))
        if folder:
            self.db.add_scan_root(folder)
            self._load_roots()

    def _remove_selected_folder(self):
        for item in self.roots_list.selectedItems():
            self.db.remove_scan_root(item.text())
        self._load_roots()

    def _update_similarity_label(self, index):
        name, threshold = THRESHOLD_LEVELS[index]
        self.similarity_label.setText(f"{tr(name)} (≤{threshold})")

    def _on_header_clicked(self, column_index):
        mode = GROUP_COLUMNS[column_index][0]
        if self.sort_mode == mode:
            self.sort_ascending = not self.sort_ascending
        else:
            self.sort_mode = mode
            self.sort_ascending = True
        self._update_sort_indicator()
        self._reload_groups(force_resort=True)

    def _update_sort_indicator(self):
        column_index = next((i for i, (mode, _l, _w) in enumerate(GROUP_COLUMNS) if mode == self.sort_mode), 1)
        order = Qt.AscendingOrder if self.sort_ascending else Qt.DescendingOrder
        self.group_table.horizontalHeader().setSortIndicator(column_index, order)

    def _current_item_at_top(self):
        # Absteigend nach Gruppennummer = neueste Treffer oben -> das gerade
        # untersuchte Bild schliesst dort logisch oben an. In jeder anderen
        # Sortierung bleibt es wie bisher ganz unten.
        return self.sort_mode == "number" and not self.sort_ascending

    def _reset_database(self):
        if self.scan_active:
            QMessageBox.information(self, "FotoDuplimat", tr("Bitte zuerst die laufende Suche stoppen."))
            return
        reply = QMessageBox.question(
            self,
            "FotoDuplimat",
            tr(
                "Wirklich alle Scan-Ergebnisse zurücksetzen?\n\n"
                "Gehashte Bilder, gefundene Gruppen und abgelehnte Paare werden gelöscht, "
                "damit der nächste Scan komplett von vorn beginnt. Die gemerkten Quellordner "
                "und Einstellungen bleiben erhalten. Es werden dabei KEINE Dateien auf der "
                "Festplatte gelöscht."
            ),
        )
        if reply != QMessageBox.Yes:
            return
        self.db.reset_scan_data()
        self.current_group_id = None
        self.marked_file_ids.clear()
        self._group_order = []
        self._touched_group_ids.clear()
        self._fully_marked_group_ids.clear()
        self._clear_cards()
        self._reload_groups()
        self.statusBar().showMessage(tr("Datenbank zurückgesetzt."))

    # ---------------- Scan ----------------
    def _start_scan(self):
        roots = self.db.get_scan_roots()
        if not roots:
            QMessageBox.information(self, "FotoDuplimat", tr("Bitte zuerst mindestens einen Ordner hinzufügen."))
            return
        self.start_btn.setEnabled(False)
        self.pause_btn.setEnabled(True)
        self.pause_btn.setText(tr("Pause"))
        self.stop_btn.setEnabled(True)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # unbestimmt, bis die Hash-Phase eine Gesamtzahl kennt
        self.scan_active = True
        self.current_scan_path = None
        self._stop_was_requested = False
        self._groups_dirty = False
        self._group_reload_timer.start()
        self.statusBar().showMessage(tr("Datenbank wird vorbereitet…"))

        self.scan_worker = ScanWorker(DB_PATH, roots, self.similarity_slider.value())
        self.scan_worker.phase_changed.connect(self._on_phase_changed)
        self.scan_worker.current_file.connect(self._on_current_file)
        self.scan_worker.progress.connect(self._on_scan_progress)
        self.scan_worker.group_updated.connect(self._on_group_updated)
        self.scan_worker.finished_scan.connect(self._on_scan_finished)
        self.scan_worker.error.connect(self._on_scan_error)
        self.scan_worker.start()

    def _stop_scan(self):
        if self.scan_worker:
            self._stop_was_requested = True
            self.scan_worker.stop()
            self.pause_btn.setEnabled(False)
            self.stop_btn.setEnabled(False)
            self.statusBar().showMessage(tr("Stoppe… (Fortschritt bleibt gespeichert)"))

    def _toggle_pause(self):
        if not self.scan_worker:
            return
        if self.scan_worker.is_paused:
            self.scan_worker.resume()
            self.pause_btn.setText(tr("Pause"))
            self.statusBar().showMessage(tr("Fortgesetzt…"))
        else:
            self.scan_worker.pause()
            self.pause_btn.setText(tr("Fortsetzen"))
            self.statusBar().showMessage(tr("Pausiert. (Fortschritt bleibt gespeichert)"))

    def _on_phase_changed(self, text):
        self.statusBar().showMessage(text)

    def _on_current_file(self, path):
        self.current_scan_path = path
        self._refresh_current_item()

    def _on_scan_progress(self, done, total, message):
        if total:
            self.progress_bar.setRange(0, total)
            self.progress_bar.setValue(done)
        else:
            self.progress_bar.setRange(0, 0)
        self.statusBar().showMessage(message)

    def _on_group_updated(self, _group_id):
        self._groups_dirty = True

    def _flush_group_reload(self):
        if self._groups_dirty:
            self._groups_dirty = False
            self._reload_groups()

    def _on_scan_finished(self):
        self.start_btn.setEnabled(True)
        self.pause_btn.setEnabled(False)
        self.pause_btn.setText(tr("Pause"))
        self.stop_btn.setEnabled(False)
        self.progress_bar.setVisible(False)
        self.scan_active = False
        self.current_scan_path = None
        self.scan_worker = None
        self._group_reload_timer.stop()
        self._reload_groups(force_resort=True)  # letzter Abgleich, damit der Scan-Abschluss sauber sortiert steht
        prefix = tr("Suche gestoppt.") if self._stop_was_requested else tr("Suche abgeschlossen.")
        summary = self._status_summary_text()
        self.statusBar().showMessage(f"{prefix} {summary}" if summary else prefix)

    def _on_scan_error(self, message):
        self.start_btn.setEnabled(True)
        self.pause_btn.setEnabled(False)
        self.pause_btn.setText(tr("Pause"))
        self.stop_btn.setEnabled(False)
        self.progress_bar.setVisible(False)
        self.scan_active = False
        self.current_scan_path = None
        self.scan_worker = None
        self._group_reload_timer.stop()
        self._reload_groups(force_resort=True)
        QMessageBox.warning(self, "FotoDuplimat", tr("Fehler beim Scannen:\n{message}", message=message))

    # ---------------- Gruppentabelle ----------------
    def _compute_sorted_order(self, group_infos):
        descending = not self.sort_ascending
        if self.sort_mode == "number":
            group_infos.sort(key=lambda g: g["id"], reverse=descending)
        elif self.sort_mode == "count":
            group_infos.sort(key=lambda g: g["count"], reverse=descending)
        elif self.sort_mode == "size":
            group_infos.sort(key=lambda g: g["total_size"], reverse=descending)
        elif self.sort_mode == "folder":
            group_infos.sort(key=lambda g: g["largest_dir"].lower(), reverse=descending)
        elif self.sort_mode == "marked":
            group_infos.sort(
                key=lambda g: any(fid in self.marked_file_ids for fid in g["file_ids"]),
                reverse=descending,
            )
        return [g["id"] for g in group_infos]

    def _sync_group_order(self, group_infos):
        # Bestehende Reihenfolge beibehalten: verschwundene Gruppen raus, neue ans Ende.
        current_ids = {g["id"] for g in group_infos}
        self._group_order = [gid for gid in self._group_order if gid in current_ids]
        known = set(self._group_order)
        for info in group_infos:
            if info["id"] not in known:
                self._group_order.append(info["id"])
                known.add(info["id"])

    def _reload_groups(self, force_resort=False):
        """Baut die Gruppentabelle neu auf. Sortiert wird dabei NUR, wenn der User
        das explizit ausloest (Kopfzeile klicken, force_resort=True) oder waehrend
        ein Scan aktiv neue Gruppen liefert -- sonst bleibt die bestehende Reihenfolge
        stabil, damit z.B. Loeschen mitten in der Durchsicht nicht umsortiert."""
        selected_key = self._current_selection_key()
        previous_row = self.group_table.currentRow()

        group_infos = self.db.get_groups_with_stats()
        if force_resort or self.scan_active:
            self._group_order = self._compute_sorted_order(group_infos)
        else:
            self._sync_group_order(group_infos)

        info_by_id = {g["id"]: g for g in group_infos}

        show_current = self.scan_active and self.current_scan_path
        at_top = self._current_item_at_top()

        row_specs = []
        if show_current and at_top:
            row_specs.append(("current", self.current_scan_path))
        for group_id in self._group_order:
            if group_id in info_by_id:
                row_specs.append(("group", group_id))
        if show_current and not at_top:
            row_specs.append(("current", self.current_scan_path))

        self.group_table.blockSignals(True)
        self.group_table.setRowCount(len(row_specs))
        self._group_row_index = {}
        for row, (kind, value) in enumerate(row_specs):
            if kind == "current":
                self._fill_current_row(row, value)
            else:
                self._fill_group_row(row, info_by_id[value])
                self._group_row_index[value] = row
        self.group_table.blockSignals(False)

        self._restore_selection(selected_key, fallback_row=max(previous_row, 0))
        self._update_status_summary(group_infos)

    def _status_summary_text(self, group_infos=None):
        if group_infos is None:
            group_infos = self.db.get_groups_with_stats()
        total_groups = len(group_infos)
        if total_groups == 0:
            return None
        total_images = sum(g["count"] for g in group_infos)
        total_bytes = sum(g["total_size"] for g in group_infos)
        marked_rows = self._marked_rows_sorted_by_size()
        marked_images = len(marked_rows)
        marked_bytes = sum(r["size"] or 0 for r in marked_rows)
        return tr(
            "{groups} Gruppen · {images} Bilder ({marked_images} markiert) · "
            "{size} gesamt ({marked_size} markiert) · Datenbank {db_size}",
            groups=total_groups, images=total_images, marked_images=marked_images,
            size=format_bytes(total_bytes), marked_size=format_bytes(marked_bytes),
            db_size=format_bytes(self.db.get_db_file_size()),
        )

    def _update_status_summary(self, group_infos=None):
        # Waehrend eines aktiven Scans zeigt die Statuszeile den laufenden
        # Fortschritt -- die Zusammenfassung wuerde den nur ueberschreiben.
        if self.scan_active:
            return
        summary = self._status_summary_text(group_infos)
        self.statusBar().showMessage(summary if summary else tr("Bereit."))

    def _fill_group_row(self, row, info):
        # Diese Zeilenposition koennte frueher die "wird untersucht"-Zeile
        # gewesen sein, die alle 5 Spalten zu einer Zelle verschmilzt
        # (setSpan). Dieser Verbund bleibt sonst bestehen, wenn hier spaeter
        # eine echte Gruppe landet -- die Werte werden zwar korrekt gesetzt,
        # aber vom alten Verbund ueberdeckt und bleiben visuell leer.
        self.group_table.setSpan(row, 0, 1, 1)

        has_marked = any(fid in self.marked_file_ids for fid in info["file_ids"])
        folder_name = Path(info["largest_dir"]).name or info["largest_dir"]

        marked_item = QTableWidgetItem("✓" if has_marked else "")
        marked_item.setTextAlignment(Qt.AlignCenter)
        marked_item.setData(Qt.UserRole, ("group", info["id"]))

        number_item = QTableWidgetItem(str(info["id"]))
        count_item = QTableWidgetItem(str(info["count"]))
        size_item = QTableWidgetItem(format_bytes(info["total_size"]))
        folder_item = QTableWidgetItem(folder_name)
        folder_item.setToolTip(info["largest_dir"])

        items = [marked_item, number_item, count_item, size_item, folder_item]
        for col, item in enumerate(items):
            item.setFlags(item.flags() & ~Qt.ItemIsEditable)
            self.group_table.setItem(row, col, item)

        if info["id"] in self._fully_marked_group_ids:
            color = QColor(DANGER_ROW_COLORS.get(self.current_theme, DANGER_ROW_COLORS["dark"]))
            for item in items:
                item.setBackground(color)
        elif info["id"] in self._touched_group_ids:
            color = QColor(TOUCHED_ROW_COLORS.get(self.current_theme, TOUCHED_ROW_COLORS["dark"]))
            for item in items:
                item.setBackground(color)

    def _fill_current_row(self, row, path):
        item = QTableWidgetItem(tr("Wird untersucht: {name}", name=Path(path).name))
        item.setData(Qt.UserRole, ("current", path))
        font = item.font()
        font.setItalic(True)
        item.setFont(font)
        item.setForeground(Qt.gray)
        item.setFlags(item.flags() & ~Qt.ItemIsEditable)
        self.group_table.setItem(row, 0, item)
        self.group_table.setSpan(row, 0, 1, len(GROUP_COLUMNS))

    def _refresh_current_item(self):
        """Aktualisiert nur die 'wird untersucht'-Zeile, ohne die ganze Tabelle neu aufzubauen."""
        at_top = self._current_item_at_top()
        row_count = self.group_table.rowCount()
        if row_count > 0:
            row = 0 if at_top else row_count - 1
            item = self.group_table.item(row, 0)
            if item is not None:
                kind, _value = item.data(Qt.UserRole)
                if kind == "current":
                    item.setText(tr("Wird untersucht: {name}", name=Path(self.current_scan_path).name))
                    item.setData(Qt.UserRole, ("current", self.current_scan_path))
                    now = time.monotonic()
                    if (
                        self.group_table.currentRow() == row
                        and now - self._last_preview_refresh >= self._preview_refresh_interval
                    ):
                        # Updates buendeln, sonst blitzt kurz der leere
                        # Vergleichsbereich auf ("graustreifiger" Flackereffekt).
                        self.scroll_area.setUpdatesEnabled(False)
                        self._clear_cards()
                        self._show_live_preview(self.current_scan_path)
                        self.scroll_area.setUpdatesEnabled(True)
                        self._last_preview_refresh = now
                    return
        if at_top:
            self.group_table.insertRow(0)
            self._fill_current_row(0, self.current_scan_path)
        else:
            new_row = self.group_table.rowCount()
            self.group_table.insertRow(new_row)
            self._fill_current_row(new_row, self.current_scan_path)
        self._last_preview_refresh = time.monotonic()
        # Neu eingefuegte Zeile hatte noch nie eine Auswahl -- ohne dies bleibt
        # der Vergleichsbereich leer, bis irgendwann zufaellig ein _reload_groups()
        # laeuft (kann bei einem frischen Scan ohne bisherige Funde lange dauern).
        # _restore_selection() behandelt sowohl "User war schon auf der
        # current-Zeile" als auch "noch nie etwas ausgewaehlt" korrekt.
        self._restore_selection(self._current_selection_key())

    @staticmethod
    def _row_selection_key(item):
        """Normalisierter Schluessel fuer den Zeilenabgleich vor/nach einem
        Neuaufbau. Bei der 'wird untersucht'-Zeile bewusst OHNE den Dateipfad --
        der wechselt bei jeder neuen Datei, ein Vergleich darauf wuerde die
        Auswahl bei jedem Reload verlieren, sobald eine neue Gruppe gefunden
        wird und sich die Zeilenposition verschiebt (genau das gemeldete
        Verhalten: Live-Vorschau bleibt leer/springt weg)."""
        if item is None:
            return None
        kind, value = item.data(Qt.UserRole)
        return ("current",) if kind == "current" else (kind, value)

    def _current_selection_key(self):
        row = self.group_table.currentRow()
        if row < 0:
            return None
        return self._row_selection_key(self.group_table.item(row, 0))

    def _restore_selection(self, key, fallback_row=0):
        target_row = None
        if key is not None:
            for row in range(self.group_table.rowCount()):
                item = self.group_table.item(row, 0)
                if self._row_selection_key(item) == key:
                    target_row = row
                    break
        if target_row is None and self.group_table.rowCount() > 0:
            # Die zuvor ausgewaehlte Gruppe existiert nicht mehr (z.B. gerade
            # abgelehnt oder durch Loeschen auf 1 Bild geschrumpft) -- an
            # derselben Position weitermachen (die naechste Zeile rutscht nach),
            # nicht immer zurueck auf die erste Zeile springen.
            target_row = min(fallback_row, self.group_table.rowCount() - 1)

        if target_row is None:
            self._clear_cards()
            self.current_group_id = None
            return

        self.group_table.setCurrentCell(target_row, 0)
        # setCurrentCell() loest currentCellChanged NICHT zuverlaessig aus, wenn
        # Qt den "aktuelle Zelle"-Zeiger schon waehrend setRowCount() (mit noch
        # blockierten Signalen) intern auf dieselbe Position verschoben hat --
        # z.B. wenn die vorher ausgewaehlte Gruppe gerade entfernt wurde. Deshalb
        # hier zusaetzlich explizit synchronisieren, statt uns auf das Signal zu verlassen.
        self._on_group_selected(target_row)

    def _clear_cards(self):
        # hide() VOR setParent(None): ein sichtbares Widget, dem man den Parent
        # entzieht, wird von Qt sofort als eigenstaendiges Top-Level-Fenster
        # behandelt und kurz aufgeblitzt, bevor deleteLater() greift. hide()
        # verhindert das. takeAt() + deleteLater() zerstoert das Widget danach
        # wirklich (statt es nur zu verwaisen), sonst haeufen sich native
        # Fenster-Handles an.
        for i in reversed(range(self.cards_layout.count())):
            item = self.cards_layout.takeAt(i)
            widget = item.widget() if item else None
            if widget:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()
        self.image_cards.clear()

    def _show_live_preview(self, path):
        card = LivePreviewCard(path)
        self.cards_layout.addWidget(card)

    def _set_group_actions_enabled(self, enabled):
        self.delete_marked_btn.setEnabled(enabled)
        self.rename_marked_btn.setEnabled(enabled)
        self.move_marked_btn.setEnabled(enabled)
        self.bulk_metadata_btn.setEnabled(enabled)
        self.clear_marks_btn.setEnabled(enabled)
        self.reject_group_btn.setEnabled(enabled)
        self.skip_group_btn.setEnabled(enabled)

    def _on_group_selected(self, current_row, _current_col=0, _previous_row=0, _previous_col=0):
        # Updates waehrend des Leeren+Neuaufbaus buendeln, sonst blitzt kurz der
        # leere Vergleichsbereich auf (gemeldet als "graustreifiger Hintergrund").
        self.scroll_area.setUpdatesEnabled(False)
        try:
            self._clear_cards()

            if current_row < 0:
                self.current_group_id = None
                return

            item = self.group_table.item(current_row, 0)
            if item is None:
                self.current_group_id = None
                return

            kind, value = item.data(Qt.UserRole)

            if kind == "current":
                self.current_group_id = None
                self._set_group_actions_enabled(False)
                self._show_live_preview(value)
                return

            self._set_group_actions_enabled(True)
            group_id = value
            self.current_group_id = group_id
            # KEIN marked_file_ids.clear() mehr: Markierungen sollen gruppenuebergreifend
            # erhalten bleiben, damit man mehrere Gruppen durchgehen, markieren und erst
            # am Ende gesammelt loeschen/umbenennen/verschieben kann.

            self._card_load_generation += 1
            files = self.db.get_group_files(group_id)
            self._load_card_batch(group_id, files, 0, self._card_load_generation)
        finally:
            self.scroll_area.setUpdatesEnabled(True)

    def _load_card_batch(self, group_id, files, start_index, generation):
        # generation-Pruefung: falls der User inzwischen eine andere Gruppe
        # ausgewaehlt (oder reset/reload passiert ist), bricht dieser veraltete
        # Nachlade-Vorgang hier ab, statt Karten in die falsche/verworfene
        # Gruppe zu haengen.
        if generation != self._card_load_generation:
            return
        end_index = min(start_index + CARD_BATCH_SIZE, len(files))
        for file_row in files[start_index:end_index]:
            card = ImageCard(file_row, file_row["distance"], file_row["id"] in self.marked_file_ids)
            card.mark_toggled.connect(self._on_mark_toggled)
            card.keep_only.connect(self._on_keep_only)
            card.open_viewer_requested.connect(self._open_image_viewer)
            card.folder_mark_toggle_requested.connect(self._toggle_folder_marks)
            card.rename_requested.connect(self._rename_single_file)
            card.metadata_requested.connect(self._edit_metadata)
            card.open_folder_requested.connect(self._open_source_folder)
            self.cards_layout.addWidget(card)
            self.image_cards[file_row["id"]] = card
        if end_index < len(files):
            QTimer.singleShot(0, lambda: self._load_card_batch(group_id, files, end_index, generation))

    def _refresh_current_selection(self):
        row = self.group_table.currentRow()
        self._on_group_selected(row)

    def _on_group_cell_clicked(self, row, column):
        # Klick auf die "M"-Spalte einer Gruppenzeile: komplette Gruppe auf
        # einmal markieren/entmarkieren, ohne sie erst oeffnen und jedes Bild
        # einzeln anklicken zu muessen. Andere Spalten aendern nur die Auswahl
        # (siehe currentCellChanged), hier passiert nichts zusaetzlich.
        if column != 0:
            return
        item = self.group_table.item(row, 0)
        if item is None:
            return
        kind, value = item.data(Qt.UserRole)
        if kind != "group":
            return
        self._toggle_group_marks(value)

    def _toggle_group_marks(self, group_id):
        # Wie _toggle_folder_marks, nur auf genau eine Gruppe beschraenkt:
        # immer ein sauberer Alles-an/Alles-aus-Wechsel, nie ein gemischter
        # Zustand -- sind bereits ALLE Bilder markiert, entmarkiert der Klick
        # die ganze Gruppe wieder, sonst markiert er die restlichen dazu.
        files = self.db.get_group_files(group_id)
        if not files:
            return
        ids = [f["id"] for f in files]
        all_marked = all(fid in self.marked_file_ids for fid in ids)
        new_state = not all_marked
        if new_state:
            self.marked_file_ids.update(ids)
        else:
            self.marked_file_ids.difference_update(ids)
        self.db.set_marked_bulk(ids, new_state)
        for fid in ids:
            card = self.image_cards.get(fid)
            if card:
                card.set_marked(new_state)

        was_dangerous = group_id in self._fully_marked_group_ids
        self._mark_touched(group_id)
        if new_state and not was_dangerous and group_id in self._fully_marked_group_ids:
            self.statusBar().showMessage(
                tr(
                    "Achtung: Gruppe ist jetzt komplett markiert (rot in der Liste) "
                    "— beim Löschen bliebe dort kein Bild übrig."
                )
            )
        else:
            self._update_status_summary()

    # ---------------- Aktionen ----------------
    def _mark_touched(self, group_id):
        if group_id is None:
            return
        self._touched_group_ids.add(group_id)
        # Alle Bilder der Gruppe markiert = beim Loeschen bliebe dort NICHTS
        # uebrig -- diese Gruppe bekommt statt der normalen Touched-Farbe eine
        # Warnfarbe, unabhaengig davon, wie sie in diesen Zustand kam (einzeln
        # angeklickt, "Ordner de-/markieren" ueber mehrere Gruppen hinweg, ...).
        files = self.db.get_group_files(group_id)
        if files and all(f["id"] in self.marked_file_ids for f in files):
            self._fully_marked_group_ids.add(group_id)
        else:
            self._fully_marked_group_ids.discard(group_id)
        # Bewusst KEIN _reload_groups(): das wuerde ueber currentCellChanged erneut
        # _on_group_selected ausloesen und die gerade gesetzte Markierung sofort
        # wieder ueberschreiben. Nur die betroffene Zeile direkt aktualisieren.
        self._refresh_group_row_visuals(group_id)

    def _find_group_row(self, group_id):
        return self._group_row_index.get(group_id)

    def _refresh_group_row_visuals(self, group_id):
        row = self._find_group_row(group_id)
        if row is None:
            return
        files = self.db.get_group_files(group_id)
        has_marked = any(f["id"] in self.marked_file_ids for f in files)
        marked_item = self.group_table.item(row, 0)
        if marked_item is not None:
            marked_item.setText("✓" if has_marked else "")
        if group_id in self._fully_marked_group_ids:
            color = QColor(DANGER_ROW_COLORS.get(self.current_theme, DANGER_ROW_COLORS["dark"]))
            for col in range(self.group_table.columnCount()):
                cell = self.group_table.item(row, col)
                if cell:
                    cell.setBackground(color)
        elif group_id in self._touched_group_ids:
            color = QColor(TOUCHED_ROW_COLORS.get(self.current_theme, TOUCHED_ROW_COLORS["dark"]))
            for col in range(self.group_table.columnCount()):
                cell = self.group_table.item(row, col)
                if cell:
                    cell.setBackground(color)

    def _recolor_all_touched(self):
        touched_color = QColor(TOUCHED_ROW_COLORS.get(self.current_theme, TOUCHED_ROW_COLORS["dark"]))
        danger_color = QColor(DANGER_ROW_COLORS.get(self.current_theme, DANGER_ROW_COLORS["dark"]))
        for row in range(self.group_table.rowCount()):
            item = self.group_table.item(row, 0)
            if item is None:
                continue
            kind, value = item.data(Qt.UserRole)
            if kind != "group":
                continue
            if value in self._fully_marked_group_ids:
                color = danger_color
            elif value in self._touched_group_ids:
                color = touched_color
            else:
                continue
            for col in range(self.group_table.columnCount()):
                cell = self.group_table.item(row, col)
                if cell:
                    cell.setBackground(color)

    def _select_next_row(self):
        next_row = self.group_table.currentRow() + 1
        if next_row < self.group_table.rowCount():
            self.group_table.setCurrentCell(next_row, 0)

    def _on_mark_toggled(self, file_id, checked):
        if checked:
            self.marked_file_ids.add(file_id)
        else:
            self.marked_file_ids.discard(file_id)
        self.db.set_marked(file_id, checked)
        self._mark_touched(self.current_group_id)
        self._update_status_summary()

    def _on_keep_only(self, keep_file_id):
        for file_id, card in self.image_cards.items():
            card.set_marked(file_id != keep_file_id)
        self._mark_touched(self.current_group_id)
        self._update_status_summary()
        self._select_next_row()

    def _open_image_viewer(self, file_id):
        if self.current_group_id is None:
            return
        file_rows = self.db.get_group_files(self.current_group_id)
        index = next((i for i, r in enumerate(file_rows) if r["id"] == file_id), 0)
        viewer = ImageViewerWindow(self, file_rows, index, self.current_group_id)
        self._open_viewers.append(viewer)
        viewer.show()

    def _marked_rows_sorted_by_size(self):
        # Markierungen koennen mittlerweile mehrere Gruppen umspannen (nicht nur die
        # gerade sichtbaren Karten), daher hier direkt aus der DB laden statt aus
        # self.image_cards -- und wie ueberall sonst groesste Datei zuerst.
        rows = [self.db.get_file(fid) for fid in self.marked_file_ids]
        rows = [r for r in rows if r is not None]
        rows.sort(key=lambda r: r["size"] or 0, reverse=True)
        return rows

    def _delete_marked(self):
        if not self.marked_file_ids:
            QMessageBox.information(self, "FotoDuplimat", tr("Keine Bilder markiert."))
            return
        if self._fully_marked_group_ids:
            # Bei mindestens einer Gruppe sind ALLE Bilder markiert -- dort wuerde
            # kein einziges Bild uebrig bleiben. Staerkere Warnung, Standard-Knopf
            # auf "Nein", damit ein versehentliches Enter nicht durchrutscht.
            reply = QMessageBox.warning(
                self, "FotoDuplimat",
                tr(
                    "Achtung: Bei {n} Gruppe(n) sind ALLE Bilder markiert — dort würde "
                    "kein Bild übrig bleiben.\n\nTrotzdem {count} Datei(en) in den "
                    "Papierkorb verschieben?",
                    n=len(self._fully_marked_group_ids), count=len(self.marked_file_ids),
                ),
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
            )
        else:
            reply = QMessageBox.question(
                self, "FotoDuplimat",
                tr("{n} Datei(en) in den Papierkorb verschieben?", n=len(self.marked_file_ids)),
            )
        if reply != QMessageBox.Yes:
            return
        errors = []
        for file_id in list(self.marked_file_ids):
            file_row = self.db.get_file(file_id)
            path = Path(file_row["path"])
            if path.exists():
                try:
                    send2trash(str(path))
                except OSError as exc:
                    errors.append(f"{path.name}: {exc}")
            self.db.set_file_status(file_id, "deleted")
            self.db.remove_file_from_groups(file_id)
        for gid in self.db.prune_undersized_groups():
            self._touched_group_ids.discard(gid)
            self._fully_marked_group_ids.discard(gid)
        if errors:
            QMessageBox.warning(
                self, "FotoDuplimat",
                tr(
                    "{n} Datei(en) konnten nicht in den Papierkorb verschoben werden "
                    "(in der App trotzdem als gelöscht markiert):\n{errors}",
                    n=len(errors), errors="\n".join(errors),
                ),
            )
        # Marked-Flag auch fuer die geloeschten Dateien selbst zuruecksetzen -- sonst
        # wuerden sie nach einem Neustart (obwohl geloescht, aber wie gewohnt als Karte
        # sichtbar) wieder faelschlich als "markiert" erscheinen.
        self.db.set_marked_bulk(list(self.marked_file_ids), False)
        self.marked_file_ids.clear()
        self._finish_group_review()

    def _rename_marked(self):
        if not self.marked_file_ids:
            QMessageBox.information(self, "FotoDuplimat", tr("Keine Bilder markiert."))
            return
        rows = self._marked_rows_sorted_by_size()
        if not self._run_rename_dialog(rows):
            return
        self.db.set_marked_bulk(list(self.marked_file_ids), False)
        self.marked_file_ids.clear()
        self._refresh_current_selection()

    def _rename_single_file(self, file_id):
        # Vom "Weitere Aktionen"-Menue einer einzelnen Bildkarte -- nutzt denselben
        # Dialog/dieselbe Umbenenn-Logik wie "Markierte umbenennen", aber ohne die
        # globalen Markierungen anzufassen.
        row = self.db.get_file(file_id)
        if row is None:
            return
        if self._run_rename_dialog([row]):
            self._refresh_current_selection()

    def _run_rename_dialog(self, rows) -> bool:
        """Zeigt den Umbenennen-Dialog fuer die uebergebenen Datei-Zeilen und
        fuehrt bei Bestaetigung die tatsaechliche Umbenennung aus. Gibt zurueck,
        ob der Dialog bestaetigt wurde (unabhaengig von einzelnen Datei-Fehlern)."""
        dialog = RenameDialog(rows, self.db, self)
        if dialog.exec() != QDialog.Accepted:
            return False
        errors = []
        for file_id, old_path, new_path in dialog.get_plan():
            if old_path == new_path:
                continue
            try:
                Path(old_path).rename(new_path)
                self.db.update_file_path(file_id, new_path)
            except OSError as exc:
                errors.append(f"{Path(old_path).name}: {exc}")
        if errors:
            QMessageBox.warning(
                self, "FotoDuplimat",
                tr("Einige Dateien konnten nicht umbenannt werden:\n{errors}", errors="\n".join(errors)),
            )
        return True

    def _toggle_folder_marks(self, file_id):
        # Wirkt bewusst UEBER die aktuell angezeigte Gruppe hinaus: ein Ordner
        # kann mehrere, voneinander getrennte Dublettencluster enthalten (z.B.
        # mehrere Serienbilder eines Ereignisses, die je nach Aehnlichkeit in
        # unterschiedliche Gruppen fallen) -- "alle Bilder dieses Ordners" soll
        # dann wirklich ALLE erfassen, nicht nur die der gerade sichtbaren Gruppe.
        # Immer ein sauberer Alles-an/Alles-aus-Wechsel, nie ein gemischter Zustand.
        row = self.db.get_file(file_id)
        if row is None:
            return
        folder = str(Path(row["path"]).parent)
        matches = self.db.get_group_member_files_in_folder(folder)
        if not matches:
            return
        all_marked = all(m["file_id"] in self.marked_file_ids for m in matches)
        new_state = not all_marked
        affected_groups = set()
        for m in matches:
            fid = m["file_id"]
            if new_state:
                self.marked_file_ids.add(fid)
            else:
                self.marked_file_ids.discard(fid)
            card = self.image_cards.get(fid)
            if card:
                card.set_marked(new_state)
            affected_groups.add(m["group_id"])
        self.db.set_marked_bulk([m["file_id"] for m in matches], new_state)

        newly_dangerous = 0
        for gid in affected_groups:
            was_dangerous = gid in self._fully_marked_group_ids
            self._mark_touched(gid)
            if not was_dangerous and gid in self._fully_marked_group_ids:
                newly_dangerous += 1

        if newly_dangerous:
            self.statusBar().showMessage(
                tr(
                    "Achtung: {n} Gruppe(n) sind jetzt komplett markiert (rot in der Liste) "
                    "— beim Löschen bliebe dort kein Bild übrig.",
                    n=newly_dangerous,
                )
            )
        else:
            self._update_status_summary()

    def _open_source_folder(self, file_id):
        # Oeffnet den Windows-Explorer im Quellordner der Datei -- existiert sie
        # noch, wird sie dort direkt markiert ausgewaehlt (wie "Explorer /select"
        # das vorsieht); bei einer bereits geloeschten, aber laut Projektkonvention
        # weiterhin sichtbaren Datei (siehe get_group_files ohne Status-Filter)
        # wird ersatzweise nur der (noch existierende) Ordner geoeffnet.
        row = self.db.get_file(file_id)
        if row is None:
            return
        path = Path(row["path"])
        try:
            if path.exists():
                subprocess.run(["explorer", f"/select,{path}"])
            elif path.parent.is_dir():
                os.startfile(str(path.parent))
        except OSError:
            pass

    def _edit_metadata(self, file_id):
        row = self.db.get_file(file_id)
        if row is None:
            return
        dialog = MetadataDialog(row["path"], self.db, self)
        if dialog.exec() != QDialog.Accepted:
            return
        persons = dialog.get_persons()
        locations = dialog.get_locations()
        try:
            write_metadata(row["path"], dialog.get_capture_date(), persons, locations)
        except RuntimeError as exc:
            QMessageBox.warning(
                self, "FotoDuplimat",
                tr("Metadaten konnten nicht geschrieben werden:\n{error}", error=str(exc)),
            )
            return
        # Neu eingegebene Namen fuer die Autovervollstaendigung im naechsten Dialog merken.
        self.db.add_known_persons(persons)
        self.db.add_known_locations(locations)
        card = self.image_cards.get(file_id)
        if card:
            card.refresh_metadata_display()

    def _open_metadata_search(self):
        # Global -- durchsucht ALLE erfassten Dateien, unabhaengig von Gruppen-
        # mitgliedschaft/Ordner. Typischer Ablauf: ein vorlaeufig ueberall
        # gleich eingegebener Platzhaltername wird so gefunden und markiert,
        # danach ueber "Metadaten der Markierten aendern…" korrigiert.
        dialog = MetadataSearchDialog(self.db, self)
        if dialog.exec() != QDialog.Accepted:
            return
        query = dialog.get_query()
        if not query:
            return
        field = dialog.get_field()

        all_files = self.db.get_all_file_paths()
        if not all_files:
            QMessageBox.information(self, "FotoDuplimat", tr("Keine Dateien erfasst."))
            return

        progress = QProgressDialog(
            tr("Metadaten werden durchsucht…"), tr("Abbrechen"), 0, len(all_files), self
        )
        progress.setWindowTitle(tr("Suche läuft"))
        progress.setWindowModality(Qt.WindowModal)
        progress.setMinimumDuration(300)  # kurze Suchen (kleiner Bestand) blitzen nicht sinnlos auf
        progress.setValue(0)

        self._search_and_mark_batch(all_files, 0, field, query, progress, [])

    def _search_and_mark_batch(self, all_files, start_index, field, query, progress, matches):
        BATCH_SIZE = 30
        if progress.wasCanceled():
            progress.close()
            return
        end_index = min(start_index + BATCH_SIZE, len(all_files))
        for file_id, path in all_files[start_index:end_index]:
            meta = read_metadata(path)
            if query in meta[field]:
                matches.append(file_id)
        progress.setValue(end_index)

        if end_index < len(all_files):
            QTimer.singleShot(0, lambda: self._search_and_mark_batch(
                all_files, end_index, field, query, progress, matches
            ))
            return

        progress.close()
        self._finish_metadata_search(query, matches)

    def _finish_metadata_search(self, query, matches):
        if not matches:
            QMessageBox.information(
                self, "FotoDuplimat", tr("Keine Dateien mit „{query}“ gefunden.", query=query)
            )
            return

        self.db.set_marked_bulk(matches, True)
        self.marked_file_ids.update(matches)
        affected_groups = set()
        for file_id in matches:
            affected_groups.update(self.db.get_groups_for_file(file_id))
            card = self.image_cards.get(file_id)
            if card:
                card.set_marked(True)
        for group_id in affected_groups:
            self._mark_touched(group_id)

        self._update_status_summary()
        self.statusBar().showMessage(
            tr("{n} Datei(en) mit „{query}“ gefunden und markiert.", n=len(matches), query=query)
        )

    def _edit_marked_metadata(self):
        # Zeigt die Vereinigung der bei den markierten Dateien bereits
        # vorhandenen Personen/Orte -- unveraendert gelassene Eintraege loesen
        # bewusst KEINE Aktion aus (kein ueberraschendes Verteilen auf Dateien,
        # die den Namen noch nicht hatten). Nur "+X"/Umbenennen/Entfernen wirken.
        if not self.marked_file_ids:
            QMessageBox.information(self, "FotoDuplimat", tr("Keine Bilder markiert."))
            return
        file_ids = list(self.marked_file_ids)
        paths = [self.db.get_file(fid)["path"] for fid in file_ids if self.db.get_file(fid)]
        dialog = BulkMetadataDialog(paths, self.db, self)
        if dialog.exec() != QDialog.Accepted:
            return
        capture_date = dialog.get_capture_date() if dialog.wants_date_set() else None
        person_changes = dialog.get_person_changes()
        location_changes = dialog.get_location_changes()
        if capture_date is None and not any(person_changes) and not any(location_changes):
            return

        # Batch-weise ueber QTimer statt in einer Schleife: bei vielen markierten
        # Dateien (z.B. nach "Ordner de-/markieren" ueber hunderte Gruppen) wuerde
        # eine synchrone Schleife die GUI sonst spuerbar einfrieren.
        self.bulk_metadata_btn.setEnabled(False)
        self._apply_bulk_metadata_batch(file_ids, 0, capture_date, person_changes, location_changes, [])

    @staticmethod
    def _apply_tag_changes(current, to_add, to_remove, to_rename):
        """Wendet Entfernen/Umbenennen/Hinzufuegen auf EINE Datei-eigene Liste an.
        Gibt None zurueck, wenn sich nichts aendert -- write_metadata() laesst
        das Feld dann unangetastet, statt es mit einer identischen Liste neu
        zu schreiben."""
        result = list(current)
        changed = False
        if to_remove:
            filtered = [x for x in result if x not in to_remove]
            if filtered != result:
                result = filtered
                changed = True
        for old, new in to_rename:
            if old in result:
                result = [new if x == old else x for x in result]
                changed = True
        if to_rename:
            deduped = list(dict.fromkeys(result))  # Umbenennung kann auf vorhandenen Namen treffen
            if deduped != result:
                result = deduped
        for name in to_add:
            if name not in result:
                result.append(name)
                changed = True
        return result if changed else None

    def _apply_bulk_metadata_batch(self, file_ids, start_index, capture_date, person_changes, location_changes, errors):
        BATCH_SIZE = 20
        add_persons, remove_persons, rename_persons = person_changes
        add_locations, remove_locations, rename_locations = location_changes
        end_index = min(start_index + BATCH_SIZE, len(file_ids))
        for file_id in file_ids[start_index:end_index]:
            row = self.db.get_file(file_id)
            if row is None:
                continue
            try:
                persons = None
                locations = None
                if any(person_changes) or any(location_changes):
                    existing = read_metadata(row["path"])
                    if any(person_changes):
                        persons = self._apply_tag_changes(
                            existing["persons"], add_persons, remove_persons, rename_persons
                        )
                    if any(location_changes):
                        locations = self._apply_tag_changes(
                            existing["locations"], add_locations, remove_locations, rename_locations
                        )
                write_metadata(row["path"], capture_date, persons, locations)
                card = self.image_cards.get(file_id)
                if card:
                    card.refresh_metadata_display()
            except RuntimeError as exc:
                errors.append(f"{Path(row['path']).name}: {exc}")

        if end_index < len(file_ids):
            self.statusBar().showMessage(
                tr("Metadaten werden aktualisiert… {done}/{total}", done=end_index, total=len(file_ids))
            )
            QTimer.singleShot(0, lambda: self._apply_bulk_metadata_batch(
                file_ids, end_index, capture_date, person_changes, location_changes, errors
            ))
            return

        self.bulk_metadata_btn.setEnabled(self.current_group_id is not None)
        if add_persons:
            self.db.add_known_persons(add_persons)
        if rename_persons:
            self.db.add_known_persons([new for _old, new in rename_persons])
        if add_locations:
            self.db.add_known_locations(add_locations)
        if rename_locations:
            self.db.add_known_locations([new for _old, new in rename_locations])

        if errors:
            QMessageBox.warning(
                self, "FotoDuplimat",
                tr("Bei einigen Dateien konnten die Metadaten nicht geschrieben werden:\n{errors}",
                   errors="\n".join(errors)),
            )
        else:
            self.statusBar().showMessage(tr("Metadaten für {n} Datei(en) aktualisiert.", n=len(file_ids)))

    def _clear_all_marks(self):
        # Wirkt bewusst gruppenuebergreifend (wie "Ordner de-/markieren"), nicht
        # nur auf die aktuell sichtbare Gruppe -- Markierungen koennen laengst
        # ueber viele Gruppen verteilt sein (z.B. nach mehrfacher Ordner-Massen-
        # markierung), und "aufheben" soll dann konsequenterweise auch alle erfassen.
        if not self.marked_file_ids:
            QMessageBox.information(self, "FotoDuplimat", tr("Keine Bilder markiert."))
            return
        count = len(self.marked_file_ids)
        affected_groups = set()
        for file_id in self.marked_file_ids:
            affected_groups.update(self.db.get_groups_for_file(file_id))

        self.marked_file_ids.clear()
        self.db.clear_all_marks()
        for card in self.image_cards.values():
            card.set_marked(False)
        for group_id in affected_groups:
            self._mark_touched(group_id)

        self._update_status_summary()
        self.statusBar().showMessage(tr("{n} Markierung(en) aufgehoben.", n=count))

    def _move_marked(self):
        if not self.marked_file_ids:
            QMessageBox.information(self, "FotoDuplimat", tr("Keine Bilder markiert."))
            return
        target_dir = QFileDialog.getExistingDirectory(self, tr("Zielordner wählen"))
        if not target_dir:
            return
        errors = []
        for file_id in list(self.marked_file_ids):
            file_row = self.db.get_file(file_id)
            old_path = Path(file_row["path"])
            new_path = Path(target_dir) / old_path.name
            try:
                shutil.move(str(old_path), str(new_path))
                self.db.update_file_path(file_id, str(new_path))
            except OSError as exc:
                errors.append(f"{old_path.name}: {exc}")
        if errors:
            QMessageBox.warning(
                self, "FotoDuplimat",
                tr("Einige Dateien konnten nicht verschoben werden:\n{errors}", errors="\n".join(errors)),
            )
        self.db.set_marked_bulk(list(self.marked_file_ids), False)
        self.marked_file_ids.clear()
        self._refresh_current_selection()

    def _reject_group(self):
        if self.current_group_id is None:
            return
        files = self.db.get_group_files(self.current_group_id)
        ids = [f["id"] for f in files]
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                self.db.reject_pair(ids[i], ids[j])
        self.db.mark_group_reviewed(self.current_group_id)

        # Markierungen INNERHALB dieser Gruppe loesen -- die Gruppe verschwindet
        # gleich aus der Liste, eine bestehen bleibende Markierung waere dann
        # weder sichtbar noch sinnvoll (Datei war ja doch kein Duplikat). Andere,
        # gruppenuebergreifend gesetzte Markierungen bleiben unangetastet.
        newly_unmarked = [fid for fid in ids if fid in self.marked_file_ids]
        if newly_unmarked:
            self.db.set_marked_bulk(newly_unmarked, False)
            self.marked_file_ids.difference_update(newly_unmarked)
        self._touched_group_ids.discard(self.current_group_id)
        self._fully_marked_group_ids.discard(self.current_group_id)

        self._finish_group_review()

    def _skip_group(self):
        self._select_next_row()

    def _finish_group_review(self):
        self._reload_groups()
        if self.current_group_id is not None:
            return
        if self.group_table.rowCount() > 0:
            self.group_table.setCurrentCell(0, 0)

    # ---------------- Layout-Persistenz (Spaltenbreiten, Splitter-Position) ----------------
    def showEvent(self, event):
        super().showEvent(event)
        if not self._did_restore_layout:
            # Muss NACH dem ersten echten Layout-Pass laufen, sonst rechnet
            # QSplitter.restoreState() die gespeicherten Pixelwerte auf eine noch
            # nicht realisierte (zu kleine) Fenstergroesse um und verzerrt sie.
            self._restore_layout_state()
            self._did_restore_layout = True

    def _save_layout_state(self):
        splitter_state = bytes(self.splitter.saveState().toBase64()).decode("ascii")
        self.db.set_setting("splitter_state", splitter_state)
        header_state = bytes(self.group_table.horizontalHeader().saveState().toBase64()).decode("ascii")
        self.db.set_setting("group_table_header_state", header_state)

    def _restore_layout_state(self):
        splitter_state = self.db.get_setting("splitter_state")
        if splitter_state:
            self.splitter.restoreState(QByteArray.fromBase64(splitter_state.encode("ascii")))
        header_state = self.db.get_setting("group_table_header_state")
        if header_state:
            self.group_table.horizontalHeader().restoreState(QByteArray.fromBase64(header_state.encode("ascii")))

    def closeEvent(self, event):
        if self.scan_worker and self.scan_worker.isRunning():
            self.scan_worker.stop()
            self.statusBar().showMessage(tr("Beende laufenden Scan sauber…"))
            self.setEnabled(False)
            # Bewusst ohne Timeout: erst wenn Hash-Thread + Worker-Prozesse wirklich
            # beendet sind, wird das Fenster geschlossen. Sonst koennen verwaiste
            # Prozesse Dateien im Quellordner blockieren.
            self.scan_worker.wait()
        self._save_layout_state()
        self.db.close()
        super().closeEvent(event)
