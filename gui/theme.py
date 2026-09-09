DARK_QSS = """
QWidget { background-color: #1e1e1e; color: #e8e8e8; }
QMainWindow, QDialog { background-color: #1e1e1e; }
QPushButton { background-color: #333; color: #e8e8e8; border: 1px solid #555; padding: 4px 10px; border-radius: 3px; }
QPushButton:hover { background-color: #444; }
QPushButton:disabled { color: #777; background-color: #2a2a2a; }
QListWidget, QLineEdit, QSpinBox, QComboBox { background-color: #262626; color: #e8e8e8; border: 1px solid #444; }
QListWidget::item:selected { background-color: #3a5a8a; }
QMenuBar, QMenu { background-color: #262626; color: #e8e8e8; }
QMenu::item:selected { background-color: #3a5a8a; }
QStatusBar { background-color: #1e1e1e; color: #ccc; }
QProgressBar { background-color: #262626; color: #e8e8e8; border: 1px solid #444; text-align: center; }
QProgressBar::chunk { background-color: #4a7fd6; }
QScrollArea { background-color: #1e1e1e; }
QFrame { background-color: #232323; }
QLabel { color: #e8e8e8; }
"""

LIGHT_QSS = """
QWidget { background-color: #f4f4f4; color: #202020; }
QMainWindow, QDialog { background-color: #f4f4f4; }
QPushButton { background-color: #e6e6e6; color: #202020; border: 1px solid #bbb; padding: 4px 10px; border-radius: 3px; }
QPushButton:hover { background-color: #dcdcdc; }
QPushButton:disabled { color: #999; background-color: #eee; }
QListWidget, QLineEdit, QSpinBox, QComboBox { background-color: #ffffff; color: #202020; border: 1px solid #ccc; }
QListWidget::item:selected { background-color: #cfe0ff; }
QMenuBar, QMenu { background-color: #ffffff; color: #202020; }
QMenu::item:selected { background-color: #cfe0ff; }
QStatusBar { background-color: #f4f4f4; color: #333; }
QProgressBar { background-color: #ffffff; color: #202020; border: 1px solid #ccc; text-align: center; }
QProgressBar::chunk { background-color: #4a7fd6; }
QScrollArea { background-color: #f4f4f4; }
QFrame { background-color: #ffffff; }
QLabel { color: #202020; }
"""

THEMES = {"dark": DARK_QSS, "light": LIGHT_QSS}

# Hintergrundfarbe fuer Gruppenzeilen, an denen der User bereits etwas veranlasst
# hat (markiert, "nur dieses behalten" ...) -- dunkel: heller als der Standard-
# Hintergrund, hell: dunkler, damit es in beiden Themes auffaellt.
TOUCHED_ROW_COLORS = {"dark": "#33415c", "light": "#d9e6fb"}

# Warnfarbe fuer Gruppen, bei denen ALLE Bilder markiert sind -- beim Loeschen
# bliebe dort kein einziges Bild uebrig. Ueberschreibt die normale Touched-Farbe.
DANGER_ROW_COLORS = {"dark": "#5c3333", "light": "#f7cccc"}


def apply_theme(app, theme_name: str):
    app.setStyleSheet(THEMES.get(theme_name, DARK_QSS))
