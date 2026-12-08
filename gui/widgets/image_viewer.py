from pathlib import Path

from PySide6.QtCore import Qt, QRectF, Signal
from PySide6.QtGui import QKeySequence, QPainter, QShortcut
from PySide6.QtWidgets import (
    QCheckBox, QGraphicsScene, QGraphicsView, QHBoxLayout, QLabel,
    QPushButton, QVBoxLayout, QWidget,
)

from engine.formatting import format_bytes
from gui.widgets.pixmap_loader import load_pixmap
from i18n import tr

ZOOM_FACTOR = 1.15
ZOOM_MIN = 0.05
ZOOM_MAX = 20.0


class ZoomableGraphicsView(QGraphicsView):
    """Mausrad zoomt; bei gehaltener rechter Maustaste wird das Rad stattdessen
    zum Wechseln des Bildes an das Elternfenster weitergereicht (per Signal),
    damit der aktuelle Bildausschnitt beim Weiterspulen erhalten bleibt."""

    image_switch_requested = Signal(int)  # +1 naechstes, -1 vorheriges
    mark_toggle_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorUnderMouse)
        self.setRenderHint(QPainter.SmoothPixmapTransform)
        self._right_button_down = False

    def wheelEvent(self, event):
        if self._right_button_down:
            direction = 1 if event.angleDelta().y() < 0 else -1
            self.image_switch_requested.emit(direction)
            event.accept()
            return
        factor = ZOOM_FACTOR if event.angleDelta().y() > 0 else 1 / ZOOM_FACTOR
        current_scale = self.transform().m11()
        new_scale = current_scale * factor
        if ZOOM_MIN <= new_scale <= ZOOM_MAX:
            self.scale(factor, factor)
        event.accept()

    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton:
            self._right_button_down = True
            event.accept()
            return
        if event.button() == Qt.MiddleButton:
            self.mark_toggle_requested.emit()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.RightButton:
            self._right_button_down = False
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def contextMenuEvent(self, event):
        # Rechtsklick ist fuer das Bild-Wechseln reserviert, kein Kontextmenue.
        event.accept()


class ImageViewerWindow(QWidget):
    """Freistehendes, frei skalierbares Zoom-Fenster fuer ein Bild aus einer
    Treffergruppe. Rechtsklick+Rad, die Knoepfe "<" / ">" neben dem Bildzaehler
    oder die Cursortasten links/rechts blaettern durch die Gruppe, wobei Zoom und
    Bildausschnitt erhalten bleiben."""

    def __init__(self, main_window, file_rows, start_index, group_id, parent=None):
        super().__init__(parent)
        self.setWindowFlag(Qt.Window)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.main_window = main_window
        self.file_rows = file_rows
        self.index = start_index
        self.group_id = group_id
        self._did_initial_fit = False
        self.resize(1000, 750)

        outer = QHBoxLayout(self)

        self.view = ZoomableGraphicsView()
        self.scene = QGraphicsScene(self)
        self.view.setScene(self.scene)
        self.view.image_switch_requested.connect(self.switch_image)
        self.view.mark_toggle_requested.connect(self._toggle_mark)
        outer.addWidget(self.view, stretch=1)

        side = QVBoxLayout()
        side.setSpacing(8)

        self.info_label = QLabel()
        self.info_label.setWordWrap(True)
        side.addWidget(self.info_label)

        # "<  Bild x von y  >": Linksklick wechselt wie Rechtsklick+Mausrad.
        nav_row = QHBoxLayout()
        self.prev_btn = self._make_nav_button("<", tr("Vorheriges Bild"), -1)
        self.counter_label = QLabel()
        self.counter_label.setAlignment(Qt.AlignCenter)
        self.next_btn = self._make_nav_button(">", tr("Nächstes Bild"), 1)
        nav_row.addWidget(self.prev_btn)
        nav_row.addWidget(self.counter_label, stretch=1)
        nav_row.addWidget(self.next_btn)
        side.addLayout(nav_row)

        self.mark_checkbox = QCheckBox(tr("Markieren"))
        self.mark_checkbox.toggled.connect(self._on_mark_toggled)
        side.addWidget(self.mark_checkbox)

        keep_btn = QPushButton(tr("Nur dieses behalten"))
        keep_btn.clicked.connect(self._on_keep_only)
        side.addWidget(keep_btn)

        side.addStretch(1)

        hint = QLabel(tr(
            "Mausrad: Zoom · Bild wechseln: Rechtsklick + Mausrad, < / > oder Cursortasten ←/→ · "
            "Mausrad-Klick: Markieren"
        ))
        hint.setWordWrap(True)
        hint.setStyleSheet("font-size: 10px; color: #888;")
        side.addWidget(hint)

        side_container = QWidget()
        side_container.setLayout(side)
        side_container.setFixedWidth(220)
        outer.addWidget(side_container)

        # QShortcut statt keyPressEvent: der Grafik-Ansicht gehoeren die Cursortasten sonst
        # zum Scrollen (wirkungslos, solange das Bild nicht groesser als der Ausschnitt ist).
        for key, direction in ((Qt.Key_Left, -1), (Qt.Key_Right, 1)):
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(lambda d=direction: self.switch_image(d))

        self._load_current(reset_view=True)

    def _make_nav_button(self, text, tooltip, direction):
        button = QPushButton(text)
        button.setFixedWidth(30)
        button.setToolTip(tooltip)
        button.setFocusPolicy(Qt.NoFocus)
        button.clicked.connect(lambda: self.switch_image(direction))
        button.setEnabled(len(self.file_rows) > 1)
        return button

    def showEvent(self, event):
        super().showEvent(event)
        if not self._did_initial_fit:
            self._fit_to_view()
            self._did_initial_fit = True

    def _fit_to_view(self):
        if not self.scene.sceneRect().isEmpty():
            self.view.resetTransform()
            self.view.fitInView(self.scene.sceneRect(), Qt.KeepAspectRatio)

    def _current_row(self):
        return self.file_rows[self.index]

    def _load_current(self, reset_view=False, preserve_view=None):
        row = self._current_row()
        pixmap = load_pixmap(row["path"])
        self.scene.clear()
        if not pixmap.isNull():
            self.scene.addPixmap(pixmap)
            self.scene.setSceneRect(QRectF(pixmap.rect()))

        if reset_view:
            if self._did_initial_fit:
                self._fit_to_view()
        elif preserve_view is not None:
            self._apply_preserved_view(preserve_view, pixmap)

        self._update_info(row)
        self.setWindowTitle(f"FotoDuplimat — {Path(row['path']).name}")
        self.mark_checkbox.blockSignals(True)
        self.mark_checkbox.setChecked(row["id"] in self.main_window.marked_file_ids)
        self.mark_checkbox.blockSignals(False)

    def _update_info(self, row):
        text = (
            f"{Path(row['path']).name}\n"
            f"{row['width']}×{row['height']}  ·  {format_bytes(row['size'])}\n"
            f"{Path(row['path']).parent}"
        )
        self.info_label.setText(text)
        self.counter_label.setText(
            tr('Bild {current} von {total}', current=self.index + 1, total=len(self.file_rows))
        )

    def switch_image(self, direction):
        if len(self.file_rows) < 2:
            return
        old_scene_rect = self.scene.sceneRect()
        old_scale = self.view.transform().m11()
        viewport_center = self.view.mapToScene(self.view.viewport().rect().center())
        if old_scene_rect.width() > 0 and old_scene_rect.height() > 0:
            frac_x = viewport_center.x() / old_scene_rect.width()
            frac_y = viewport_center.y() / old_scene_rect.height()
        else:
            frac_x = frac_y = 0.5

        self.index = (self.index + direction) % len(self.file_rows)
        self._load_current(preserve_view=(old_scale, old_scene_rect.width(), frac_x, frac_y))

    def _apply_preserved_view(self, preserve_view, pixmap):
        old_scale, old_width, frac_x, frac_y = preserve_view
        if pixmap.isNull():
            return
        new_width = pixmap.width()
        # Skalierung relativ zur Bildbreite umrechnen, NICHT die rohe Transform-
        # Matrix uebernehmen: sonst zeigt derselbe Zoomfaktor bei einem kleineren
        # Duplikat einen anderen (kleineren) Bildausschnitt statt desselben Motivs.
        # Ein kleineres Bild wird dadurch bewusst staerker vergroessert (wirkt
        # pixelig), zeigt dafuer aber den gleichen Bildbereich zum Vergleich.
        if new_width > 0 and old_width > 0:
            new_scale = old_scale * (old_width / new_width)
        else:
            new_scale = old_scale
        new_scale = max(ZOOM_MIN, min(ZOOM_MAX, new_scale))

        self.view.resetTransform()
        self.view.scale(new_scale, new_scale)
        self.view.centerOn(frac_x * pixmap.width(), frac_y * pixmap.height())

    # ---------------- Aktionen (wirken direkt auf die geteilte Markierungsliste) ----------------
    def _toggle_mark(self):
        self.mark_checkbox.setChecked(not self.mark_checkbox.isChecked())

    def _on_mark_toggled(self, checked):
        row = self._current_row()
        if checked:
            self.main_window.marked_file_ids.add(row["id"])
        else:
            self.main_window.marked_file_ids.discard(row["id"])
        card = self.main_window.image_cards.get(row["id"])
        if card:
            card.set_marked(checked)
        self.main_window._mark_touched(self.group_id)
        self.main_window._update_status_summary()

    def _on_keep_only(self):
        keep_row = self._current_row()
        for row in self.file_rows:
            marked = row["id"] != keep_row["id"]
            if marked:
                self.main_window.marked_file_ids.add(row["id"])
            else:
                self.main_window.marked_file_ids.discard(row["id"])
            card = self.main_window.image_cards.get(row["id"])
            if card:
                card.set_marked(marked)
        self.mark_checkbox.blockSignals(True)
        self.mark_checkbox.setChecked(False)
        self.mark_checkbox.blockSignals(False)
        self.main_window._mark_touched(self.group_id)
        self.main_window._update_status_summary()
        self.main_window._select_next_row()

    def closeEvent(self, event):
        if self in self.main_window._open_viewers:
            self.main_window._open_viewers.remove(self)
        super().closeEvent(event)
