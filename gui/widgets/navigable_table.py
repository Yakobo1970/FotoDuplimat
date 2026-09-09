from PySide6.QtCore import Qt
from PySide6.QtWidgets import QTableWidget


class NavigableTableWidget(QTableWidget):
    """Normales Mausrad-Scrollen bleibt erhalten. Bei gehaltener rechter
    Maustaste bewegt das Rad stattdessen die Auswahl eine Zeile rauf/runter
    -- passend zum Rechtsklick+Rad-Muster aus dem Zoom-Fenster."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._right_button_down = False

    def wheelEvent(self, event):
        if self._right_button_down:
            direction = -1 if event.angleDelta().y() > 0 else 1
            new_row = self.currentRow() + direction
            if 0 <= new_row < self.rowCount():
                self.setCurrentCell(new_row, 0)
            event.accept()
            return
        super().wheelEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton:
            self._right_button_down = True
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
        # Rechtsklick ist fuer die Navigation reserviert, kein Kontextmenue.
        event.accept()
