"""Erzeugt assets/icon.ico aus dem Quell-Logo (mehrere Aufloesungen fuer Windows)."""
from pathlib import Path

from PIL import Image

SOURCE = Path(__file__).resolve().parent.parent / "assets" / "logo.png"
TARGET = Path(__file__).resolve().parent.parent / "assets" / "icon.ico"


def main():
    img = Image.open(SOURCE).convert("RGBA")
    sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    img.save(TARGET, format="ICO", sizes=sizes)
    print(f"Icon geschrieben: {TARGET}")


if __name__ == "__main__":
    main()
