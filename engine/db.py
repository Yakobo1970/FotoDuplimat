import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS scan_roots (
    id INTEGER PRIMARY KEY,
    path TEXT UNIQUE NOT NULL,
    added_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS files (
    id INTEGER PRIMARY KEY,
    path TEXT UNIQUE NOT NULL,
    size INTEGER,
    mtime REAL,
    width INTEGER,
    height INTEGER,
    format TEXT,
    phash_0 TEXT,
    phash_90 TEXT,
    phash_180 TEXT,
    phash_270 TEXT,
    status TEXT NOT NULL DEFAULT 'active',
    compared INTEGER NOT NULL DEFAULT 0,
    hashed_at TEXT,
    marked INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_files_status ON files(status);
-- idx_files_marked wird NICHT hier angelegt: bei einer bestehenden DB (vor
-- Einfuehrung der 'marked'-Spalte) ist "CREATE TABLE IF NOT EXISTS" oben ein
-- No-Op und fuegt die Spalte NICHT hinzu -- das passiert erst in _migrate().
-- Ein Index auf eine an dieser Stelle noch nicht existierende Spalte wuerde
-- das Oeffnen JEDER bestehenden Datenbank mit "no such column" zum Absturz
-- bringen. Der Index wird deshalb erst in _migrate() angelegt, NACH der
-- Spalten-Migration.

CREATE TABLE IF NOT EXISTS rejected_pairs (
    file_id_a INTEGER NOT NULL,
    file_id_b INTEGER NOT NULL,
    PRIMARY KEY (file_id_a, file_id_b)
);

CREATE TABLE IF NOT EXISTS match_groups (
    id INTEGER PRIMARY KEY,
    threshold INTEGER,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    reviewed INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS match_group_files (
    group_id INTEGER NOT NULL,
    file_id INTEGER NOT NULL,
    distance INTEGER,
    PRIMARY KEY (group_id, file_id)
);
-- Der Primary-Key-Index ist nach (group_id, file_id) sortiert und daher fuer
-- Lookups NACH file_id (z.B. "in welchen Gruppen steckt diese Datei") ungeeignet
-- -- ohne diesen Index scannt SQLite bei jedem Ordner-Markieren-Klick die ganze
-- Tabelle einmal PRO Datei, was bei groesseren Bestaenden mehrere Sekunden
-- Blockierung verursacht.
CREATE INDEX IF NOT EXISTS idx_match_group_files_file_id ON match_group_files(file_id);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
);

-- Merkt sich frueher eingegebene Personen-/Ortsnamen, rein fuer die
-- Autovervollstaendigung im Metadaten-Dialog -- keine Verknuepfung zu
-- einzelnen Dateien, nur eine wachsende Vorschlagsliste.
CREATE TABLE IF NOT EXISTS known_persons (
    name TEXT PRIMARY KEY
);
CREATE TABLE IF NOT EXISTS known_locations (
    name TEXT PRIMARY KEY
);
"""


class Database:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.conn = sqlite3.connect(str(db_path))
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.executescript(SCHEMA)
        self._migrate()
        self.conn.commit()

    def _migrate(self):
        # Fuer Datenbanken, die vor Einfuehrung der inkrementellen Vergleichslogik
        # angelegt wurden: Spalte nachruesten, damit bereits gehashte, aber nie
        # verglichene Dateien beim naechsten Scan nicht stillschweigend uebersprungen werden.
        cols = [r["name"] for r in self.conn.execute("PRAGMA table_info(files)").fetchall()]
        if "compared" not in cols:
            self.conn.execute("ALTER TABLE files ADD COLUMN compared INTEGER NOT NULL DEFAULT 0")
        if "marked" not in cols:
            # Markierungen wurden bisher nur im Arbeitsspeicher gehalten und gingen
            # bei jedem Neustart verloren (z.B. nach Stop mitten in einer laengeren
            # Durchsicht) -- ab jetzt in der DB, damit sie einen Neustart ueberleben.
            self.conn.execute("ALTER TABLE files ADD COLUMN marked INTEGER NOT NULL DEFAULT 0")
        # Erst NACH der Spalten-Migration anlegen (siehe Kommentar bei SCHEMA oben).
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_files_marked ON files(marked)")

    def close(self):
        self.conn.close()

    # --- scan roots ---
    def add_scan_root(self, path: str):
        self.conn.execute("INSERT OR IGNORE INTO scan_roots (path) VALUES (?)", (path,))
        self.conn.commit()

    def remove_scan_root(self, path: str):
        self.conn.execute("DELETE FROM scan_roots WHERE path = ?", (path,))
        self.conn.commit()

    def get_scan_roots(self):
        return [r["path"] for r in self.conn.execute("SELECT path FROM scan_roots")]

    # --- files ---
    def upsert_file_stat(self, path: str, size: int, mtime: float):
        row = self.conn.execute(
            "SELECT id, size, mtime, phash_0 FROM files WHERE path = ?", (path,)
        ).fetchone()
        if row is None:
            cur = self.conn.execute(
                "INSERT INTO files (path, size, mtime, status) VALUES (?, ?, ?, 'active')",
                (path, size, mtime),
            )
            self.conn.commit()
            return cur.lastrowid
        needs_hash = row["phash_0"] is None or row["size"] != size or row["mtime"] != mtime
        if needs_hash:
            self.conn.execute(
                "UPDATE files SET size=?, mtime=?, status='active', "
                "phash_0=NULL, phash_90=NULL, phash_180=NULL, phash_270=NULL, compared=0 WHERE id=?",
                (size, mtime, row["id"]),
            )
        else:
            self.conn.execute("UPDATE files SET status='active' WHERE id=?", (row["id"],))
        self.conn.commit()
        return row["id"]

    def mark_missing(self, active_paths: set):
        rows = self.conn.execute("SELECT id, path FROM files WHERE status='active'").fetchall()
        for r in rows:
            if r["path"] not in active_paths:
                self.conn.execute("UPDATE files SET status='missing' WHERE id=?", (r["id"],))
        self.conn.commit()

    def files_needing_hash(self):
        return self.conn.execute(
            "SELECT id, path, size FROM files WHERE status='active' AND phash_0 IS NULL"
        ).fetchall()

    def save_hash(self, file_id, width, height, fmt, hashes):
        self.conn.execute(
            "UPDATE files SET width=?, height=?, format=?, "
            "phash_0=?, phash_90=?, phash_180=?, phash_270=?, hashed_at=CURRENT_TIMESTAMP "
            "WHERE id=?",
            (width, height, fmt, hashes[0], hashes[1], hashes[2], hashes[3], file_id),
        )
        self.conn.commit()

    def mark_hash_failed(self, file_id):
        self.conn.execute("UPDATE files SET status='error' WHERE id=?", (file_id,))
        self.conn.commit()

    def files_needing_comparison(self):
        """Bereits gehashte, aber noch nie gegen den Bestand verglichene Dateien --
        z.B. nach einem frueheren Abbruch oder nach einem Datenbank-Upgrade."""
        return self.conn.execute(
            "SELECT * FROM files WHERE status='active' AND phash_0 IS NOT NULL AND compared=0"
        ).fetchall()

    def get_compared_files(self):
        return self.conn.execute(
            "SELECT * FROM files WHERE status='active' AND compared=1"
        ).fetchall()

    def mark_compared(self, file_id):
        self.conn.execute("UPDATE files SET compared=1 WHERE id=?", (file_id,))
        self.conn.commit()

    def reset_comparisons(self):
        """Erzwingt einen erneuten Vergleichsdurchlauf ueber alle bereits gehashten
        Dateien -- noetig, wenn sich die Aehnlichkeits-Schwelle geaendert hat (die
        gecachten Hashes bleiben erhalten, nur der Vergleich wird wiederholt)."""
        self.conn.execute(
            "UPDATE files SET compared=0 WHERE status='active' AND phash_0 IS NOT NULL"
        )
        self.conn.commit()

    def reset_scan_data(self):
        """Setzt alle Scan-Ergebnisse zurueck (Hashes, Gruppen, abgelehnte Paare).
        Quellordner und Einstellungen (z.B. CPU-Kerne) bleiben bewusst erhalten --
        es werden dabei KEINE Dateien auf der Festplatte angefasst."""
        self.conn.execute("DELETE FROM match_group_files")
        self.conn.execute("DELETE FROM match_groups")
        self.conn.execute("DELETE FROM rejected_pairs")
        self.conn.execute("DELETE FROM files")
        self.conn.execute("DELETE FROM settings WHERE key='last_scan_threshold'")
        self.conn.execute("DELETE FROM settings WHERE key='scan_elapsed_seconds'")
        self.conn.commit()

    def get_db_file_size(self) -> int:
        """Tatsaechlicher Speicherplatz der Datenbankdatei auf der Festplatte,
        inkl. WAL-/SHM-Begleitdateien (WAL-Modus: Aenderungen landen zunaechst
        in der -wal-Datei und zaehlen bis zum naechsten Checkpoint schon zur
        realen Groesse dazu). Enthaelt alle Datei-Eintraege und deren Metadaten
        (Hashes, Personen/Orte usw.) -- es gibt KEINE separat gespeicherten
        Vorschaubilder, die App zeigt Vorschauen direkt aus den Originaldateien."""
        total = 0
        for suffix in ("", "-wal", "-shm"):
            candidate = Path(str(self.db_path) + suffix)
            if candidate.is_file():
                total += candidate.stat().st_size
        return total

    def get_last_run_summary(self):
        """Kurzuebersicht ueber den zuletzt gespeicherten Scan-Stand, fuer den
        Start-Dialog (Weiterarbeiten vs. neu beginnen). None, wenn es noch
        nichts zum Fortsetzen gibt (allererster Start)."""
        scan_roots = self.get_scan_roots()
        file_count = self.conn.execute(
            "SELECT COUNT(*) AS n FROM files WHERE status='active'"
        ).fetchone()["n"]
        if not scan_roots and file_count == 0:
            return None
        total_size = self.conn.execute(
            "SELECT COALESCE(SUM(size), 0) AS s FROM files WHERE status='active'"
        ).fetchone()["s"]
        group_count = self.conn.execute(
            "SELECT COUNT(*) AS n FROM ("
            "  SELECT group_id FROM match_group_files GROUP BY group_id HAVING COUNT(*) >= 2"
            ")"
        ).fetchone()["n"]
        last_activity = self.conn.execute(
            "SELECT MAX(hashed_at) AS t FROM files WHERE status='active'"
        ).fetchone()["t"]
        pending = self.conn.execute(
            "SELECT COUNT(*) AS n FROM files WHERE status='active' AND (phash_0 IS NULL OR compared=0)"
        ).fetchone()["n"]
        return {
            "scan_roots": scan_roots,
            "file_count": file_count,
            "group_count": group_count,
            "total_size": total_size,
            "last_activity": last_activity,
            "pending": pending,
        }

    def get_file(self, file_id):
        return self.conn.execute("SELECT * FROM files WHERE id=?", (file_id,)).fetchone()

    def get_all_file_paths(self):
        """(id, path) fuer WIRKLICH ALLE erfassten Dateien, unabhaengig von Status
        und Gruppenmitgliedschaft -- Grundlage fuer die globale Metadaten-Suche
        (z.B. einen ueberall gleich eingegebenen Platzhaltername ueber die ganze
        Sammlung finden, nicht nur innerhalb von Dublettengruppen)."""
        return [(r["id"], r["path"]) for r in self.conn.execute("SELECT id, path FROM files")]

    def set_file_status(self, file_id, status):
        self.conn.execute("UPDATE files SET status=? WHERE id=?", (status, file_id))
        self.conn.commit()

    # --- Markierungen (ueberleben App-Neustarts, siehe _migrate) ---
    def get_marked_file_ids(self):
        return {r["id"] for r in self.conn.execute("SELECT id FROM files WHERE marked=1")}

    def get_group_mark_status(self):
        """Fuer jede Gruppe: Gesamtzahl Mitglieder und Anzahl davon markierter
        Mitglieder. Grundlage, um beim Start die Touched-/Gefahren-Faerbung der
        Gruppenliste aus den (persistierten) Markierungen wiederherzustellen --
        sonst waeren die Markierungen zwar geladen, aber ohne die passende
        Zeilenfarbe, bis man erneut etwas an der Gruppe veraendert."""
        rows = self.conn.execute(
            "SELECT mgf.group_id AS group_id, COUNT(*) AS total, SUM(f.marked) AS marked_count "
            "FROM match_group_files mgf JOIN files f ON f.id = mgf.file_id "
            "GROUP BY mgf.group_id"
        ).fetchall()
        return {r["group_id"]: (r["total"], r["marked_count"] or 0) for r in rows}

    def set_marked(self, file_id, marked: bool):
        self.conn.execute("UPDATE files SET marked=? WHERE id=?", (1 if marked else 0, file_id))
        self.conn.commit()

    def set_marked_bulk(self, file_ids, marked: bool):
        value = 1 if marked else 0
        self.conn.executemany(
            "UPDATE files SET marked=? WHERE id=?", [(value, fid) for fid in file_ids]
        )
        self.conn.commit()

    def clear_all_marks(self):
        self.conn.execute("UPDATE files SET marked=0 WHERE marked=1")
        self.conn.commit()

    def update_file_path(self, file_id, new_path):
        self.conn.execute("UPDATE files SET path=? WHERE id=?", (new_path, file_id))
        self.conn.commit()

    # --- rejected pairs ---
    def reject_pair(self, id_a, id_b):
        a, b = sorted((id_a, id_b))
        self.conn.execute(
            "INSERT OR IGNORE INTO rejected_pairs (file_id_a, file_id_b) VALUES (?, ?)", (a, b)
        )
        self.conn.commit()

    def is_pair_rejected(self, id_a, id_b):
        a, b = sorted((id_a, id_b))
        row = self.conn.execute(
            "SELECT 1 FROM rejected_pairs WHERE file_id_a=? AND file_id_b=?", (a, b)
        ).fetchone()
        return row is not None

    # --- groups ---
    def create_group(self, threshold, file_distance_pairs):
        cur = self.conn.execute("INSERT INTO match_groups (threshold) VALUES (?)", (threshold,))
        group_id = cur.lastrowid
        self.conn.executemany(
            "INSERT INTO match_group_files (group_id, file_id, distance) VALUES (?, ?, ?)",
            [(group_id, fid, dist) for fid, dist in file_distance_pairs],
        )
        self.conn.commit()
        return group_id

    def get_group_member_files_in_folder(self, folder: str):
        """Alle Dateien, die Teil irgendeiner Dublettengruppe sind UND im
        angegebenen Ordner liegen -- Grundlage fuer ordnerweites Markieren ueber
        Gruppengrenzen hinweg (ein Ordner kann mehrere, getrennte Dublettencluster
        enthalten, z.B. mehrere Serienbilder eines Ereignisses in unterschiedlichen
        Gruppen). Gibt dicts mit file_id/group_id/path zurueck.

        BEWUSST ohne status-Filter: get_group_files() (die Kartenansicht) zeigt
        Gruppenmitglieder unabhaengig von ihrem Status (auch 'deleted'/'missing'),
        wenn sie noch in match_group_files verknuepft sind -- ein Status-Filter
        hier wuerde genau solche Dateien beim ordnerweiten Markieren stillschweigend
        uebergehen, obwohl sie als Karte sichtbar sind."""
        rows = self.conn.execute(
            "SELECT DISTINCT f.id AS file_id, mgf.group_id AS group_id, f.path AS path "
            "FROM files f JOIN match_group_files mgf ON mgf.file_id = f.id"
        ).fetchall()
        return [dict(r) for r in rows if str(Path(r["path"]).parent) == folder]

    def get_groups_for_file(self, file_id):
        return [
            r["group_id"]
            for r in self.conn.execute(
                "SELECT group_id FROM match_group_files WHERE file_id=?", (file_id,)
            ).fetchall()
        ]

    def add_match(self, new_file_id, matches, threshold):
        """matches: Liste von (andere_file_id, distanz). Legt bei Bedarf eine neue
        Gruppe an oder haengt die Datei an vorhandene Gruppen an (fuehrt sie
        zusammen, falls die Treffer in mehrere bestehende Gruppen fallen)."""
        touched_groups = set()
        for other_id, _ in matches:
            touched_groups.update(self.get_groups_for_file(other_id))

        if touched_groups:
            group_id = min(touched_groups)
            for gid in touched_groups:
                if gid == group_id:
                    continue
                self.conn.execute(
                    "UPDATE OR IGNORE match_group_files SET group_id=? WHERE group_id=?",
                    (group_id, gid),
                )
                self.conn.execute("DELETE FROM match_group_files WHERE group_id=?", (gid,))
                self.conn.execute("DELETE FROM match_groups WHERE id=?", (gid,))
        else:
            cur = self.conn.execute("INSERT INTO match_groups (threshold) VALUES (?)", (threshold,))
            group_id = cur.lastrowid
            for other_id, _ in matches:
                self.conn.execute(
                    "INSERT OR IGNORE INTO match_group_files (group_id, file_id, distance) VALUES (?, ?, 0)",
                    (group_id, other_id),
                )

        best_distance = min(dist for _, dist in matches)
        self.conn.execute(
            "INSERT OR REPLACE INTO match_group_files (group_id, file_id, distance) VALUES (?, ?, ?)",
            (group_id, new_file_id, best_distance),
        )
        self.conn.commit()
        return group_id

    def get_groups(self):
        return self.conn.execute("SELECT * FROM match_groups WHERE reviewed=0 ORDER BY id").fetchall()

    def get_group_files(self, group_id):
        # Groesste Datei zuerst -- auf Nutzerwunsch die Standardsortierung im Detailbereich.
        return self.conn.execute(
            "SELECT f.*, mgf.distance FROM match_group_files mgf "
            "JOIN files f ON f.id = mgf.file_id WHERE mgf.group_id=? ORDER BY f.size DESC",
            (group_id,),
        ).fetchall()

    def get_groups_with_stats(self):
        """Wie get_groups(), angereichert um Bildanzahl, Gesamtgroesse und den
        Ordner der groessten Datei -- Grundlage fuer die Sortieroptionen der Liste."""
        groups = self.get_groups()
        result = []
        for g in groups:
            files = self.get_group_files(g["id"])
            if len(files) < 2:
                # Ohne mindestens 2 Bilder ist es keine Dublettengruppe mehr
                # (z.B. nachdem markierte Bilder geloescht wurden).
                continue
            largest = files[0]  # bereits nach Groesse absteigend sortiert
            result.append({
                "id": g["id"],
                "count": len(files),
                "total_size": sum(f["size"] or 0 for f in files),
                "largest_dir": str(Path(largest["path"]).parent),
                "file_ids": [f["id"] for f in files],
            })
        return result

    # --- Vorschlagslisten fuer den Metadaten-Dialog ---
    def get_known_persons(self):
        return [r["name"] for r in self.conn.execute("SELECT name FROM known_persons ORDER BY name")]

    def add_known_persons(self, names):
        self.conn.executemany(
            "INSERT OR IGNORE INTO known_persons (name) VALUES (?)", [(n,) for n in names if n]
        )
        self.conn.commit()

    def get_known_locations(self):
        return [r["name"] for r in self.conn.execute("SELECT name FROM known_locations ORDER BY name")]

    def add_known_locations(self, names):
        self.conn.executemany(
            "INSERT OR IGNORE INTO known_locations (name) VALUES (?)", [(n,) for n in names if n]
        )
        self.conn.commit()

    def replace_known_persons(self, names):
        """Ersetzt die komplette Vorschlagsliste (fuer die Verwaltung in den
        Einstellungen) -- im Unterschied zu add_known_persons() werden hier auch
        Namen ENTFERNT, die nicht mehr in der uebergebenen Liste stehen. Ruehrt
        NIE an den eigentlichen Bilddateien, nur an dieser Vorschlagsliste."""
        self.conn.execute("DELETE FROM known_persons")
        self.conn.executemany(
            "INSERT INTO known_persons (name) VALUES (?)", [(n,) for n in names if n]
        )
        self.conn.commit()

    def replace_known_locations(self, names):
        self.conn.execute("DELETE FROM known_locations")
        self.conn.executemany(
            "INSERT INTO known_locations (name) VALUES (?)", [(n,) for n in names if n]
        )
        self.conn.commit()

    def mark_group_reviewed(self, group_id):
        self.conn.execute("UPDATE match_groups SET reviewed=1 WHERE id=?", (group_id,))
        self.conn.commit()

    def remove_file_from_groups(self, file_id):
        self.conn.execute("DELETE FROM match_group_files WHERE file_id=?", (file_id,))
        self.conn.commit()

    def prune_undersized_groups(self):
        """Entfernt Gruppen, die z.B. durch Loeschen markierter Bilder auf 0 oder
        1 verbliebene Mitglieder geschrumpft sind -- ohne mindestens 2 Bilder ist
        es keine Dublettengruppe mehr. Gibt die entfernten Gruppen-IDs zurueck."""
        rows = self.conn.execute(
            "SELECT id FROM match_groups WHERE id IN ("
            "  SELECT group_id FROM match_group_files GROUP BY group_id HAVING COUNT(*) < 2"
            ") OR id NOT IN (SELECT DISTINCT group_id FROM match_group_files)"
        ).fetchall()
        group_ids = [r["id"] for r in rows]
        for gid in group_ids:
            self.conn.execute("DELETE FROM match_group_files WHERE group_id=?", (gid,))
            self.conn.execute("DELETE FROM match_groups WHERE id=?", (gid,))
        self.conn.commit()
        return group_ids

    # --- settings ---
    def get_setting(self, key, default=None):
        row = self.conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row["value"] if row else default

    def set_setting(self, key, value):
        self.conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, str(value)),
        )
        self.conn.commit()
