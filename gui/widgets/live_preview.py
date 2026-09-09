import os
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout

from engine.formatting import format_bytes
from gui.widgets.pixmap_loader import load_pixmap
from i18n import tr


class LivePreviewCard(QFrame):
    """Zeigt das gerade untersuchte Bild an, auch wenn (noch) keine Dublette gefunden wurde."""

    THUMB_SIZE = 260

    def __init__(self, path, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.StyledPanel)
        self.setFixedWidth(self.THUMB_SIZE + 24)

        layout = QVBoxLayout(self)

        badge = QLabel(tr("Wird gerade untersucht …"))
        badge.setStyleSheet("color: #4aa3ff; font-weight: bold;")
        layout.addWidget(badge)

        thumb_label = QLabel()
        thumb_label.setFixedSize(self.THUMB_SIZE, self.THUMB_SIZE)
        thumb_label.setAlignment(Qt.AlignCenter)
        thumb_label.setStyleSheet("background:#1e1e1e; border:1px solid #444;")
        pixmap = load_pixmap(path)
        width = height = None
        if not pixmap.isNull():
            width, height = pixmap.width(), pixmap.height()
            scaled = pixmap.scaled(
                self.THUMB_SIZE, self.THUMB_SIZE, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            thumb_label.setPixmap(scaled)
        else:
            thumb_label.setText(tr("Vorschau\nnicht verfügbar"))
        layout.addWidget(thumb_label)

        try:
            st = os.stat(path)
            size_text = format_bytes(st.st_size)
            date_text = datetime.fromtimestamp(st.st_mtime).strftime("%d.%m.%Y %H:%M")
        except OSError:
            size_text = "-"
            date_text = "-"

        dims_text = f"{width}×{height}" if width else "-"
        info = QLabel(
            f"{Path(path).name}\n{dims_text}  ·  {size_text}\n{date_text}\n\n"
            f"{tr('Noch keine Dublette gefunden.')}"
        )
        info.setWordWrap(True)
        layout.addWidget(info)

        path_label = QLabel(str(Path(path).parent))
        path_label.setWordWrap(True)
        path_label.setToolTip(path)
        path_label.setStyleSheet("font-size: 10px;")
        layout.addWidget(path_label)

        layout.addStretch(1)
