"""Qt stylesheet for the light and dark themes (same palette as the web app)."""
from PySide6.QtCore import Qt

LIGHT = dict(bg="#edf1f4", surface="#ffffff", surface2="#f4f7f9", border="#d5dde3", text="#13212b", muted="#566772",
             accent="#1f5fd1", accent_ink="#ffffff", good="#1e9e6a", warn="#c77d0a", bad="#d4443b")
DARK = dict(bg="#0d151c", surface="#141f29", surface2="#1a2733", border="#26343f", text="#e6edf2", muted="#92a3b0",
            accent="#6aa1ff", accent_ink="#0d151c", good="#3dcb8d", warn="#f0a93b", bad="#f26b60")


def palette(dark: bool) -> dict:
    return DARK if dark else LIGHT


def is_dark(theme: str, app) -> bool:
    if theme == "dark":
        return True
    if theme == "light":
        return False
    try:  # Qt 6.5+
        return app.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except AttributeError:
        return False


def build_qss(dark: bool) -> str:
    p = palette(dark)
    return """
QWidget {{ background: {bg}; color: {text}; font-size: 14px; }}
QLabel, QCheckBox {{ background: transparent; }}
QFrame#card, QFrame#stat {{ background: {surface}; border: 1px solid {border}; border-radius: 10px; }}
QFrame#stat QLabel, QFrame#card QLabel {{ background: transparent; }}
QFrame#sidebar {{ background: {surface}; border-right: 1px solid {border}; }}
QPushButton {{ background: {surface}; border: 1px solid {border}; border-radius: 8px; padding: 8px 14px; font-weight: 600; }}
QPushButton:hover {{ background: {surface2}; }}
QPushButton:disabled {{ color: {muted}; }}
QPushButton#primary {{ background: {accent}; color: {accent_ink}; border-color: {accent}; }}
QPushButton#primary:disabled {{ background: {surface2}; color: {muted}; border-color: {border}; }}
QPushButton#danger {{ color: {bad}; border-color: {bad}; }}
QPushButton#nav {{ text-align: left; border: none; background: transparent; padding: 10px 14px; color: {muted}; border-radius: 8px; }}
QPushButton#nav:checked {{ background: {surface2}; color: {text}; }}
QLabel#title {{ font-size: 22px; font-weight: 700; }}
QLabel#brand {{ font-size: 18px; font-weight: 700; padding: 4px 14px 14px 14px; }}
QLabel#muted {{ color: {muted}; }}
QLabel#cardTitle {{ color: {muted}; font-weight: 600; font-size: 12px; }}
QLabel#cardValue {{ font-size: 20px; font-weight: 700; }}
QLabel#cardValue[level="good"] {{ color: {good}; }}
QLabel#cardValue[level="warn"] {{ color: {warn}; }}
QLabel#cardValue[level="bad"] {{ color: {bad}; }}
QLabel#pill {{ border: 1px solid {border}; border-radius: 11px; padding: 3px 12px; color: {muted}; font-weight: 600; }}
QLabel#pill[live="true"] {{ color: {good}; border-color: {good}; }}
QLabel#video {{ background: #0a1016; color: #9fb0bd; border-radius: 10px; }}
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QDateEdit {{ background: {surface}; border: 1px solid {border}; border-radius: 6px; padding: 5px 8px; }}
QComboBox QAbstractItemView {{ background: {surface}; selection-background-color: {surface2}; selection-color: {text}; }}
QTableWidget, QListWidget, QTextEdit {{ background: {surface}; border: 1px solid {border}; border-radius: 8px; gridline-color: {border}; selection-background-color: {surface2}; selection-color: {text}; }}
QHeaderView::section {{ background: {surface2}; border: none; border-bottom: 1px solid {border}; padding: 6px; font-weight: 600; color: {muted}; }}
QProgressBar {{ background: {surface2}; border: 1px solid {border}; border-radius: 6px; text-align: center; height: 14px; }}
QProgressBar::chunk {{ background: {accent}; border-radius: 5px; }}
QScrollArea {{ border: none; }}
QCheckBox::indicator {{ width: 16px; height: 16px; }}
""".format(**p)
