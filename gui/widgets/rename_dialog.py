from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox, QDialog, QDialogButtonBox, QGroupBox, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QRadioButton, QSpinBox, QVBoxLayout,
)

from i18n import tr


class RenameDialog(QDialog):
    """Umbenennen mehrerer markierter Dateien per Muster (Praefix / [alter
    Dateiname] / Nummerierung / Suffix), oder ein fester Name bei genau einer
    Datei. Die zuletzt genutzten Einstellungen werden in der DB gemerkt und
    die naechste Startnummer beim naechsten Aufruf automatisch vorgeschlagen."""

    def __init__(self, file_rows, db, parent=None):
        super().__init__(parent)
        self.file_rows = file_rows  # in Anzeige-Reihenfolge (Groesse absteigend)
        self.db = db
        self._plan = []

        self.setWindowTitle(tr("Markierte umbenennen"))
        self.resize(480, 0)
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel(tr("{n} Datei(en) markiert", n=len(file_rows))))

        self.fixed_radio = QRadioButton(tr("Fester Name"))
        self.pattern_radio = QRadioButton(tr("Muster"))
        layout.addWidget(self.fixed_radio)

        self.fixed_edit = QLineEdit()
        if file_rows:
            self.fixed_edit.setText(Path(file_rows[0]["path"]).stem)
        layout.addWidget(self.fixed_edit)

        layout.addWidget(self.pattern_radio)

        pattern_box = QGroupBox()
        pattern_layout = QVBoxLayout(pattern_box)

        prefix_row = QHBoxLayout()
        prefix_row.addWidget(QLabel(tr("Präfix:")))
        self.prefix_edit = QLineEdit(self.db.get_setting("rename_prefix", "") or "")
        prefix_row.addWidget(self.prefix_edit)
        pattern_layout.addLayout(prefix_row)

        self.old_name_checkbox = QCheckBox(tr("[alter Dateiname] einfügen"))
        self.old_name_checkbox.setChecked(self.db.get_setting("rename_use_old_name", "0") == "1")
        pattern_layout.addWidget(self.old_name_checkbox)

        numbering_row = QHBoxLayout()
        self.numbering_checkbox = QCheckBox(tr("Nummerierung (###)"))
        self.numbering_checkbox.setChecked(self.db.get_setting("rename_use_numbering", "1") == "1")
        numbering_row.addWidget(self.numbering_checkbox)
        numbering_row.addWidget(QLabel(tr("Stellen:")))
        self.width_spin = QSpinBox()
        self.width_spin.setRange(1, 6)
        self.width_spin.setValue(int(self.db.get_setting("rename_number_width", 3) or 3))
        numbering_row.addWidget(self.width_spin)
        numbering_row.addWidget(QLabel(tr("Start bei:")))
        self.start_spin = QSpinBox()
        self.start_spin.setRange(0, 999999)
        self.start_spin.setValue(int(self.db.get_setting("rename_next_number", 1) or 1))
        numbering_row.addWidget(self.start_spin)
        pattern_layout.addLayout(numbering_row)

        suffix_row = QHBoxLayout()
        suffix_row.addWidget(QLabel(tr("Suffix:")))
        self.suffix_edit = QLineEdit(self.db.get_setting("rename_suffix", "") or "")
        suffix_row.addWidget(self.suffix_edit)
        pattern_layout.addLayout(suffix_row)

        layout.addWidget(pattern_box)

        self.preview_label = QLabel()
        self.preview_label.setWordWrap(True)
        self.preview_label.setStyleSheet("color: #4aa3ff;")
        layout.addWidget(self.preview_label)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        if len(file_rows) == 1:
            self.fixed_radio.setChecked(True)
        else:
            self.fixed_radio.setEnabled(False)
            self.pattern_radio.setChecked(True)

        for widget in (
            self.fixed_radio, self.pattern_radio, self.fixed_edit, self.prefix_edit,
            self.old_name_checkbox, self.numbering_checkbox, self.width_spin,
            self.start_spin, self.suffix_edit,
        ):
            signal = getattr(widget, "toggled", None) or getattr(widget, "textChanged", None) \
                or getattr(widget, "valueChanged", None)
            if signal:
                signal.connect(self._update_preview)

        self._update_preview()

    # ---------------- Namensbildung ----------------
    def _build_pattern_name(self, old_path: Path, index: int) -> str:
        stem = self.prefix_edit.text()
        if self.old_name_checkbox.isChecked():
            stem += old_path.stem
        if self.numbering_checkbox.isChecked():
            number = self.start_spin.value() + index
            stem += str(number).zfill(self.width_spin.value())
        stem += self.suffix_edit.text()
        if not stem:
            stem = old_path.stem
        return stem + old_path.suffix

    def _build_fixed_name(self, old_path: Path) -> str:
        text = self.fixed_edit.text().strip()
        if not text:
            return old_path.name
        candidate = Path(text)
        if candidate.suffix:
            return text
        return text + old_path.suffix

    def _compute_plan(self):
        plan = []
        for index, row in enumerate(self.file_rows):
            old_path = Path(row["path"])
            if self.fixed_radio.isChecked():
                new_name = self._build_fixed_name(old_path)
            else:
                new_name = self._build_pattern_name(old_path, index)
            new_path = old_path.with_name(new_name)
            plan.append((row["id"], str(old_path), str(new_path)))
        return plan

    def _update_preview(self, *_args):
        plan = self._compute_plan()
        names = [Path(new).name for _fid, _old, new in plan[:3]]
        text = ", ".join(names)
        if len(plan) > 3:
            text += ", …"
        self.preview_label.setText(tr("Vorschau: {names}", names=text))

    # ---------------- Bestaetigung ----------------
    def _on_accept(self):
        plan = self._compute_plan()

        targets = [new for _fid, _old, new in plan]
        seen = set()
        duplicates = set()
        for t in targets:
            key = t.lower()
            if key in seen:
                duplicates.add(t)
            seen.add(key)
        if duplicates:
            QMessageBox.warning(
                self, tr("Markierte umbenennen"),
                tr("Mehrere Dateien würden denselben Namen erhalten:\n{names}", names="\n".join(sorted(duplicates))),
            )
            return

        old_paths_lower = {old.lower() for _fid, old, _new in plan}
        collisions = [
            new for _fid, old, new in plan
            if new.lower() != old.lower() and new.lower() not in old_paths_lower and Path(new).exists()
        ]
        if collisions:
            QMessageBox.warning(
                self, tr("Markierte umbenennen"),
                tr("Diese Zieldateien existieren bereits:\n{names}", names="\n".join(collisions)),
            )
            return

        self._plan = plan
        self._save_settings()
        self.accept()

    def _save_settings(self):
        if self.pattern_radio.isChecked():
            self.db.set_setting("rename_prefix", self.prefix_edit.text())
            self.db.set_setting("rename_suffix", self.suffix_edit.text())
            self.db.set_setting("rename_use_old_name", "1" if self.old_name_checkbox.isChecked() else "0")
            self.db.set_setting("rename_use_numbering", "1" if self.numbering_checkbox.isChecked() else "0")
            self.db.set_setting("rename_number_width", self.width_spin.value())
            if self.numbering_checkbox.isChecked():
                next_number = self.start_spin.value() + len(self.file_rows)
                self.db.set_setting("rename_next_number", next_number)

    def get_plan(self):
        """Liste von (file_id, alter_pfad, neuer_pfad) -- nur gueltig nach Accepted."""
        return self._plan
