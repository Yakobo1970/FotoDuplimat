"""Update-Pruefung: Versionsvergleich, Tagesintervall, Ausblenden, Offline-Verhalten.
Netzwerk wird gemockt -- dieser Test greift nie auf GitHub zu."""
import io
import json
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.pop("FOTODUPLIMAT_UPDATE_TEST", None)


def main():
    from PySide6.QtCore import QCoreApplication
    import gui.update_check as uc
    from engine.db import Database

    app = QCoreApplication.instance() or QCoreApplication(sys.argv)

    # --- Versionsvergleich ---
    assert uc.parse_version("v1.2.3") == (1, 2, 3)
    assert uc.parse_version("0.2") == (0, 2, 0)
    assert uc.parse_version("") == (0, 0, 0)
    assert uc.is_newer("0.10.0", "0.9.9")          # numerisch, nicht als Text
    assert uc.is_newer("1.0.0", "0.99.99")
    assert not uc.is_newer("0.1.1", "0.1.1")
    assert not uc.is_newer("0.1.0", "0.1.1")
    assert not uc.is_newer("", "0.1.1")
    print("Versionsvergleich (numerisch, gleich, aelter, leer): PASS")

    tmp = Path(tempfile.mkdtemp(prefix="fdup_upd_"))
    db = Database(tmp / "t.db")
    checker = uc.UpdateChecker(db)
    found = []
    checker.found.connect(found.append)

    calls = []
    state = {"tag": "v9.9.9", "fail": False}

    class FakeResponse(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_urlopen(req, timeout=0):
        calls.append(req.full_url)
        assert req.full_url == uc.API_URL
        assert req.get_header("User-agent", "").startswith("FotoDuplimat/")
        if state["fail"]:
            raise OSError("offline")
        return FakeResponse(json.dumps({"tag_name": state["tag"]}).encode("utf-8"))

    real_urlopen = uc.urllib.request.urlopen
    uc.urllib.request.urlopen = fake_urlopen

    def wait_for(predicate, seconds=5.0):
        end = time.time() + seconds
        while time.time() < end:
            app.processEvents()
            if predicate():
                return True
            time.sleep(0.01)
        return False

    try:
        # --- neuere Version wird gemeldet, Ergebnis gespeichert ---
        checker.start()
        assert wait_for(lambda: found), "Neuere Version wurde nicht gemeldet"
        assert found == ["9.9.9"], found
        assert db.get_setting("update_latest") == "9.9.9"
        assert float(db.get_setting("update_last")) > 0
        assert len(calls) == 1
        print("Neuere Version gemeldet und gespeichert: PASS")

        # --- innerhalb von 24 h keine neue Abfrage, bekanntes Ergebnis wird erneut gemeldet ---
        found.clear()
        checker.start()
        app.processEvents()
        assert found == ["9.9.9"] and len(calls) == 1, (found, calls)
        print("Tagesintervall: keine neue Abfrage, Ergebnis aus der DB: PASS")

        # --- Version ausblenden ---
        checker.skip("9.9.9")
        found.clear()
        checker.start()
        app.processEvents()
        assert found == [], "Ausgeblendete Version darf nicht mehr gemeldet werden"
        print("Ausgeblendete Version bleibt still: PASS")

        # --- ausdrueckliche Pruefung (force) ignoriert Intervall UND Ausblenden ---
        checker.start(force=True)
        assert wait_for(lambda: found), "force-Pruefung hat nichts gemeldet"
        assert found == ["9.9.9"] and len(calls) == 2, (found, calls)
        print("force: neue Abfrage, ausgeblendete Version zaehlt wieder: PASS")

        # --- abgeschaltet: kein Netzzugriff ---
        checker.set_enabled(False)
        assert checker.enabled() is False
        db.set_setting("update_last", 0)
        found.clear()
        n = len(calls)
        checker.start()
        time.sleep(0.2)
        app.processEvents()
        assert len(calls) == n and found == [], "Abgeschaltet darf nichts abfragen/melden"
        checker.set_enabled(True)
        assert checker.enabled() is True
        print("Abschalten: kein Netzzugriff, Wiedereinschalten wirkt: PASS")

        # --- offline: stillschweigend, kein Absturz, update_last bleibt unveraendert ---
        state["fail"] = True
        db.set_setting("update_last", 0)
        db.set_setting("update_skip", "")
        found.clear()
        n = len(calls)
        checker.start()
        assert wait_for(lambda: len(calls) > n), "Abfrage wurde nicht versucht"
        time.sleep(0.2)
        app.processEvents()
        assert found == []
        assert float(db.get_setting("update_last")) == 0.0, "Fehlschlag darf das Intervall nicht verbrauchen"
        print("Offline: still, kein Absturz, naechster Start versucht es erneut: PASS")

        # --- gleiche/aeltere Version: keine Meldung ---
        state.update(fail=False, tag="v0.0.1")
        found.clear()
        checker.start(force=True)
        time.sleep(0.3)
        app.processEvents()
        assert found == []
        print("Gleiche/aeltere Version: keine Meldung: PASS")

        # --- Testschalter ohne Netz ---
        n = len(calls)
        os.environ[uc.TEST_ENV] = "9.9.9"
        found.clear()
        checker.set_enabled(True)
        checker.skip("")
        checker.start()
        assert found == ["9.9.9"] and len(calls) == n
        os.environ[uc.TEST_ENV] = "0.0.0"
        found.clear()
        checker.start()
        assert found == [] and len(calls) == n
        print("Testschalter FOTODUPLIMAT_UPDATE_TEST (ohne Netz): PASS")
    finally:
        uc.urllib.request.urlopen = real_urlopen
        os.environ.pop(uc.TEST_ENV, None)

    db.close()
    print("UPDATE CHECK TEST: PASS")


if __name__ == "__main__":
    main()
