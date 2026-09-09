import atexit
import json
import os
import subprocess
import sys
import threading
from datetime import datetime
from pathlib import Path

from i18n import tr

EXIFTOOL_PATH = Path(__file__).resolve().parent.parent / "assets" / "exiftool" / "exiftool.exe"

DATE_FORMAT = "%Y:%m:%d %H:%M:%S"

# Personen und Orte werden bewusst OHNE Koordinaten/Gesichtsrahmen gespeichert --
# in den XMP-IPTC-Extension-Feldern "PersonInImage" und "LocationShownSublocation",
# beides einfache Namenslisten fuers ganze Foto, ohne Positionsangabe. Das
# separate MWG-Regions-Schema fuer Gesichtsrahmen mit Koordinaten (und die
# strukturierten City/State/Country-Teilfelder von LocationShown) werden hier
# bewusst nicht verwendet -- ein einzelner freier Ortsname reicht fuer diesen Zweck.
PERSON_TAG = "XMP-iptcExt:PersonInImage"
LOCATION_TAG = "XMP-iptcExt:LocationShownSublocation"

# Zusaetzlicher Spiegel in IPTC:Keywords: ACDSee (und vermutlich weitere reine
# IPTC-Betrachter) liest/zeigt XMP-iptcExt:PersonInImage nachweislich NICHT an
# (per Session mit dem Nutzer direkt an echten Dateien verifiziert), aber das
# klassische Keywords-Feld schon. Eigene Praefixe halten unsere Eintraege von
# allen sonstigen (fremden) Keywords sauber getrennt -- nur Eintraege mit
# diesem Praefix werden von uns beim naechsten Schreiben ersetzt, alles andere
# bleibt unangetastet.
KEYWORDS_TAG = "IPTC:Keywords"
PERSON_KEYWORD_PREFIX = "Person|"
LOCATION_KEYWORD_PREFIX = "Ort|"


def is_available() -> bool:
    return EXIFTOOL_PATH.is_file()


# Ein einzelner, dauerhaft laufender ExifTool-Prozess ("-stay_open") fuer LESEN
# UND SCHREIBEN: ein normaler Einzelaufruf braucht ~100-130ms allein fuer den
# Prozessstart -- bei Gruppen mit tausenden Bildern (jede Karte liest ihre
# Metadaten beim Aufbau) summiert sich das auf Minuten, und beim Massen-Schreiben
# ueber "Metadaten der Markierten aendern" (viele Dateien auf einmal) waere es
# genauso spuerbar. Ueber die dauerhafte Session sinkt das auf ca. 10ms/Abfrage.
_session_lock = threading.Lock()
_session_proc = None

# Wie bei load_pixmap() (pixmap_loader.py): eine beschaedigte/pathologische
# Datei kann ExifTool intern zum Haengen bringen, ohne je "{ready}" zu senden.
# Ohne Zeitlimit wuerde das den GESAMTEN GUI-Thread fuer immer einfrieren --
# real aufgetreten bei einer TIF-Datei, deren Vorschau schon vorher nicht
# darstellbar war. Der Read laeuft deshalb in einem Daemon-Thread mit hartem
# Timeout; haengt die Session, wird der Prozess gekillt und beim naechsten
# Aufruf frisch gestartet, statt die App dauerhaft zu blockieren.
QUERY_TIMEOUT_SECONDS = 3.0


def _popen_kwargs():
    kwargs = {}
    if sys.platform == "win32":
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    return kwargs


def _get_session():
    global _session_proc
    if _session_proc is not None and _session_proc.poll() is None:
        return _session_proc
    if not is_available():
        return None
    _session_proc = subprocess.Popen(
        [str(EXIFTOOL_PATH), "-stay_open", "True", "-@", "-"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, bufsize=1, encoding="utf-8", errors="replace",
        **_popen_kwargs(),
    )
    return _session_proc


def _read_until_ready(proc):
    """Liest Zeilen bis zum '{ready}'-Marker, in einem Daemon-Thread mit hartem
    Zeitlimit. Gibt None zurueck, wenn das Zeitlimit ueberschritten wird (Session
    haengt) oder die Pipe unerwartet endet (Session gestorben)."""
    result = []

    def reader():
        lines = []
        while True:
            line = proc.stdout.readline()
            if not line:
                return  # Pipe zu -- result bleibt leer, Aufrufer erkennt das an []
            if line.strip() == "{ready}":
                result.append("".join(lines))
                return
            lines.append(line)

    thread = threading.Thread(target=reader, daemon=True)
    thread.start()
    thread.join(QUERY_TIMEOUT_SECONDS)
    return result[0] if result else None


def _query_session(args):
    """Fuehrt einen Lese- ODER Schreib-Befehl ueber die dauerhafte ExifTool-Session
    aus. Gibt None zurueck, wenn ExifTool fehlt, die Session abgebrochen ist oder die
    Antwort das Zeitlimit ueberschreitet -- der Aufrufer faellt dann auf
    Leerwerte zurueck, statt die GUI zu blockieren."""
    global _session_proc
    with _session_lock:
        proc = _get_session()
        if proc is None:
            return None
        try:
            for arg in (*args, "-execute"):
                proc.stdin.write(arg + "\n")
            proc.stdin.flush()
        except (BrokenPipeError, OSError, ValueError):
            _session_proc = None
            return None

        output = _read_until_ready(proc)
        if output is None:
            # Entweder haengt die Session (Zeitlimit) oder ist bereits tot (Pipe
            # zu) -- in beiden Faellen: Prozess hart beenden, naechster Aufruf
            # startet eine komplett frische Session, statt weiter zu blockieren.
            _session_proc = None
            try:
                proc.kill()
                proc.wait(timeout=2)
            except Exception:
                pass
            return None
        return output


def shutdown():
    """Beendet die Hintergrund-ExifTool-Session sauber. Wird beim App-Ende
    aufgerufen, damit kein verwaister exiftool-Prozess zurueckbleibt."""
    global _session_proc
    with _session_lock:
        proc = _session_proc
        _session_proc = None
    if proc is None or proc.poll() is not None:
        return
    try:
        proc.stdin.write("-stay_open\nFalse\n")
        proc.stdin.flush()
        proc.wait(timeout=3)
    except Exception:
        proc.kill()


atexit.register(shutdown)


def _as_list(value):
    if not value:
        return []
    # ExifTool liefert bei genau einem Eintrag einen blossen String statt
    # einer Liste mit einem Element.
    return [value] if isinstance(value, str) else list(value)


def read_metadata(path: str) -> dict:
    """Liest Aufnahmedatum, Personen- und Ort-Tags einer Bilddatei.
    Gibt bei Fehlern/leeren Feldern sinnvolle Leerwerte zurueck, statt zu werfen --
    der Dialog soll auch bei Dateien ohne bisherige Metadaten normal oeffnen."""
    result = {"capture_date": None, "persons": [], "locations": []}
    output = _query_session(["-json", "-DateTimeOriginal", f"-{PERSON_TAG}", f"-{LOCATION_TAG}", path])
    if not output:
        return result
    try:
        data = json.loads(output)[0]
    except (ValueError, IndexError, KeyError):
        return result
    raw_date = data.get("DateTimeOriginal")
    if raw_date:
        try:
            result["capture_date"] = datetime.strptime(raw_date, DATE_FORMAT)
        except ValueError:
            pass
    result["persons"] = _as_list(data.get("PersonInImage"))
    result["locations"] = _as_list(data.get("LocationShownSublocation"))
    return result


def _build_keyword_sync_args(path, persons, locations):
    """Baut die noetigen ExifTool-Argumente, um Personen/Orte zusaetzlich als
    "Person|Name"/"Ort|Name" in IPTC:Keywords zu spiegeln -- nur die jeweils
    betroffene Praefix-Gruppe wird ersetzt (abhaengig davon, ob persons/locations
    None sind oder nicht), alle anderen (fremden) Keywords bleiben unangetastet.
    Liest dafuer den aktuellen Keywords-Bestand ueber die Session (kein
    zusaetzlicher Prozessstart)."""
    output = _query_session(["-json", f"-{KEYWORDS_TAG}", path])
    existing = []
    if output:
        try:
            data = json.loads(output)[0]
            existing = _as_list(data.get("Keywords"))
        except (ValueError, IndexError, KeyError):
            pass

    result = []
    for kw in existing:
        if persons is not None and kw.startswith(PERSON_KEYWORD_PREFIX):
            continue  # wird unten aus der aktuellen persons-Liste neu aufgebaut
        if locations is not None and kw.startswith(LOCATION_KEYWORD_PREFIX):
            continue
        result.append(kw)
    if persons is not None:
        result.extend(f"{PERSON_KEYWORD_PREFIX}{name}" for name in persons)
    if locations is not None:
        result.extend(f"{LOCATION_KEYWORD_PREFIX}{name}" for name in locations)

    if result == existing:
        return []  # nichts geaendert -- kein unnoetiger Schreibvorgang
    if result:
        return [f"-{KEYWORDS_TAG}={kw}" for kw in result]
    return [f"-{KEYWORDS_TAG}="]


def write_metadata(
    path: str, capture_date: datetime = None, persons: list = None, locations: list = None
) -> None:
    """Schreibt Aufnahmedatum, Personen- und/oder Ort-Liste. Ein Parameter, der
    None bleibt, wird nicht angefasst; eine leere Liste loescht alle
    vorhandenen Eintraege des jeweiligen Felds. Wirft RuntimeError bei Fehlschlag."""
    if not is_available():
        raise RuntimeError(tr("ExifTool wurde nicht gefunden."))

    content_args = []
    if capture_date is not None:
        content_args.append(f"-DateTimeOriginal={capture_date.strftime(DATE_FORMAT)}")
    for tag, values in ((PERSON_TAG, persons), (LOCATION_TAG, locations)):
        if values is None:
            continue
        if values:
            for name in values:
                content_args.append(f"-{tag}={name}")
        else:
            content_args.append(f"-{tag}=")
    if persons is not None or locations is not None:
        content_args.extend(_build_keyword_sync_args(path, persons, locations))
    if not content_args:
        return  # nichts zu aendern -- Datei bleibt komplett unangetastet

    args = ["-overwrite_original"]
    if capture_date is None:
        # Kein -P mehr: sobald irgendetwas geschrieben wird, darf die mtime
        # sich aendern (z.B. damit ACDSee die Datei als geaendert erkennt und
        # ihre Metadaten neu einliest). Damit dabei keine Information verloren
        # geht, wird -- FALLS noch kein Aufnahmedatum gesetzt ist -- die
        # AKTUELLE mtime (bislang oft die einzige Datierungsspur bei alten,
        # unverschlagworteten Bestaenden) einmalig dauerhaft als DateTimeOriginal
        # uebernommen. Ist bereits eines gesetzt (durch den Nutzer oder durch
        # diesen Mechanismus bei einem frueheren Aufruf), bleibt es unangetastet
        # -- die mtime darf ab dann beliebig oft frei springen.
        existing_date = read_metadata(path).get("capture_date")
        if not existing_date:
            try:
                fallback = datetime.fromtimestamp(os.path.getmtime(path))
                args.append(f"-DateTimeOriginal={fallback.strftime(DATE_FORMAT)}")
            except (OSError, OverflowError, ValueError):
                pass
    args.extend(content_args)
    args.append(path)
    output = _query_session(args)
    if output is None:
        raise RuntimeError(tr("ExifTool antwortete nicht (Zeitüberschreitung)."))
    # "0 image files updated" allein ist KEIN Fehler -- das meldet ExifTool auch,
    # wenn es schlicht nichts zu aendern gab (z.B. eine leere Personen-Liste auf
    # eine Datei ohne vorhandenes Personen-Tag: "0 updated, 1 unchanged"). Ein
    # echter Fehlschlag zeigt sich ausschliesslich an "weren't updated due to errors".
    if "weren't updated" in output:
        raise RuntimeError(output.strip() or tr("ExifTool meldete einen Fehler."))
