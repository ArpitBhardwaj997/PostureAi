"""Shared application state passed to every page."""
from PySide6.QtCore import QObject, Signal


class AppContext(QObject):
    settings_changed = Signal()
    sessions_changed = Signal()

    def __init__(self, repo, notifier):
        super().__init__()
        self.repo = repo
        self.notifier = notifier
        self.settings = repo.load_settings()

    def reload_settings(self):
        self.settings = self.repo.load_settings()
        self.settings_changed.emit()

    def save_settings(self, settings: dict):
        self.settings = self.repo.save_settings(settings)
        self.settings_changed.emit()

    def save_session(self, session: dict):
        self.repo.save_session(session)
        self.sessions_changed.emit()
