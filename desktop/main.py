"""PostureAI desktop app. Run with:  python desktop/main.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QUrl  # noqa: E402
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap  # noqa: E402
from PySide6.QtWidgets import QApplication, QSystemTrayIcon  # noqa: E402

from desktop.context import AppContext  # noqa: E402
from desktop.themes import build_qss, is_dark, palette  # noqa: E402
from desktop.windows.main_window import MainWindow  # noqa: E402
from python_core.alerts.notifier import Notifier  # noqa: E402
from python_core.storage.repository import Repository  # noqa: E402

ALERT_SOUND = Path(__file__).resolve().parent / "assets" / "alert.wav"


def make_icon() -> QIcon:
    pix = QPixmap(64, 64)
    pix.fill(QColor(0, 0, 0, 0))
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor("#1f5fd1"))
    p.setPen(QColor("#1f5fd1"))
    p.drawEllipse(24, 6, 16, 16)
    p.drawRect(30, 26, 4, 32)
    p.drawRect(12, 30, 40, 4)
    p.end()
    return QIcon(pix)


def build_notifier(app, icon):
    tray = QSystemTrayIcon(icon, app)
    tray_ok = QSystemTrayIcon.isSystemTrayAvailable()
    if tray_ok:
        tray.show()

    sound = None
    try:
        from PySide6.QtMultimedia import QSoundEffect
        sound = QSoundEffect(app)
        sound.setSource(QUrl.fromLocalFile(str(ALERT_SOUND)))
        sound.setVolume(0.6)
    except ImportError:
        pass

    def show(title, message):
        if tray_ok:
            tray.showMessage(title, message, QSystemTrayIcon.MessageIcon.Information, 6000)
        else:
            print(f"[{title}] {message}")

    def play():
        sound.play() if sound else QApplication.beep()

    return Notifier(show_message=show, play_sound=play)


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("PostureAI")
    icon = make_icon()
    app.setWindowIcon(icon)
    ctx = AppContext(Repository(), build_notifier(app, icon))

    def apply_theme():
        dark = is_dark(ctx.settings["theme"], app)
        app.setProperty("themeColors", palette(dark))
        app.setStyleSheet(build_qss(dark))

    apply_theme()
    ctx.settings_changed.connect(apply_theme)
    window = MainWindow(ctx)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
