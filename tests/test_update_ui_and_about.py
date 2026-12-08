"""Hauptfenster: gruener Update-Knopf + Hilfe-Menue; About-Dialog: PayPal- und Website-Link."""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
# Kein Netzzugriff: "0.0.0" meldet nie etwas, die Tests setzen den Wert gezielt um.
os.environ["FOTODUPLIMAT_UPDATE_TEST"] = "0.0.0"


def main():
    from PySide6.QtWidgets import QApplication
    import gui.main_window as main_window_module
    import gui.widgets.help_dialog as help_module
    from gui.update_check import RELEASES_URL

    app = QApplication.instance() or QApplication(sys.argv)
    tmp = Path(tempfile.mkdtemp(prefix="fdup_updui_"))
    main_window_module.APP_DATA_DIR = tmp
    main_window_module.DB_PATH = tmp / "test.db"

    win = main_window_module.MainWindow()
    win.show()
    app.processEvents()

    # --- Ausgangszustand: Knopf unsichtbar, Menue-Eintrag an ---
    assert win.btn_update.isHidden()
    assert win.act_updates.isCheckable() and win.act_updates.isChecked()
    menus = {a.text(): a.menu() for a in win.menuBar().actions() if a.menu() is not None}
    assert "Nach Updates suchen" in [a.text() for a in menus["Hilfe"].actions()], menus
    assert win.act_updates in menus["Hilfe"].actions()
    print("Start: kein Knopf, Hilfe-Menue hat den (angehakten) Eintrag 'Nach Updates suchen': PASS")

    # --- neuere Version -> gruener Knopf in der Statusleiste ---
    os.environ["FOTODUPLIMAT_UPDATE_TEST"] = "9.9.9"
    win.updates.start()
    app.processEvents()
    assert not win.btn_update.isHidden()
    assert win.btn_update.text() == "Update 9.9.9 verfügbar", win.btn_update.text()
    assert "9.9.9" in win.btn_update.toolTip()
    assert win.statusBar().findChild(type(win.btn_update)) is win.btn_update
    print("Neuere Version: gruener Knopf 'Update 9.9.9 verfuegbar' rechts in der Statusleiste: PASS")

    # --- Statusmeldungen (Scan-Fortschritt etc.) lassen den Knopf stehen ---
    win.statusBar().showMessage("irgendein langer Scan-Fortschrittstext " * 3)
    app.processEvents()
    assert not win.btn_update.isHidden()
    print("Statusmeldungen verdraengen den Knopf nicht: PASS")

    # --- Version ausblenden ---
    win._skip_update_version()
    assert win.btn_update.isHidden()
    assert win.db.get_setting("update_skip") == "9.9.9"
    win.updates.start()
    app.processEvents()
    assert win.btn_update.isHidden(), "ausgeblendete Version darf nicht wieder auftauchen"
    print("'Diese Version ausblenden' wirkt und wird gespeichert: PASS")

    # --- Menue-Eintrag abschalten ---
    win.db.set_setting("update_skip", "")
    win.act_updates.setChecked(False)
    assert win.db.get_setting("update_check") == "0"
    win.updates.start()
    app.processEvents()
    assert win.btn_update.isHidden()
    print("Abschalten ueber das Hilfe-Menue: gespeichert, keine Meldung mehr: PASS")

    # --- Wiedereinschalten prueft sofort (force) ---
    win.act_updates.setChecked(True)
    app.processEvents()
    assert win.db.get_setting("update_check") == "1"
    assert not win.btn_update.isHidden()
    print("Wiedereinschalten prueft sofort: PASS")

    # --- Neustart: Einstellung bleibt erhalten ---
    win.act_updates.setChecked(False)
    win.close()
    win2 = main_window_module.MainWindow()
    assert win2.act_updates.isChecked() is False
    win2.close()
    print("Einstellung ueberlebt einen Neustart: PASS")

    # --- Download-Seite (das Menue selbst ist modal, daher nur das Ziel pruefen) ---
    assert RELEASES_URL == "https://github.com/Yakobo1970/FotoDuplimat/releases/latest"
    print("Download-Seite zeigt auf releases/latest: PASS")

    # --- About-Dialog: PayPal + Website ---
    opened = []
    real = help_module.QDesktopServices.openUrl
    help_module.QDesktopServices.openUrl = staticmethod(lambda url: opened.append(url.toString()))
    try:
        dialog = help_module.AboutDialog()
        dialog.donate_btn.click()
        dialog.web_btn.click()
    finally:
        help_module.QDesktopServices.openUrl = real
    assert opened == ["https://paypal.me/yakobo", "https://www.undabtanzbar.de"], opened
    assert dialog.donate_btn.toolTip() == "https://paypal.me/yakobo"
    assert dialog.web_btn.text() == "www.undabtanzbar.de"
    print("About: Knoepfe oeffnen PayPal.me und www.undabtanzbar.de: PASS")

    print("UPDATE UI + ABOUT TEST: PASS")


if __name__ == "__main__":
    main()
