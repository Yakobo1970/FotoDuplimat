from PIL import Image
import imagehash

try:
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:
    pass

try:
    import pillow_jxl  # noqa: F401  (registers the JXL plugin on import)
except ImportError:
    pass

# Alle alten VisiPics-Formate plus die modernen, die VisiPics nicht kennt (webp, jxl, heic/heif).
SUPPORTED_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff",
    ".pcx", ".psd", ".webp", ".jxl", ".heic", ".heif",
}

HASH_SIZE = 8  # 8x8 -> 64-bit phash, Standardgröße von imagehash


def compute_hashes(path):
    """Liefert (width, height, format, [phash_0, phash_90, phash_180, phash_270])."""
    with Image.open(path) as img:
        img = img.convert("RGB")
        width, height = img.size
        fmt = img.format or ""
        hashes = []
        for angle in (0, 90, 180, 270):
            rotated = img.rotate(angle, expand=True) if angle else img
            hashes.append(str(imagehash.phash(rotated, hash_size=HASH_SIZE)))
        return width, height, fmt, hashes


def hex_hash_distance(hash_a: str, hash_b: str) -> int:
    # int(...): imagehash liefert einen numpy-Integer, den sqlite3 sonst falsch serialisiert
    return int(imagehash.hex_to_hash(hash_a) - imagehash.hex_to_hash(hash_b))


def best_rotation_distance(row_a, row_b) -> int:
    """Kleinste Hamming-Distanz zwischen zwei Dateien, auch wenn eine von beiden gedreht ist."""
    best = hex_hash_distance(row_a["phash_0"], row_b["phash_0"])
    for angle in (90, 180, 270):
        best = min(best, hex_hash_distance(row_a["phash_0"], row_b[f"phash_{angle}"]))
        best = min(best, hex_hash_distance(row_a[f"phash_{angle}"], row_b["phash_0"]))
    return best
