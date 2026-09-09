from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QVBoxLayout

from engine.formatting import format_bytes
from i18n import tr


class StartupChoiceDialog(QDialog):
    """Wird beim Start gezeigt, wenn bereits Scan-Ergebnisse gespeichert sind --
    etwa nach einem regulaeren vorigen Lauf oder einem Absturz mitten im Scan
    (z.B. durch gleichzeitig geloeschte/hinzugefuegte Dateien im Quellordner).
    Gibt dem User die Wahl, statt stillschweigend mit moeglicherweise
    unvollstaendigen Daten weiterzumachen."""

    def __init__(self, summary: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Vorherige Sitzung gefunden"))
        self.resize(460, 0)
        # Escape/Fenster schliessen soll sich wie "Weiterarbeiten" verhalten
        # (nicht-destruktiver Default), nicht wie "Neu beginnen".
        self._fresh_start = False

        layout = QVBoxLayout(self)

        intro = QLabel(tr("Es liegt bereits ein gespeicherter Scan-Stand vor:"))
        intro.setWordWrap(True)
        layout.addWidget(intro)

        layout.addWidget(self._build_summary_label(summary))

        if summary["pending"] > 0:
            hint = QLabel(tr(
                "Hinweis: {n} Datei(en) wurden noch nicht fertig gehasht oder verglichen — "
                "der letzte Lauf wurde vermutlich unterbrochen (z.B. durch Stop, Absturz oder "
                "Programmende während der Suche).",
                n=summary["pending"],
            ))
            hint.setWordWrap(True)
            layout.addWidget(hint)

        question = QLabel(tr(
            "Mit dem gespeicherten Stand weiterarbeiten, oder eine komplett neue, "
            "frische Suche beginnen? Bei \"Neu beginnen\" werden nur die Scan-Ergebnisse "
            "gelöscht (Quellordner und Einstellungen bleiben erhalten) — es werden dabei "
            "KEINE Dateien auf der Festplatte gelöscht."
        ))
        question.setWordWrap(True)
        layout.addWidget(question)

        buttons = QDialogButtonBox()
        self.resume_btn = buttons.addButton(tr("Weiterarbeiten"), QDialogButtonBox.AcceptRole)
        self.fresh_btn = buttons.addButton(tr("Neu beginnen"), QDialogButtonBox.DestructiveRole)
        self.resume_btn.setDefault(True)
        self.resume_btn.clicked.connect(self.accept)
        self.fresh_btn.clicked.connect(self._choose_fresh_start)
        layout.addWidget(buttons)

    def _choose_fresh_start(self):
        self._fresh_start = True
        self.accept()

    def _build_summary_label(self, summary):
        roots = summary["scan_roots"]
        if roots:
            folder_text = "\n".join(f"• {p}" for p in roots)
        else:
            folder_text = tr("(kein Quellordner gemerkt)")

        lines = [folder_text, ""]
        lines.append(tr("{n} Dateien erfasst", n=summary["file_count"]))
        lines.append(tr("{n} Dublettengruppen gefunden", n=summary["group_count"]))
        lines.append(tr("Gesamtgröße: {size}", size=format_bytes(summary["total_size"])))
        if summary["last_activity"]:
            lines.append(tr("Letzte Aktivität: {when}", when=summary["last_activity"]))

        label = QLabel("\n".join(lines))
        label.setWordWrap(True)
        return label

    def wants_fresh_start(self) -> bool:
        return self._fresh_start
