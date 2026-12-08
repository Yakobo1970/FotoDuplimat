"""Fuehrt alle tests/test_*.py nacheinander aus (je eigener Prozess, Qt offscreen).

    .venv\\Scripts\\python.exe tests\\run_all.py
"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "FOTODUPLIMAT_UPDATE_TEST": "0.0.0"}
    failed = []
    for test in sorted(HERE.glob("test_*.py")):
        result = subprocess.run([sys.executable, str(test)], env=env, capture_output=True,
                                text=True, encoding="utf-8", errors="replace")
        status = "ok" if result.returncode == 0 else "FEHLER"
        print(f"{status:7} {test.name}")
        if result.returncode != 0:
            failed.append(test.name)
            print((result.stdout + result.stderr)[-1500:])
    print("ALLE TESTS GRUEN" if not failed else f"FEHLGESCHLAGEN: {', '.join(failed)}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
