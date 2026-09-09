import multiprocessing
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QApplication, QSplashScreen

from engine.db import Database
from engine import metadata as metadata_engine
from gui.main_window import APP_DATA_DIR, DB_PATH, MainWindow
from gui.theme import apply_theme
from gui.widgets.startup_dialog import StartupChoiceDialog
from i18n import set_language, tr
from paths import ASSETS_DIR

ICON_PATH = ASSETS_DIR / "icon.ico"
LOGO_PATH = ASSETS_DIR / "logo.png"


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("FotoDuplimat")
    if ICON_PATH.exists():
        app.setWindowIcon(QIcon(str(ICON_PATH)))

    # Sprache/Theme vor dem ersten sichtbaren Pixel anwenden (auch fuer den Splash).
    APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
    prefs_db = Database(DB_PATH)
    set_language(prefs_db.get_setting("language", "de"))
    apply_theme(app, prefs_db.get_setting("theme", "dark"))

    summary = prefs_db.get_last_run_summary()
    if summary is not None:
        dialog = StartupChoiceDialog(summary)
        dialog.exec()
        if dialog.wants_fresh_start():
            prefs_db.reset_scan_data()
    prefs_db.close()

    splash = None
    if LOGO_PATH.exists():
        pixmap = QPixmap(str(LOGO_PATH)).scaled(
            320, 320, Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        splash = QSplashScreen(pixmap)
        splash.showMessage(
            tr("FotoDuplimat wird gestartet…"), Qt.AlignBottom | Qt.AlignHCenter, Qt.black
        )
        splash.show()
        app.processEvents()

    window = MainWindow()
    if ICON_PATH.exists():
        window.setWindowIcon(QIcon(str(ICON_PATH)))

    if splash is not None:
        splash.finish(window)
    window.show()
    exit_code = app.exec()
    metadata_engine.shutdown()
    sys.exit(exit_code)


if __name__ == "__main__":
    # Noetig, damit ein per PyInstaller gebautes .exe unter Windows beim Spawnen
    # der ProcessPoolExecutor-Worker (siehe engine/scanner.py) nicht versucht,
    # die ganze App-GUI erneut zu starten -- ohne das wuerde jeder Scan-Worker
    # rekursiv ein neues Hauptfenster oeffnen statt nur zu hashen.
    multiprocessing.freeze_support()
    main()
