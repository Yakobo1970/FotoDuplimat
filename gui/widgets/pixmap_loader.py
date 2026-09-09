import os
import threading

from PySide6.QtGui import QImage, QPixmap

LOAD_TIMEOUT_SECONDS = 2.0


def _load_qimage_blocking(path, result_holder):
    if not os.path.isfile(path):
        result_holder.append(QImage())
        return
    image = QImage(path)
    if not image.isNull():
        result_holder.append(image)
        return
    try:
        from PIL import Image
        with Image.open(path) as img:
            img = img.convert("RGBA")
            data = img.tobytes("raw", "RGBA")
            # .copy(): erzwingt eine eigene Kopie der Pixeldaten, statt nur auf
            # den gleich freigegebenen Python-Puffer zu zeigen -- noetig, weil
            # das QImage hier ueber Thread-Grenzen zurueckgereicht wird.
            result_holder.append(QImage(data, img.width, img.height, QImage.Format_RGBA8888).copy())
    except Exception:
        result_holder.append(QImage())


def load_pixmap(path: str, timeout: float = LOAD_TIMEOUT_SECONDS) -> QPixmap:
    """Laedt ein Bild als QPixmap fuer die Vorschau, mit harter Zeitbegrenzung.

    Qt kennt PSD, PCX, JXL und HEIC/HEIF nicht nativ (im Gegensatz zu Pillow,
    das dieselben Dateien beim Hashen bereits klaglos liest) -- deshalb hier
    ein Pillow-Fallback, sobald Qts eigener Loader eine leere Pixmap liefert.

    Der Zeitlimit ist keine Kosmetik, sondern eine Absturzbremse: Sowohl
    QImage() als auch Pillow koennen bei einer waehrenddessen geloeschten,
    gesperrten oder nicht mehr erreichbaren Datei (z.B. Netzlaufwerk) fuer
    viele Sekunden bis unbegrenzt blockieren, statt schnell zu scheitern --
    das haengt sonst die gesamte GUI auf, sogar noch vor dem ersten
    sichtbaren Fenster. Der Ladevorgang laeuft deshalb in einem Daemon-Thread:
    wird das Zeitlimit ueberschritten, gibt load_pixmap sofort eine leere
    Pixmap zurueck und der (dann verwaiste) Thread stirbt spaetestens mit
    dem Beenden der App, ohne sie am Schliessen zu hindern.

    QImage statt QPixmap wird im Hintergrund-Thread geladen, weil QPixmap
    in Qt nicht threadsicher ist -- die Umwandlung in QPixmap passiert erst
    hier wieder im GUI-Thread."""
    result = []
    thread = threading.Thread(target=_load_qimage_blocking, args=(path, result), daemon=True)
    thread.start()
    thread.join(timeout)
    if not result or result[0].isNull():
        return QPixmap()
    return QPixmap.fromImage(result[0])
