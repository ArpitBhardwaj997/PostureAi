"""Runs the real desktop UI and worker thread headlessly, with a fake camera and fake detectors
(no webcam or MediaPipe needed). Skipped automatically when PySide6/OpenCV are not installed."""
import os
import sys
import time
import types

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtWidgets")
pytest.importorskip("cv2")
import numpy as np  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402


def lm(x, y, v=0.99):
    return {"x": x, "y": y, "visibility": v}


POOR = {"nose": lm(0.5, 0.45), "left_shoulder": lm(0.35, 0.7), "right_shoulder": lm(0.65, 0.78),
        "left_ear": lm(0.43, 0.55), "right_ear": lm(0.57, 0.55)}
FACE = [(0.35, 0.3), (0.65, 0.3), (0.5, 0.6)]  # width 0.30 -> "comfortable" without calibration


class FakeCamera:
    def __init__(self, index=0, *a, **k):
        pass

    def open(self):
        return True

    def read(self):
        return np.zeros((480, 640, 3), dtype=np.uint8)

    def release(self):
        pass


class FakePose:
    def __init__(self, *a, **k):
        pass

    def detect(self, rgb, ts):
        return POOR

    def close(self):
        pass


class FakeFace(FakePose):
    def detect(self, rgb, ts):
        return FACE


def pump(app, seconds, until=None):
    end = time.time() + seconds
    while time.time() < end and not (until and until()):
        app.processEvents()
        time.sleep(0.02)


@pytest.fixture()
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def no_modal_dialogs(monkeypatch):
    """Modal message boxes would block a headless run forever, so record them instead."""
    from PySide6.QtWidgets import QMessageBox

    shown = []
    for name in ("information", "warning"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(lambda *a, _n=name, **k: shown.append((_n, a[2:]))))
    return shown


@pytest.fixture()
def fake_pipeline(monkeypatch):
    pose_mod, face_mod = types.ModuleType("pose"), types.ModuleType("face")
    pose_mod.PoseDetector, face_mod.FaceDetector = FakePose, FakeFace
    monkeypatch.setitem(sys.modules, "python_core.detection.pose_detector", pose_mod)
    monkeypatch.setitem(sys.modules, "python_core.detection.face_detector", face_mod)
    monkeypatch.setattr("desktop.worker.Camera", FakeCamera)


def make_ctx(tmp_path):
    from desktop.context import AppContext
    from python_core.alerts.notifier import Notifier
    from python_core.storage.repository import Repository

    shown = []
    ctx = AppContext(Repository(tmp_path), Notifier(show_message=lambda t, m: shown.append(m), play_sound=lambda: None))
    ctx.shown = shown
    return ctx


def test_every_page_builds_and_styles_apply(app, tmp_path):
    from desktop.themes import build_qss, palette
    from desktop.windows.main_window import MainWindow

    for dark in (False, True):
        app.setProperty("themeColors", palette(dark))
        app.setStyleSheet(build_qss(dark))
        window = MainWindow(make_ctx(tmp_path))
        window.show()
        for i in range(window.pages.count()):
            window.pages.setCurrentIndex(i)
            app.processEvents()
            assert not window.grab().isNull()
        window.close()


def test_monitoring_session_end_to_end(app, tmp_path, fake_pipeline, monkeypatch):
    from desktop.windows.main_window import MainWindow

    ctx = make_ctx(tmp_path)
    ctx.settings["poor_posture_seconds"] = 5  # settings are validated on save; the worker accepts the dict as is
    window = MainWindow(ctx)
    window.show()
    dash = window.dashboard
    dash.start()
    pump(app, 12, until=lambda: ctx.shown)
    assert dash.worker is not None
    assert dash.posture.value.text() == "Poor posture"
    assert dash.distance.value.text() == "Comfortable"
    assert ctx.shown, "a persistent poor-posture alert should have fired after ~5 s"
    dash.stop()
    sessions = ctx.repo.list_sessions()
    assert len(sessions) == 1
    s = sessions[0]
    assert s["source"] == "desktop" and s["poor_seconds"] > 3 and s["good_seconds"] == 0
    assert [e["type"] for e in s["alert_events"]][0] == "poor_posture"
    # the new session shows up in History and Analytics
    window.pages.widget(2).refresh()
    assert window.pages.widget(2).table.rowCount() == 1
    window.close()


def test_calibration_dialog_completes(app, tmp_path, fake_pipeline):
    from desktop.components.calibration_dialog import CalibrationDialog
    from python_core.storage.validators import validate
    from python_core.config import SCHEMAS

    ctx = make_ctx(tmp_path)
    dialog = CalibrationDialog(ctx)
    dialog.reference.setValue(60)
    dialog.show()
    dialog.start()
    pump(app, 10, until=lambda: dialog.result_calibration)
    cal = dialog.result_calibration
    assert cal and cal["reference_cm"] == 60 and abs(cal["reference_face_width"] - 0.30) < 1e-6
    assert validate(cal, SCHEMAS["settings"]["properties"]["calibration"]) == []
    dialog.close()


def test_settings_page_saves_values(app, tmp_path):
    from desktop.windows.settings_page import SettingsPage

    ctx = make_ctx(tmp_path)
    page = SettingsPage(ctx)
    page.spins["cooldown_seconds"][1].setValue(300)
    page.sensitivity.setCurrentIndex(page.sensitivity.findData("strict"))
    page._save()
    assert ctx.repo.load_settings()["cooldown_seconds"] == 300
    assert ctx.repo.load_settings()["posture_sensitivity"] == "strict"
