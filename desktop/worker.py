"""Background thread: camera -> detection -> posture/distance -> alerts -> session tracking.

The UI thread only receives finished results through signals. Frames never leave memory.
"""
import copy
import time

import cv2
import numpy as np
from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QImage

from python_core.alerts.alert_manager import AlertManager
from python_core.camera.capture import Camera
from python_core.config import MODELS_DIR, THRESHOLDS
from python_core.distance.estimator import DistanceEstimator, face_measure
from python_core.posture.engine import PostureEngine
from python_core.sessions.analytics import posture_indicator
from python_core.sessions.session_tracker import SessionTracker

TARGET_FPS = 12
COLORS_BGR = {"good": (94, 197, 34), "needs_adjustment": (11, 158, 245), "poor": (68, 68, 239), "not_detected": (160, 160, 160)}


def draw_overlay(frame, named, face, label):
    h, w = frame.shape[:2]
    color = COLORS_BGR.get(label, (255, 161, 106))
    thick = max(2, w // 220)

    def xy(p):
        return int(p["x"] * w), int(p["y"] * h)

    def ok(p):
        return p is not None and p["visibility"] >= 0.5

    if face:
        x0, y0 = int((face["cx"] - face["width"] / 2) * w), int((face["cy"] - face["height"] / 2) * h)
        cv2.rectangle(frame, (x0, y0), (x0 + int(face["width"] * w), y0 + int(face["height"] * h)), color, 1)
    if not named:
        return
    ls, rs = named["left_shoulder"], named["right_shoulder"]
    le, re_ = named["left_ear"], named["right_ear"]
    lh, rh = named.get("left_hip"), named.get("right_hip")
    if ok(ls) and ok(rs):
        cv2.line(frame, xy(ls), xy(rs), color, thick)
        mid_x = int((ls["x"] + rs["x"]) / 2 * w)  # plumb line through the shoulders
        mid_y = int((ls["y"] + rs["y"]) / 2 * h)
        for y in range(mid_y, 0, -12):
            cv2.line(frame, (mid_x, y), (mid_x, max(0, y - 5)), color, 1)
    if ok(ls) and ok(le):
        cv2.line(frame, xy(ls), xy(le), color, thick)
    if ok(rs) and ok(re_):
        cv2.line(frame, xy(rs), xy(re_), color, thick)
    if ok(lh) and ok(rh):
        cv2.line(frame, xy(lh), xy(rh), color, thick)
    for p in (ls, rs, le, re_, lh, rh):
        if ok(p):
            cv2.circle(frame, xy(p), max(3, w // 130), color, -1)


class MonitorWorker(QThread):
    frame_ready = Signal(QImage)
    status_updated = Signal(dict)
    alert_raised = Signal(dict)
    autosave = Signal(dict)
    failed = Signal(str)

    def __init__(self, settings: dict, track_session: bool = True, use_pose: bool = True, parent=None):
        super().__init__(parent)
        self.settings = copy.deepcopy(settings)
        self.track_session = track_session
        self.use_pose = use_pose
        self.final_session = None
        self._running = True
        self._break_requested = False

    def request_stop(self):
        self._running = False

    def request_break(self):
        self._break_requested = True

    def run(self):
        try:  # imported here so the window still opens (with a clear message) if MediaPipe is missing
            from python_core.detection.face_detector import FaceDetector
            from python_core.detection.pose_detector import PoseDetector
        except ImportError as exc:
            self.failed.emit(f"MediaPipe is not installed ({exc}). Run: pip install -r requirements.txt")
            return
        try:
            pose = PoseDetector(MODELS_DIR / "pose_landmarker_lite.task") if self.use_pose else None
            face_det = FaceDetector(MODELS_DIR / "face_landmarker.task")
        except Exception as exc:
            self.failed.emit(f"Could not load the AI models: {exc}")
            return
        cam = Camera(self.settings["camera_index"])
        if not cam.open():
            self.failed.emit("Could not open the camera. Close other apps that use it, or pick another camera in Settings.")
            face_det.close()
            if pose:
                pose.close()
            return
        try:
            self._loop(cam, pose, face_det)
        except Exception as exc:  # keep the UI alive and explain what happened
            self.failed.emit(f"Monitoring stopped because of an error: {exc}")
        finally:
            cam.release()
            face_det.close()
            if pose:
                pose.close()

    def _loop(self, cam, pose, face_det):
        s = self.settings
        engine = PostureEngine(s["posture_sensitivity"])
        estimator = DistanceEstimator(s["calibration"], s["distance_min_cm"], s["distance_max_cm"])
        now = time.time()
        tracker = SessionTracker(now, "desktop") if self.track_session else None
        alerts = AlertManager(s, now) if self.track_session else None
        last_ts, last_save, misses, interval = 0, now, 0, 1.0 / TARGET_FPS
        try:
            while self._running:
                started = time.time()
                frame = cam.read()
                if frame is None:
                    misses += 1
                    if misses > 30:
                        self.failed.emit("The camera stopped sending images.")
                        break
                    time.sleep(0.03)
                    continue
                misses = 0
                if s["mirror_preview"]:
                    frame = cv2.flip(frame, 1)
                h, w = frame.shape[:2]
                rgb = np.ascontiguousarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                ts = max(int(time.monotonic() * 1000), last_ts + 1)
                last_ts = ts

                named = pose.detect(rgb, ts) if pose else None
                face_points = face_det.detect(rgb, ts)
                face = face_measure(face_points) if face_points else None
                posture = engine.update(named, w / h) if self.use_pose else {"label": "not_detected", "issues": []}
                distance = estimator.update(face)

                now = time.time()
                if tracker:
                    if self._break_requested:
                        self._break_requested = False
                        alerts.register_break(now)
                        tracker.add_break()
                    tracker.update(now, posture["label"])
                    for alert in alerts.update(now, posture["label"], distance["status"]):
                        tracker.add_alert(alert)
                        self.alert_raised.emit(alert)
                    if now - last_save >= THRESHOLDS["session"]["autosave_seconds"]:
                        last_save = now
                        self.autosave.emit(tracker.snapshot(now))

                draw_overlay(frame, named, face, posture["label"] if self.use_pose else None)
                out = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                self.frame_ready.emit(QImage(out.data, w, h, 3 * w, QImage.Format.Format_RGB888).copy())
                snap = tracker.snapshot(now) if tracker else None
                self.status_updated.emit({
                    "posture": posture["label"], "issues": posture["issues"],
                    "distance": distance["status"], "distance_cm": distance["distance_cm"],
                    "calibrated": distance["calibrated"], "reason": distance["reason"],
                    "elapsed": (now - tracker.started) if tracker else 0.0,
                    "indicator": posture_indicator(snap) if snap else None,
                    "face": face,
                })
                time.sleep(max(0.0, interval - (time.time() - started)))
        finally:
            if tracker:
                self.final_session = tracker.finish(time.time())
