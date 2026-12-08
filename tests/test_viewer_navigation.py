"""Zoom-Fenster: "<" / ">"-Knoepfe um "Bild x von y" und Cursortasten links/rechts."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


class StubMainWindow:
    """Nur das, was ImageViewerWindow vom Hauptfenster braucht."""

    def __init__(self):
        self.marked_file_ids = set()
        self.image_cards = {}
        self._open_viewers = []

    def _mark_touched(self, group_id):
        pass

    def _update_status_summary(self):
        pass

    def _select_next_row(self):
        pass


def main():
    from PIL import Image
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from gui.widgets.image_viewer import ImageViewerWindow

    app = QApplication.instance() or QApplication(sys.argv)
    tmp = Path(tempfile.mkdtemp(prefix="fdup_viewnav_"))
    rows = []
    for i in range(3):
        p = tmp / f"b{i}.png"
        Image.new("RGB", (40 + 10 * i, 30), (i * 60, 10, 10)).save(p)
        rows.append({"id": i + 1, "path": str(p), "width": 40 + 10 * i, "height": 30,
                     "size": p.stat().st_size})

    viewer = ImageViewerWindow(StubMainWindow(), rows, 0, group_id=1)
    viewer.show()
    viewer.activateWindow()
    app.processEvents()

    def state():
        return viewer.index, viewer.counter_label.text()

    assert state() == (0, "Bild 1 von 3"), state()
    assert "Bild 1 von 3" not in viewer.info_label.text(), "Zaehler gehoert jetzt in die Knopfzeile"
    assert viewer.prev_btn.text() == "<" and viewer.next_btn.text() == ">"
    print("Zaehler 'Bild 1 von 3' zwischen den Knoepfen '<' und '>': PASS")

    # --- Linksklick auf die Knoepfe ---
    QTest.mouseClick(viewer.next_btn, Qt.LeftButton)
    assert state() == (1, "Bild 2 von 3"), state()
    QTest.mouseClick(viewer.next_btn, Qt.LeftButton)
    assert state() == (2, "Bild 3 von 3"), state()
    QTest.mouseClick(viewer.next_btn, Qt.LeftButton)
    assert state() == (0, "Bild 1 von 3"), "am Ende soll es von vorn losgehen"
    QTest.mouseClick(viewer.prev_btn, Qt.LeftButton)
    assert state() == (2, "Bild 3 von 3"), "'<' am Anfang springt ans Ende"
    print("Linksklick auf '<' / '>' blaettert (mit Umlauf): PASS")

    # --- Cursortasten, egal welches Widget den Fokus hat ---
    viewer.index = 0
    viewer._load_current()
    viewer.view.setFocus()
    QTest.keyClick(viewer.view, Qt.Key_Right)
    assert viewer.index == 1, viewer.index
    QTest.keyClick(viewer.view, Qt.Key_Right)
    assert viewer.index == 2, viewer.index
    QTest.keyClick(viewer.view, Qt.Key_Left)
    assert viewer.index == 1, viewer.index
    QTest.keyClick(viewer.mark_checkbox, Qt.Key_Left)
    assert viewer.index == 0, viewer.index
    QTest.keyClick(viewer.mark_checkbox, Qt.Key_Left)
    assert viewer.index == 2, "Pfeil links am Anfang springt ans Ende"
    print("Cursortasten links/rechts blaettern (Fokus in Ansicht und Checkbox): PASS")

    # --- Zoom/Ausschnitt bleiben beim Blaettern erhalten (bestehendes Verhalten) ---
    viewer.view.resetTransform()
    viewer.view.scale(2.0, 2.0)
    scale_before = viewer.view.transform().m11()
    QTest.mouseClick(viewer.next_btn, Qt.LeftButton)
    assert viewer.view.transform().m11() > 0
    assert abs(viewer.view.transform().m11() - scale_before) / scale_before < 0.6
    print("Zoom bleibt beim Blaettern ueber die Knoepfe erhalten: PASS")

    # --- Hinweistext nennt die neuen Wege ---
    hints = [w.text() for w in viewer.findChildren(type(viewer.counter_label)) if "Mausrad" in w.text()]
    assert hints and "Cursortasten" in hints[0] and "<" in hints[0], hints
    print("Hinweistext nennt Knoepfe und Cursortasten: PASS")

    # --- Einzelbild: Knoepfe sind ausgegraut ---
    single = ImageViewerWindow(StubMainWindow(), rows[:1], 0, group_id=1)
    assert not single.prev_btn.isEnabled() and not single.next_btn.isEnabled()
    single.close()
    print("Einzelbild-Gruppe: Knoepfe deaktiviert: PASS")

    viewer.close()
    print("VIEWER NAVIGATION TEST: PASS")


if __name__ == "__main__":
    main()
