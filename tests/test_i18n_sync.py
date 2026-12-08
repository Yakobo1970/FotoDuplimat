"""Uebersetzungen: EN und FR haben dieselben Schluessel, und in jeder Uebersetzung kommen
dieselben {Platzhalter} vor wie im deutschen Originaltext (sonst bricht tr() zur Laufzeit)."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def placeholders(text):
    return sorted(re.findall(r"\{(\w+)\}", text))


def main():
    import i18n

    en, fr = i18n.TRANSLATIONS["en"], i18n.TRANSLATIONS["fr"]
    assert set(en) == set(fr), (set(en) ^ set(fr))
    print(f"EN und FR haben dieselben {len(en)} Schluessel: PASS")

    problems = []
    for lang, table in (("en", en), ("fr", fr)):
        for de, text in table.items():
            if placeholders(de) != placeholders(text):
                problems.append((lang, de[:60], placeholders(de), placeholders(text)))
    assert not problems, problems
    print("Platzhalter in allen Uebersetzungen identisch zum Original: PASS")

    # Die neuen Texte dieser Version muessen wirklich uebersetzt sein.
    for key in ("Vorheriges Bild", "Nächstes Bild", "Nach Updates suchen", "Update {v} verfügbar",
                "Spenden via PayPal", "Schließen"):
        assert key in en and key in fr and en[key] != key and fr[key] != key, key
    i18n.set_language("fr")
    assert i18n.tr("Update {v} verfügbar", v="1.2.3") == "Mise à jour 1.2.3 disponible"
    i18n.set_language("en")
    assert i18n.tr("Update {v} verfügbar", v="1.2.3") == "Update 1.2.3 available"
    i18n.set_language("de")
    assert i18n.tr("Update {v} verfügbar", v="1.2.3") == "Update 1.2.3 verfügbar"
    print("Neue Texte uebersetzt (DE/EN/FR): PASS")
    print("I18N SYNC TEST: PASS")


if __name__ == "__main__":
    main()
