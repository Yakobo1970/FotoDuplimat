"""Kernpfade nach dem Umzug/Umbau: Scan findet Dubletten (inkl. fortlaufender Zeit/DB-Groesse in der
Statuszeile) und der ExifTool-Roundtrip schreibt/liest Personen, Orte, Keywords und das Datum."""
import os
import sys
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def make_images(folder):
    from PIL import Image, ImageDraw
    base = Image.new("RGB", (300, 300), (30, 60, 90))
    ImageDraw.Draw(base).rectangle([20, 20, 200, 200], fill=(220, 40, 40))
    ImageDraw.Draw(base).ellipse([120, 120, 280, 280], fill=(250, 250, 30))
    base.save(folder / "a.png")
    base.resize((150, 150)).save(folder / "a_klein.png")  # gleiche Aufnahme, andere Groesse
    other = Image.new("RGB", (300, 300), (240, 240, 240))
    ImageDraw.Draw(other).line([0, 0, 300, 300], fill=(0, 0, 0), width=25)
    ImageDraw.Draw(other).line([300, 0, 0, 300], fill=(10, 200, 10), width=40)
    other.save(folder / "b.png")


def test_scan(tmp):
    from PySide6.QtCore import QCoreApplication
    from engine.db import Database
    from engine.scanner import ScanWorker

    app = QCoreApplication.instance() or QCoreApplication(sys.argv)
    photos = tmp / "fotos"
    photos.mkdir()
    make_images(photos)
    db_path = tmp / "scan.db"
    db = Database(db_path)
    db.add_scan_root(str(photos))
    db.close()

    worker = ScanWorker(db_path, [str(photos)], threshold_index=2)
    messages = []
    worker.progress.connect(lambda d, t, m: messages.append(m))
    errors = []
    worker.error.connect(errors.append)
    finished = threading.Event()
    worker.finished_scan.connect(finished.set)
    worker.start()
    end = time.time() + 60
    while not finished.is_set() and time.time() < end:
        app.processEvents()
        time.sleep(0.01)
    worker.wait(5000)
    assert not errors, errors
    assert finished.is_set(), "Scan wurde nicht fertig"

    db = Database(db_path)
    groups = db.get_groups_with_stats()
    assert len(groups) == 1 and groups[0]["count"] == 2, groups
    assert float(db.get_setting("scan_elapsed_seconds", 0)) > 0
    assert db.get_db_file_size() > 0
    db.close()
    compare = [m for m in messages if "untersucht" in m]
    assert compare and "seit " in compare[-1] and "Datenbank " in compare[-1], messages[-3:]
    print("Scan: Dublette gefunden, Statuszeile mit Zeit + DB-Groesse, Fortschritt gespeichert: PASS")


def test_metadata(tmp):
    from PIL import Image
    from engine import metadata as md

    assert md.is_available(), f"ExifTool fehlt: {md.EXIFTOOL_PATH}"
    img = tmp / "m.jpg"
    Image.new("RGB", (20, 20), (1, 2, 3)).save(img)
    old = time.time() - 5000
    os.utime(img, (old, old))

    md.write_metadata(str(img), persons=["Anna Beispiel"], locations=["Musterstadt"])
    meta = md.read_metadata(str(img))
    assert meta["persons"] == ["Anna Beispiel"] and meta["locations"] == ["Musterstadt"], meta
    # Anker: bisherige mtime wurde als Aufnahmedatum gesichert, bevor sie sich aenderte
    assert meta["capture_date"] is not None
    assert abs((meta["capture_date"] - datetime.fromtimestamp(old)).total_seconds()) < 2
    keywords = md._query_session(["-json", "-IPTC:Keywords", str(img)])
    assert "Person|Anna Beispiel" in keywords and "Ort|Musterstadt" in keywords, keywords
    md.shutdown()
    print("ExifTool-Roundtrip: Personen/Orte/Keywords/Datumsanker: PASS")


def main():
    tmp = Path(tempfile.mkdtemp(prefix="fdup_core_"))
    test_scan(tmp)
    test_metadata(tmp)
    print("CORE SMOKE TEST: PASS")


if __name__ == "__main__":
    main()
