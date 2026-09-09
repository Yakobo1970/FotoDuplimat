from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QFrame, QLabel, QMenu, QPushButton, QToolButton, QVBoxLayout,
)

from engine.formatting import format_bytes
from engine.metadata import read_metadata
from gui.widgets.pixmap_loader import load_pixmap
from i18n import tr


class _ClickableThumbLabel(QLabel):
    """QLabel meldet Klicks standardmaessig nicht an den Elternwidget -- dieser
    winzige Wrapper macht das Vorschaubild doppelklick- und mausrad-klickbar."""

    double_clicked = Signal()
    middle_clicked = Signal()

    def mouseDoubleClickEvent(self, event):
        self.double_clicked.emit()
        super().mouseDoubleClickEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MiddleButton:
            self.middle_clicked.emit()
            event.accept()
            return
        super().mousePressEvent(event)


class ImageCard(QFrame):
    """Eine Bildkarte im Vergleichsbereich, angelehnt an VisiPics' Treffer-Ansicht."""

    mark_toggled = Signal(int, bool)
    keep_only = Signal(int)
    open_viewer_requested = Signal(int)
    folder_mark_toggle_requested = Signal(int)
    rename_requested = Signal(int)
    metadata_requested = Signal(int)
    open_folder_requested = Signal(int)

    THUMB_SIZE = 220

    def __init__(self, file_row, distance, initial_marked=False, parent=None):
        super().__init__(parent)
        self.file_id = file_row["id"]
        self.path = file_row["path"]
        self.file_row = file_row
        self.distance = distance
        self.setFrameShape(QFrame.StyledPanel)
        self.setFixedWidth(self.THUMB_SIZE + 24)

        layout = QVBoxLayout(self)

        self.thumb_label = _ClickableThumbLabel()
        self.thumb_label.setFixedSize(self.THUMB_SIZE, self.THUMB_SIZE)
        self.thumb_label.setAlignment(Qt.AlignCenter)
        self.thumb_label.setStyleSheet("background:#1e1e1e; border:1px solid #444;")
        self.thumb_label.setCursor(Qt.PointingHandCursor)
        self.thumb_label.setToolTip(tr("Doppelklick zum Zoomen · Mausrad-Klick zum Markieren"))
        self.thumb_label.double_clicked.connect(lambda: self.open_viewer_requested.emit(self.file_id))
        self.thumb_label.middle_clicked.connect(
            lambda: self.mark_checkbox.setChecked(not self.mark_checkbox.isChecked())
        )
        pixmap = load_pixmap(self.path)
        if not pixmap.isNull():
            pixmap = pixmap.scaled(
                self.THUMB_SIZE, self.THUMB_SIZE, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            self.thumb_label.setPixmap(pixmap)
        else:
            self.thumb_label.setText(tr("Vorschau\nnicht verfügbar"))
        layout.addWidget(self.thumb_label)

        self.general_info_label = QLabel(self._build_general_info_text())
        self.general_info_label.setWordWrap(True)
        layout.addWidget(self.general_info_label)

        divider = QFrame()
        divider.setFrameShape(QFrame.HLine)
        divider.setFrameShadow(QFrame.Sunken)
        layout.addWidget(divider)

        self.metadata_info_label = QLabel(self._build_metadata_info_text())
        self.metadata_info_label.setWordWrap(True)
        layout.addWidget(self.metadata_info_label)

        # Kein hartkodiertes Grau mehr: die Pfadangabe erbt die normale
        # Theme-Textfarbe (in Dunkel damit hell/weiss, in Hell dunkel lesbar).
        path_label = QLabel(str(Path(self.path).parent))
        path_label.setWordWrap(True)
        path_label.setToolTip(self.path)
        path_label.setStyleSheet("font-size: 10px;")
        layout.addWidget(path_label)

        self.mark_checkbox = QCheckBox(tr("Markieren"))
        self.mark_checkbox.setChecked(initial_marked)  # vor dem Verbinden setzen, kein Signal beim Aufbau
        self.mark_checkbox.toggled.connect(lambda checked: self.mark_toggled.emit(self.file_id, checked))
        layout.addWidget(self.mark_checkbox)

        keep_btn = QPushButton(tr("Nur dieses behalten"))
        keep_btn.clicked.connect(lambda: self.keep_only.emit(self.file_id))
        layout.addWidget(keep_btn)

        more_btn = QToolButton()
        more_btn.setText(tr("Weitere Aktionen…"))
        more_btn.setPopupMode(QToolButton.InstantPopup)
        more_menu = QMenu(more_btn)
        more_menu.addAction(
            tr("Alle Bilder dieses Ordners de-/markieren"),
            lambda: self.folder_mark_toggle_requested.emit(self.file_id),
        )
        more_menu.addAction(tr("Bild umbenennen…"), lambda: self.rename_requested.emit(self.file_id))
        more_menu.addAction(tr("Metadaten anpassen…"), lambda: self.metadata_requested.emit(self.file_id))
        more_menu.addAction(tr("Quellordner öffnen"), lambda: self.open_folder_requested.emit(self.file_id))
        more_btn.setMenu(more_menu)
        layout.addWidget(more_btn)

        layout.addStretch(1)

    def set_marked(self, marked: bool):
        self.mark_checkbox.setChecked(marked)

    def refresh_metadata_display(self):
        """Liest Aufnahmedatum/Personen/Orte neu von der Datei und aktualisiert
        nur den Metadaten-Block -- nach dem Bearbeiten der Metadaten, ohne die
        ganze Gruppe (und damit alle anderen Karten) neu aufzubauen."""
        self.metadata_info_label.setText(self._build_metadata_info_text())

    def _build_general_info_text(self) -> str:
        # Dateiname/Groesse/Dateisystem-Datum/Distanz -- unabhaengig von den
        # EXIF-Metadaten, aendert sich nie durchs Bearbeiten der Metadaten.
        return (
            f"{Path(self.path).name}\n"
            f"{self.file_row['width']}×{self.file_row['height']}  ·  {format_bytes(self.file_row['size'])}\n"
            f"{self._fmt_date(self.file_row['mtime'])}\n"
            f"{tr('Distanz zur Referenz: {d}', d=self.distance)}"
        )

    def _build_metadata_info_text(self) -> str:
        meta = read_metadata(self.path)
        return (
            f"{tr('Aufnahmedatum:')} {self._fmt_optional_date(meta['capture_date'])}\n"
            f"{tr('Personen:')} {self._fmt_tag_list(meta['persons'])}\n"
            f"{tr('Orte:')} {self._fmt_tag_list(meta['locations'])}"
        )

    @staticmethod
    def _fmt_date(mtime):
        try:
            return datetime.fromtimestamp(mtime).strftime("%d.%m.%Y %H:%M")
        except Exception:
            return "-"

    @staticmethod
    def _fmt_optional_date(dt):
        return dt.strftime("%d.%m.%Y %H:%M") if dt else tr("— keine Angabe —")

    @staticmethod
    def _fmt_tag_list(items):
        # Immer eine Zeile reservieren (auch ohne Eintraege) -- sonst springt die
        # Kartenhoehe je nach Bild unterschiedlich stark, was neben anderen Karten
        # in derselben Reihe unruhig wirkt. Alphabetisch, unabhaengig von der
        # Reihenfolge, in der die Namen urspruenglich eingetragen wurden.
        return ", ".join(sorted(items, key=str.casefold)) if items else tr("— keine Angabe —")
