from datetime import date, datetime

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QDateEdit, QHBoxLayout, QHeaderView, QLabel, QMessageBox,
                               QPushButton, QTableWidget, QTableWidgetItem, QTextEdit, QVBoxLayout, QWidget)

from desktop.components.file_dialogs import export_json, import_json
from python_core.sessions.analytics import parse_iso, posture_indicator

COLUMNS = ["Started", "Length", "Good-posture share", "Poor", "Distance warnings", "Breaks", "Source"]
TYPE_TEXT = {"poor_posture": "Poor posture", "distance": "Too close", "break": "Break reminder"}


def human(seconds: float) -> str:
    s = int(seconds)
    return f"{s // 3600} h {s % 3600 // 60:02d} min" if s >= 3600 else f"{s // 60} min {s % 60:02d} s"


def qdate_to_date(q: QDate) -> date:
    return date(q.year(), q.month(), q.day())


class HistoryPage(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        self.shown = []
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 20, 24, 20)
        title = QLabel("History")
        title.setObjectName("title")
        outer.addWidget(title)

        bar = QHBoxLayout()
        self.filter_on = QCheckBox("Filter by date")
        self.from_date, self.to_date = QDateEdit(QDate.currentDate().addDays(-30)), QDateEdit(QDate.currentDate())
        for d in (self.from_date, self.to_date):
            d.setCalendarPopup(True)
            d.dateChanged.connect(self.refresh)
        self.filter_on.toggled.connect(self.refresh)
        export_btn, import_btn, self.delete_btn = QPushButton("Export shown"), QPushButton("Import JSON"), QPushButton("Delete selected")
        self.delete_btn.setObjectName("danger")
        export_btn.clicked.connect(lambda: export_json(self, self.ctx.repo.export_payload(self.shown), "postureai-sessions"))
        import_btn.clicked.connect(lambda: import_json(self, self.ctx))
        self.delete_btn.clicked.connect(self._delete)
        for w in (self.filter_on, QLabel("From"), self.from_date, QLabel("To"), self.to_date):
            bar.addWidget(w)
        bar.addStretch()
        for w in (export_btn, import_btn, self.delete_btn):
            bar.addWidget(w)
        outer.addLayout(bar)

        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self._show_detail)
        outer.addWidget(self.table, 2)
        self.empty = QLabel("No sessions match. Run a monitoring session or change the dates.")
        self.empty.setObjectName("muted")
        outer.addWidget(self.empty)
        self.detail = QTextEdit()
        self.detail.setReadOnly(True)
        outer.addWidget(self.detail, 1)
        ctx.sessions_changed.connect(self.refresh)
        self.refresh()

    def refresh(self, *_):
        sessions = self.ctx.repo.list_sessions()
        if self.ctx.repo.skipped_records:
            self.detail.setPlainText(f"{self.ctx.repo.skipped_records} unreadable record(s) were skipped.")
        if self.filter_on.isChecked():
            lo, hi = qdate_to_date(self.from_date.date()), qdate_to_date(self.to_date.date())
            sessions = [s for s in sessions if lo <= parse_iso(s["started_at"]).astimezone().date() <= hi]
        self.shown = list(reversed(sessions))
        self.empty.setVisible(not self.shown)
        self.table.setRowCount(len(self.shown))
        for row, s in enumerate(self.shown):
            share = posture_indicator(s)
            cells = [parse_iso(s["started_at"]).astimezone().strftime("%Y-%m-%d %H:%M"), human(s["duration_seconds"]),
                     "n/a" if share is None else f"{share}%", human(s["poor_seconds"]),
                     str(s["distance_warning_count"]), str(s["break_count"]), s["source"]]
            for col, text in enumerate(cells):
                self.table.setItem(row, col, QTableWidgetItem(text))

    def _selected(self):
        rows = self.table.selectionModel().selectedRows()
        return self.shown[rows[0].row()] if rows else None

    def _show_detail(self):
        s = self._selected()
        if not s:
            return
        share = posture_indicator(s)
        lines = [f"Started: {s['started_at']}", f"Ended: {s['ended_at']}", f"Length: {human(s['duration_seconds'])}",
                 f"Good-posture share: {'not enough detected time' if share is None else f'{share}%'}",
                 f"Good: {human(s['good_seconds'])}   Needs adjustment: {human(s['needs_adjustment_seconds'])}   "
                 f"Poor: {human(s['poor_seconds'])}   Not detected: {human(s['not_detected_seconds'])}",
                 f"Distance warnings: {s['distance_warning_count']}   Breaks: {s['break_count']}   Recorded by: {s['source']}",
                 f"Session ID: {s['id']}", "", "Alerts:"]
        lines += [f"  {e['time']}  {TYPE_TEXT.get(e['type'], e['type'])}: {e['message']}" for e in s["alert_events"]] or ["  none"]
        self.detail.setPlainText("\n".join(lines))

    def _delete(self):
        s = self._selected()
        if s and QMessageBox.question(self, "Delete session", "Delete this session? This cannot be undone.") == QMessageBox.StandardButton.Yes:
            self.ctx.repo.delete_session(s["id"])
            self.detail.clear()
            self.ctx.sessions_changed.emit()
