from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from desktop.components.chart_widget import BarChart
from desktop.components.status_card import StatusCard
from desktop.themes import palette
from python_core.sessions.analytics import compare_sessions, daily_totals, summarize


def minutes(seconds: float) -> float:
    return round(seconds / 60, 1)


def human(seconds: float) -> str:
    s = int(seconds)
    return f"{s // 3600} h {s % 3600 // 60:02d} min" if s >= 3600 else f"{s // 60} min {s % 60:02d} s"


class AnalyticsPage(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 20, 24, 20)
        title = QLabel("Analytics")
        title.setObjectName("title")
        outer.addWidget(title)
        self.empty = QLabel("No sessions yet. Run a monitoring session and your charts will appear here.")
        self.empty.setObjectName("muted")
        outer.addWidget(self.empty)

        cards = QHBoxLayout()
        self.cards = {k: StatusCard(label) for k, label in
                      (("sessions", "Sessions"), ("time", "Monitored time"), ("share", "Good-posture share"), ("warn", "Distance warnings"), ("breaks", "Breaks taken"))}
        for c in self.cards.values():
            cards.addWidget(c)
        outer.addLayout(cards)

        grid = QGridLayout()
        self.posture_chart = BarChart("Good vs poor posture per day", "minutes")
        self.time_chart = BarChart("Monitoring time per day", "minutes")
        self.warn_chart = BarChart("Distance warnings per day")
        self.session_chart = BarChart("Recent sessions: good-posture share", "%")
        grid.addWidget(self.posture_chart, 0, 0)
        grid.addWidget(self.time_chart, 0, 1)
        grid.addWidget(self.warn_chart, 1, 0)
        grid.addWidget(self.session_chart, 1, 1)
        outer.addLayout(grid, 1)
        note = QLabel("Good-posture share = time in good posture divided by time a person was detected. It is a simple share of time, not a health score.")
        note.setObjectName("muted")
        note.setWordWrap(True)
        outer.addWidget(note)
        ctx.sessions_changed.connect(self.refresh)
        ctx.settings_changed.connect(self.refresh)
        self.refresh()

    def refresh(self):
        sessions = self.ctx.repo.list_sessions()
        self.empty.setVisible(not sessions)
        total = summarize(sessions)
        share = total["posture_indicator"]
        self.cards["sessions"].set_value(str(total["sessions"]))
        self.cards["time"].set_value(human(total["monitored_seconds"]))
        self.cards["share"].set_value("n/a" if share is None else f"{share}%")
        self.cards["warn"].set_value(str(total["distance_warnings"]))
        self.cards["breaks"].set_value(str(total["breaks"]))

        days = daily_totals(sessions)[-14:]
        labels = [d["date"][5:] for d in days]
        c = palette(self.ctx.settings["theme"] == "dark")
        self.posture_chart.set_data(labels, [
            ("Good", c["good"], [minutes(d["good_seconds"]) for d in days]),
            ("Needs adjustment", c["warn"], [minutes(d["needs_adjustment_seconds"]) for d in days]),
            ("Poor", c["bad"], [minutes(d["poor_seconds"]) for d in days])], stacked=True)
        self.time_chart.set_data(labels, [("Minutes", c["accent"], [minutes(d["monitored_seconds"]) for d in days])])
        self.warn_chart.set_data(labels, [("Warnings", c["warn"], [d["distance_warnings"] for d in days])])
        recent = compare_sessions(sessions, 10)
        self.session_chart.set_data([s["started_at"][5:10] for s in recent],
                                    [("Good-posture share", c["accent"], [s["posture_indicator"] for s in recent])], y_max=100)
