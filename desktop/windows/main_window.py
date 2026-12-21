from PySide6.QtWidgets import QButtonGroup, QFrame, QHBoxLayout, QLabel, QMainWindow, QPushButton, QStackedWidget, QVBoxLayout, QWidget

from desktop.windows.analytics_page import AnalyticsPage
from desktop.windows.dashboard_page import DashboardPage
from desktop.windows.history_page import HistoryPage
from desktop.windows.settings_page import SettingsPage


class MainWindow(QMainWindow):
    def __init__(self, ctx):
        super().__init__()
        self.setWindowTitle("PostureAI")
        self.resize(1200, 780)
        root = QWidget()
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(200)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(10, 16, 10, 16)
        brand = QLabel("PostureAI")
        brand.setObjectName("brand")
        sl.addWidget(brand)

        self.dashboard = DashboardPage(ctx)
        self.pages = QStackedWidget()
        group = QButtonGroup(self)
        group.setExclusive(True)
        entries = [("Dashboard", self.dashboard), ("Analytics", AnalyticsPage(ctx)), ("History", HistoryPage(ctx)), ("Settings", SettingsPage(ctx))]
        for i, (label, page) in enumerate(entries):
            btn = QPushButton(label)
            btn.setObjectName("nav")
            btn.setCheckable(True)
            btn.setChecked(i == 0)
            group.addButton(btn, i)
            sl.addWidget(btn)
            self.pages.addWidget(page)
        sl.addStretch()
        note = QLabel("Runs on this computer.\nCamera images are never uploaded or saved.")
        note.setObjectName("muted")
        note.setWordWrap(True)
        sl.addWidget(note)
        group.idClicked.connect(self.pages.setCurrentIndex)
        layout.addWidget(side)
        layout.addWidget(self.pages, 1)
        self.setCentralWidget(root)

    def closeEvent(self, event):
        self.dashboard.shutdown()
        super().closeEvent(event)
