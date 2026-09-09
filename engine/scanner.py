import os
import time
import threading
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from engine.db import Database
from engine.hashing import compute_hashes, best_rotation_distance, SUPPORTED_EXTENSIONS
from engine.formatting import format_bytes, format_duration
from i18n import tr

# (Anzeigename, max. erlaubte Hamming-Distanz von 64) -- angelehnt an VisiPics' 5-stufigen Regler
THRESHOLD_LEVELS = [
    ("Bestätigt ähnlich", 2),
    ("Wahrscheinlich ähnlich", 6),
    ("Möglicherweise ähnlich", 10),
    ("Vielleicht ähnlich", 16),
    ("Überrasch mich", 24),
]


class ScanWorker(QThread):
    phase_changed = Signal(str)        # z.B. "Datenbank wird vorbereitet…"
    current_file = Signal(str)         # Pfad des gerade untersuchten Bilds
    progress = Signal(int, int, str)   # done, total, Statustext
    group_updated = Signal(int)        # eine Gruppe wurde neu angelegt/erweitert
    finished_scan = Signal()
    error = Signal(str)

    def __init__(self, db_path: Path, roots, threshold_index: int, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.roots = list(roots)
        self.threshold_index = threshold_index
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        self._pause_event.set()  # nicht pausiert

    def stop(self):
        self._stop_event.set()
        self._pause_event.set()  # blockiertes Warten sofort aufwecken

    def pause(self):
        self._pause_event.clear()

    def resume(self):
        self._pause_event.set()

    @property
    def is_paused(self):
        return not self._pause_event.is_set()

    def _wait_while_paused(self):
        self._pause_event.wait()

    def run(self):
        db = Database(self.db_path)
        had_error = False
        try:
            self._walk_and_register(db)
            if not self._stop_event.is_set():
                self._scan_and_compare(db)
        except Exception as exc:  # Absturzschutz: Fehler landet im UI statt den Thread zu killen
            had_error = True
            self.error.emit(str(exc))
        finally:
            db.close()
        # Egal ob normal fertig, gestoppt oder pausiert-und-fertig: die GUI muss
        # IMMER eine Abschlussmeldung bekommen, sonst bleiben Buttons haengen.
        if not had_error:
            self.finished_scan.emit()

    def _resolve_worker_count(self, db: Database) -> int:
        total_cores = os.cpu_count() or 1
        reserved = int(db.get_setting("cpu_cores_reserved", 0) or 0)
        return max(1, total_cores - reserved)

    def _walk_and_register(self, db: Database):
        self.phase_changed.emit(tr("Datenbank wird vorbereitet – Ordner werden durchsucht…"))
        self.progress.emit(0, 0, tr("Ordner werden durchsucht…"))
        active_paths = set()
        found = 0
        last_emit = time.monotonic()
        for root in self.roots:
            for dirpath, _dirnames, filenames in os.walk(root):
                if self._stop_event.is_set():
                    return
                self._wait_while_paused()
                for name in filenames:
                    ext = Path(name).suffix.lower()
                    if ext not in SUPPORTED_EXTENSIONS:
                        continue
                    full = str(Path(dirpath) / name)
                    try:
                        st = os.stat(full)
                    except OSError:
                        continue
                    active_paths.add(full)
                    db.upsert_file_stat(full, st.st_size, st.st_mtime)
                    found += 1
                    now = time.monotonic()
                    if now - last_emit > 0.2:
                        self.progress.emit(0, 0, tr("{n} Dateien gefunden…", n=found))
                        last_emit = now
        db.mark_missing(active_paths)
        self.progress.emit(0, 0, tr("{n} Dateien erfasst.", n=found))

    def _scan_and_compare(self, db: Database):
        threshold = THRESHOLD_LEVELS[self.threshold_index][1]

        # Wurde die Aehnlichkeits-Schwelle seit dem letzten Lauf geaendert, reicht
        # der reine "neu/ungehasht"-Rueckstand nicht: dann muss ALLES nochmal
        # verglichen werden (die Hashes bleiben gecacht, nur der Vergleich wiederholt sich).
        last_threshold = db.get_setting("last_scan_threshold")
        if last_threshold is None or int(last_threshold) != self.threshold_index:
            db.reset_comparisons()
        db.set_setting("last_scan_threshold", self.threshold_index)

        # Zwei Arbeitslisten: Dateien mit vorhandenem Hash, die aber noch nie
        # verglichen wurden (z.B. nach einem frueheren Abbruch oder eben einem
        # Schwellen-Wechsel), und komplett neue/geaenderte Dateien, die erst
        # gehasht werden muessen.
        to_compare_only = list(db.files_needing_comparison())
        to_hash = list(db.files_needing_hash())
        if not to_compare_only and not to_hash:
            return

        self.phase_changed.emit(tr("Bilder werden analysiert und verglichen…"))

        # Bereits fertig verglichene Dateien bilden den Vergleichs-Pool; jeder neue
        # Eintrag wird sofort dagegen geprueft und live gemeldet.
        existing_pool = [dict(row) for row in db.get_compared_files()]

        # Fortschritt bezieht sich auf den GESAMTEN Bestand, nicht nur auf das in
        # diesem Lauf noch Verbleibende -- sonst faellt der Balken/MB-Zaehler bei
        # jedem Fortsetzen (z.B. nach Pause/Stop oder App-Neustart) wieder auf 0
        # zurueck, obwohl laut Dateiliste korrekt an der alten Stelle weitergemacht wird.
        already_done_bytes = sum(row["size"] or 0 for row in existing_pool)
        total_bytes = already_done_bytes
        total_bytes += sum(row["size"] or 0 for row in to_compare_only)
        total_bytes += sum(row["size"] or 0 for row in to_hash)
        bytes_done = already_done_bytes
        done = len(existing_pool)
        total = done + len(to_compare_only) + len(to_hash)
        start_time = time.monotonic()

        # Verstrichene Zeit bezieht sich -- wie bytes_done/total_bytes -- auf den
        # GESAMTEN Bestand, nicht nur auf diesen Lauf: sonst wuerde sie bei jedem
        # Fortsetzen (Pause/Stop oder App-Neustart) wieder bei 0 anfangen, obwohl
        # tatsaechlich schon Stunden/Tage daran gearbeitet wurde. Wird periodisch
        # in die Settings-Tabelle geschrieben, damit ein Neustart nichts verliert;
        # reset_scan_data() setzt den Wert bei einem kompletten Neubeginn zurueck.
        carried_elapsed = float(db.get_setting("scan_elapsed_seconds", 0) or 0)
        last_elapsed_save = start_time

        def total_elapsed():
            return carried_elapsed + (time.monotonic() - start_time)

        def save_elapsed():
            db.set_setting("scan_elapsed_seconds", total_elapsed())

        # Aktuelle DB-Groesse (inkl. WAL) -- wie die verstrichene Zeit nur alle
        # paar Sekunden neu ermittelt, kein Stat-Aufruf pro einzelnem Bild.
        db_size_text = format_bytes(db.get_db_file_size())

        def match_and_commit(entry):
            nonlocal bytes_done
            matches = []
            for other in existing_pool:
                if db.is_pair_rejected(entry["id"], other["id"]):
                    continue
                distance = best_rotation_distance(entry, other)
                if distance <= threshold:
                    matches.append((other["id"], distance))
            if matches:
                group_id = db.add_match(entry["id"], matches, threshold)
                self.group_updated.emit(group_id)
            db.mark_compared(entry["id"])
            existing_pool.append(entry)
            bytes_done += entry["size"] or 0

        done_this_run = 0

        def emit_progress(path):
            nonlocal done, done_this_run, last_elapsed_save, db_size_text
            done += 1
            done_this_run += 1
            run_elapsed = time.monotonic() - start_time
            # Rate bewusst nur aus dem, was in DIESEM Lauf tatsaechlich bearbeitet
            # wurde -- done/total zaehlen auch bereits frueher erledigte Dateien
            # mit, das wuerde die ETA sonst am Anfang eines fortgesetzten Laufs
            # viel zu optimistisch machen (Zeit=0 geteilt durch schon hohen Zaehler).
            avg = run_elapsed / done_this_run if done_this_run else 0
            eta = avg * (total - done)
            now = time.monotonic()
            if now - last_elapsed_save > 5.0:
                save_elapsed()
                db_size_text = format_bytes(db.get_db_file_size())
                last_elapsed_save = now
            status = tr(
                "{name} · {done_bytes} von {total_bytes} untersucht · seit {elapsed} · "
                "noch ca. {eta} · Datenbank {db_size}",
                name=Path(path).name,
                done_bytes=format_bytes(bytes_done),
                total_bytes=format_bytes(total_bytes),
                elapsed=format_duration(total_elapsed()),
                eta=format_duration(eta),
                db_size=db_size_text,
            )
            self.progress.emit(done, total, status)

        try:
            # Stufe A: Rueckstand aus bereits gehashten, aber nie verglichenen
            # Dateien nachholen -- reine Rechenarbeit, kein Bildzugriff noetig.
            for row in to_compare_only:
                if self._stop_event.is_set():
                    return
                self._wait_while_paused()
                if self._stop_event.is_set():
                    return
                self.current_file.emit(row["path"])
                match_and_commit(dict(row))
                emit_progress(row["path"])

            if not to_hash:
                return

            # Stufe B: neue/geaenderte Dateien hashen und sofort vergleichen.
            worker_count = self._resolve_worker_count(db)
            chunk_size = max(1, worker_count)

            with ProcessPoolExecutor(max_workers=worker_count) as executor:
                for start in range(0, len(to_hash), chunk_size):
                    if self._stop_event.is_set():
                        return
                    self._wait_while_paused()
                    if self._stop_event.is_set():
                        return

                    chunk = to_hash[start:start + chunk_size]
                    for row in chunk:
                        self.current_file.emit(row["path"])

                    futures = {executor.submit(compute_hashes, row["path"]): row for row in chunk}
                    for future, row in futures.items():
                        try:
                            width, height, fmt, hashes = future.result()
                            db.save_hash(row["id"], width, height, fmt, hashes)
                            entry = {
                                "id": row["id"],
                                "path": row["path"],
                                "size": row["size"],
                                "width": width,
                                "height": height,
                                "phash_0": hashes[0],
                                "phash_90": hashes[1],
                                "phash_180": hashes[2],
                                "phash_270": hashes[3],
                            }
                            match_and_commit(entry)
                        except Exception:
                            db.mark_hash_failed(row["id"])
                            bytes_done += row["size"] or 0

                        emit_progress(row["path"])
        finally:
            # Bei JEDEM Ausstieg sichern (fertig, gestoppt, oder Ausnahme) --
            # sonst geht der Rest seit dem letzten throttled Save (bis zu 5s) verloren.
            save_elapsed()
