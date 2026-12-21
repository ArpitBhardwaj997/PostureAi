from datetime import datetime, timezone

from PySide6.QtWidgets import QDialog, QDoubleSpinBox, QHBoxLayout, QLabel, QMessageBox, QProgressBar, QPushButton, QVBoxLayout

from desktop.components.video_widget import VideoWidget
from desktop.worker import MonitorWorker
from python_core.config import THRESHOLDS
from python_core.distance.estimator import Calibrator


class CalibrationDialog(QDialog):
    """Guided distance calibration. On success `self.result_calibration` holds the new reference."""

    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.worker = None
        self.calibrator = None
        self.result_calibration = None
        self.setWindowTitle("Calibrate screen distance")
        self.resize(560, 560)
        lay = QVBoxLayout(self)
        intro = QLabel("Sit in your normal, comfortable position. Measure the distance from your eyes to the screen with a ruler or tape "
                       "(arm's length is about 50-70 cm), enter it below, then press Start and keep still.")
        intro.setWordWrap(True)
        lay.addWidget(intro)
        row = QHBoxLayout()
        row.addWidget(QLabel("Distance (cm):"))
        self.reference = QDoubleSpinBox()
        self.reference.setRange(20, 200)
        self.reference.setValue(THRESHOLDS["distance"]["default_reference_cm"])
        row.addWidget(self.reference)
        row.addStretch()
        lay.addLayout(row)
        self.video = VideoWidget("Camera preview appears here")
        lay.addWidget(self.video, 1)
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        lay.addWidget(self.bar)
        self.message = QLabel("")
        self.message.setObjectName("muted")
        self.message.setWordWrap(True)
        lay.addWidget(self.message)
        buttons = QHBoxLayout()
        self.start_btn = QPushButton("Start")
        self.start_btn.setObjectName("primary")
        self.start_btn.clicked.connect(self.start)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        buttons.addStretch()
        buttons.addWidget(self.start_btn)
        buttons.addWidget(cancel)
        lay.addLayout(buttons)

    def start(self):
        try:
            self.calibrator = Calibrator(self.reference.value())
        except ValueError as exc:
            QMessageBox.warning(self, "PostureAI", str(exc))
            return
        self.start_btn.setEnabled(False)
        self.bar.setValue(0)
        self.message.setText("Starting the camera...")
        self.worker = MonitorWorker(self.ctx.settings, track_session=False, use_pose=False, parent=self)
        self.worker.frame_ready.connect(self.video.show_frame)
        self.worker.status_updated.connect(self._on_status)
        self.worker.failed.connect(self._on_failed)
        self.worker.start()

    def _on_status(self, status):
        if self.calibrator is None:
            return
        face = status.get("face")
        count = self.calibrator.add(face)
        self.bar.setValue(min(100, int(count / THRESHOLDS["distance"]["calibration_samples"] * 100)))
        if face is None:
            self.message.setText("No face in view. Look at the camera.")
        elif face["clipped"]:
            self.message.setText("Move back until your whole face is in view.")
        else:
            self.message.setText("Keep still and look at the screen.")
        if self.calibrator.ready:
            calibrator, self.calibrator = self.calibrator, None
            try:
                self.result_calibration = calibrator.result(datetime.now(timezone.utc).isoformat())
            except ValueError as exc:
                self._stop_worker()
                self.message.setText(str(exc))
                self.start_btn.setEnabled(True)
                return
            self._stop_worker()
            self.accept()

    def _on_failed(self, message):
        self._stop_worker()
        self.start_btn.setEnabled(True)
        self.message.setText(message)

    def _stop_worker(self):
        if self.worker:
            self.worker.request_stop()
            self.worker.wait(4000)
            self.worker = None
        self.video.clear_frame("Camera preview appears here")

    def done(self, result):
        self._stop_worker()
        super().done(result)
