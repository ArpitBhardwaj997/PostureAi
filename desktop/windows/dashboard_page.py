from datetime import datetime

from PySide6.QtWidgets import QHBoxLayout, QLabel, QListWidget, QMessageBox, QPushButton, QVBoxLayout, QWidget

from desktop.components.status_card import StatusCard
from desktop.components.video_widget import VideoWidget
from desktop.worker import MonitorWorker

POSTURE_TEXT = {"good": "Good posture", "needs_adjustment": "Needs adjustment", "poor": "Poor posture", "not_detected": "Not detected"}
POSTURE_LEVEL = {"good": "good", "needs_adjustment": "warn", "poor": "bad", "not_detected": None}
DISTANCE_TEXT = {"too_close": "Too close", "comfortable": "Comfortable", "too_far": "Too far", "unable": "Unable to estimate"}
DISTANCE_LEVEL = {"too_close": "bad", "comfortable": "good", "too_far": "warn", "unable": None}
ISSUE_TEXT = {
    "shoulder_tilt": "Your shoulders are uneven.",
    "neck_inclination": "Your head is leaning to one side.",
    "head_drop": "Your head is sinking toward your shoulders.",
    "torso_inclination": "Your upper body is leaning.",
}
REASON_TEXT = {
    "no_face": "No face in view.",
    "face_too_small": "Your face is too small to measure. Move a little closer.",
    "face_clipped": "Part of your face is outside the frame.",
}


def clock(seconds: float) -> str:
    s = int(seconds)
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


class DashboardPage(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        self.worker = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 20, 24, 20)
        head = QHBoxLayout()
        title = QLabel("Dashboard")
        title.setObjectName("title")
        self.pill = QLabel("Camera off")
        self.pill.setObjectName("pill")
        head.addWidget(title)
        head.addStretch()
        head.addWidget(self.pill)
        outer.addLayout(head)

        body = QHBoxLayout()
        outer.addLayout(body, 1)
        left = QVBoxLayout()
        self.video = VideoWidget("The camera is off.\nPress Start monitoring and sit so both shoulders and ears are in view.")
        left.addWidget(self.video, 1)
        buttons = QHBoxLayout()
        self.start_btn = QPushButton("Start monitoring")
        self.start_btn.setObjectName("primary")
        self.stop_btn = QPushButton("Stop")
        self.break_btn = QPushButton("I took a break")
        self.start_btn.clicked.connect(self.start)
        self.stop_btn.clicked.connect(self.stop)
        self.break_btn.clicked.connect(self._take_break)
        for b in (self.start_btn, self.stop_btn, self.break_btn):
            buttons.addWidget(b)
        buttons.addStretch()
        left.addLayout(buttons)
        body.addLayout(left, 3)

        right = QVBoxLayout()
        self.posture = StatusCard("Posture")
        self.distance = StatusCard("Screen distance")
        self.timer = StatusCard("Session time")
        self.indicator = StatusCard("Good-posture share")
        row = QHBoxLayout()
        row.addWidget(self.timer)
        row.addWidget(self.indicator)
        alerts_title = QLabel("Alerts in this session")
        alerts_title.setObjectName("muted")
        self.alerts = QListWidget()
        self.alerts.setMaximumHeight(150)
        right.addWidget(self.posture)
        right.addWidget(self.distance)
        right.addLayout(row)
        right.addWidget(alerts_title)
        right.addWidget(self.alerts)
        right.addStretch()
        body.addLayout(right, 2)
        self._idle_ui()

    # ---- state ------------------------------------------------------------------
    def _idle_ui(self):
        self.pill.setText("Camera off")
        self.pill.setProperty("live", False)
        self.pill.style().unpolish(self.pill)
        self.pill.style().polish(self.pill)
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.break_btn.setEnabled(False)
        self.posture.set_value("Not monitoring")
        self.distance.set_value("Not monitoring")
        self.timer.set_value("00:00:00")
        self.indicator.set_value("n/a", "Needs about 10 s of detected posture")
        self.video.clear_frame()

    def start(self):
        if self.worker:
            return
        self.alerts.clear()
        self.worker = MonitorWorker(self.ctx.settings, parent=self)
        self.worker.frame_ready.connect(self.video.show_frame)
        self.worker.status_updated.connect(self._on_status)
        self.worker.alert_raised.connect(self._on_alert)
        self.worker.autosave.connect(self._on_autosave)
        self.worker.failed.connect(self._on_failed)
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.break_btn.setEnabled(True)
        self.pill.setText("Monitoring: camera is on")
        self.pill.setProperty("live", True)
        self.pill.style().unpolish(self.pill)
        self.pill.style().polish(self.pill)
        self.worker.start()

    def stop(self):
        worker, self.worker = self.worker, None
        if worker is None:
            return
        worker.request_stop()
        worker.wait(6000)
        record = worker.final_session
        if record and record["duration_seconds"] >= 5:
            try:
                self.ctx.save_session(record)
                share = record["posture_indicator"]
                QMessageBox.information(self, "Session saved",
                                        f"Length: {clock(record['duration_seconds'])}\n"
                                        f"Good-posture share: {'not enough detected time' if share is None else f'{share}%'}\n"
                                        f"Distance warnings: {record['distance_warning_count']}   Breaks: {record['break_count']}")
            except ValueError as exc:
                QMessageBox.warning(self, "PostureAI", f"Could not save the session: {exc}")
        self._idle_ui()

    def shutdown(self):
        self.stop()

    # ---- worker signals -------------------------------------------------------------
    def _on_status(self, s):
        issues = [ISSUE_TEXT[i] for i in s["issues"]] if s["posture"] in ("poor", "needs_adjustment") else []
        note = " ".join(issues) if issues else ("Sit so both shoulders and both ears are in view." if s["posture"] == "not_detected" else "")
        self.posture.set_value(POSTURE_TEXT[s["posture"]], note, POSTURE_LEVEL[s["posture"]])
        if s["distance"] == "unable":
            dnote = REASON_TEXT.get(s["reason"], "")
        elif s["calibrated"] and s["distance_cm"]:
            dnote = f"About {round(s['distance_cm'])} cm from the camera"
        else:
            dnote = "Relative estimate. Calibrate in Settings to see centimetres."
        self.distance.set_value(DISTANCE_TEXT[s["distance"]], dnote, DISTANCE_LEVEL[s["distance"]])
        self.timer.set_value(clock(s["elapsed"]))
        share = s["indicator"]
        self.indicator.set_value("n/a" if share is None else f"{share:.0f}%", "of detected time" if share is not None else "Needs about 10 s of detected posture")

    def _on_alert(self, alert):
        stamp = datetime.fromisoformat(alert["time"]).astimezone().strftime("%H:%M:%S")
        self.alerts.insertItem(0, f"{stamp}  {alert['message']}")
        self.ctx.notifier.notify(alert, self.ctx.settings)

    def _on_autosave(self, snapshot):
        try:
            self.ctx.save_session(snapshot)
        except ValueError:
            pass

    def _on_failed(self, message):
        QMessageBox.warning(self, "PostureAI", message)
        self.stop()

    def _take_break(self):
        if self.worker:
            self.worker.request_break()
