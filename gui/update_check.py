"""Update-Pruefung: hoechstens einmal am Tag die neueste Version auf GitHub abfragen.

Einstellungen (Settings-Tabelle der DB): update_check ("1"/"0", Standard an), update_last
(Zeitpunkt der letzten Abfrage), update_latest (zuletzt gefundene Version), update_skip
(ausgeblendete Version). Zum Testen ohne Netz: Umgebungsvariable
FOTODUPLIMAT_UPDATE_TEST=9.9.9 tut so, als gaebe es 9.9.9 (0.0.0 = "kein Update", ebenfalls
ohne Netzzugriff).

Die SQLite-Verbindung gehoert dem GUI-Thread: der Hintergrund-Thread fragt nur GitHub ab und
meldet das Ergebnis per Signal zurueck, gespeichert wird im GUI-Thread.
"""
import json
import os
import re
import threading
import time
import urllib.request

from PySide6.QtCore import QObject, Signal

from version import APP_VERSION

API_URL = "https://api.github.com/repos/Yakobo1970/FotoDuplimat/releases/latest"
RELEASES_URL = "https://github.com/Yakobo1970/FotoDuplimat/releases/latest"
INTERVAL_S = 24 * 3600
TEST_ENV = "FOTODUPLIMAT_UPDATE_TEST"


def parse_version(v: str) -> tuple:
    nums = re.findall(r"\d+", v or "")
    return tuple(int(n) for n in nums[:3]) + (0,) * (3 - min(3, len(nums)))


def is_newer(latest: str, current: str = APP_VERSION) -> bool:
    return bool(latest) and parse_version(latest) > parse_version(current)


class UpdateChecker(QObject):
    found = Signal(str)       # neuere Version (ohne "v")
    _fetched = Signal(str, bool)  # nur intern: Ergebnis des Hintergrund-Threads (Tag, force)

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self._fetched.connect(self._on_fetched)

    def enabled(self) -> bool:
        return self.db.get_setting("update_check", "1") != "0"

    def set_enabled(self, on: bool):
        self.db.set_setting("update_check", "1" if on else "0")

    def skip(self, version: str):
        self.db.set_setting("update_skip", version)

    def start(self, force: bool = False):
        """Im Hintergrund pruefen; meldet sich ueber found nur bei einer neueren, nicht
        ausgeblendeten Version."""
        if not force and not self.enabled():
            return
        test = os.environ.get(TEST_ENV)
        if test:  # ersetzt nur die Antwort von GitHub, nicht die Einstellungen
            self._report(test, force)
            return
        last = float(self.db.get_setting("update_last", "0") or 0)
        if not force and time.time() - last < INTERVAL_S:
            # bekanntes Ergebnis ohne neue Abfrage
            self._report(self.db.get_setting("update_latest", "") or "", force)
            return
        threading.Thread(target=self._fetch, args=(force,), daemon=True).start()

    def _fetch(self, force: bool):
        try:
            req = urllib.request.Request(API_URL, headers={
                "User-Agent": f"FotoDuplimat/{APP_VERSION}",
                "Accept": "application/vnd.github+json",
            })
            with urllib.request.urlopen(req, timeout=15) as r:
                tag = json.loads(r.read().decode("utf-8")).get("tag_name", "")
        except Exception:
            return  # offline o.ae.: stillschweigend, naechster Start versucht es erneut
        self._fetched.emit(str(tag), force)

    def _on_fetched(self, tag: str, force: bool):
        latest = tag.lstrip("vV")
        self.db.set_setting("update_last", time.time())
        self.db.set_setting("update_latest", latest)
        self._report(latest, force)

    def _report(self, latest: str, force: bool):
        # Bei einer ausdruecklichen Pruefung (force) zaehlt eine ausgeblendete Version wieder.
        skipped = "" if force else self.db.get_setting("update_skip", "")
        if is_newer(latest) and latest != skipped:
            self.found.emit(latest)
