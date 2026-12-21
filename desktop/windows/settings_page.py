from datetime import datetime

from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QFrame, QHBoxLayout, QLabel, QMessageBox,
                               QPushButton, QScrollArea, QSpinBox, QVBoxLayout, QWidget)

from desktop.components.calibration_dialog import CalibrationDialog
from desktop.components.file_dialogs import export_json, import_json
from python_core.camera.capture import list_cameras
from python_core.config import SCHEMAS

PROPS = SCHEMAS["settings"]["properties"]


class SettingsPage(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget()
        scroll.setWidget(inner)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        lay = QVBoxLayout(inner)
        lay.setContentsMargins(24, 20, 24, 20)
        title = QLabel("Settings")
        title.setObjectName("title")
        lay.addWidget(title)

        form_card = QFrame()
        form_card.setObjectName("card")
        form = QFormLayout(form_card)
        form.setContentsMargins(16, 14, 16, 14)
        self.sensitivity = QComboBox()
        for value, label in (("relaxed", "Relaxed"), ("normal", "Normal"), ("strict", "Strict")):
            self.sensitivity.addItem(label, value)
        self.theme = QComboBox()
        for value, label in (("system", "Match my device"), ("light", "Light"), ("dark", "Dark")):
            self.theme.addItem(label, value)
        self.spins = {}
        for key, label in (("poor_posture_seconds", "Warn after poor posture for (seconds)"),
                           ("distance_seconds", "Warn after being too close for (seconds)"),
                           ("cooldown_seconds", "Wait between repeat alerts (seconds)"),
                           ("break_interval_minutes", "Break reminder every (minutes)")):
            sp = QSpinBox()
            sp.setRange(PROPS[key]["minimum"], PROPS[key]["maximum"])
            self.spins[key] = (label, sp)
        self.dist_min, self.dist_max = QDoubleSpinBox(), QDoubleSpinBox()
        for sp, key in ((self.dist_min, "distance_min_cm"), (self.dist_max, "distance_max_cm")):
            sp.setRange(PROPS[key]["minimum"], PROPS[key]["maximum"])
            sp.setDecimals(0)
        self.camera = QComboBox()
        scan = QPushButton("Find cameras")
        scan.clicked.connect(self._scan_cameras)
        cam_row = QHBoxLayout()
        cam_row.addWidget(self.camera, 1)
        cam_row.addWidget(scan)
        self.sound = QCheckBox("Play a sound with alerts")
        self.notify = QCheckBox("Show desktop notifications")
        self.mirror = QCheckBox("Mirror the camera preview")
        form.addRow("Posture sensitivity", self.sensitivity)
        for label, sp in self.spins.values():
            form.addRow(label, sp)
        form.addRow("Too close below (cm, needs calibration)", self.dist_min)
        form.addRow("Too far above (cm, needs calibration)", self.dist_max)
        form.addRow("Theme", self.theme)
        form.addRow("Camera", cam_row)
        form.addRow(self.sound)
        form.addRow(self.notify)
        form.addRow(self.mirror)
        save = QPushButton("Save settings")
        save.setObjectName("primary")
        save.clicked.connect(self._save)
        self.saved = QLabel("")
        self.saved.setObjectName("muted")
        row = QHBoxLayout()
        row.addWidget(save)
        row.addWidget(self.saved)
        row.addStretch()
        form.addRow(row)
        lay.addWidget(form_card)

        cal_card = QFrame()
        cal_card.setObjectName("card")
        cl = QVBoxLayout(cal_card)
        cl.setContentsMargins(16, 14, 16, 14)
        heading = QLabel("Distance calibration")
        heading.setObjectName("cardValue")
        explain = QLabel("Without calibration PostureAI only says 'too close', 'comfortable' or 'too far'. Calibrate once and it can also show an "
                         "approximate distance in centimetres. A webcam cannot measure distance precisely, so treat the numbers as estimates.")
        explain.setWordWrap(True)
        explain.setObjectName("muted")
        self.cal_status = QLabel("")
        self.cal_status.setWordWrap(True)
        cal_btn, cal_reset = QPushButton("Calibrate now"), QPushButton("Remove calibration")
        cal_btn.setObjectName("primary")
        cal_reset.setObjectName("danger")
        cal_btn.clicked.connect(self._calibrate)
        cal_reset.clicked.connect(self._remove_calibration)
        buttons = QHBoxLayout()
        buttons.addWidget(cal_btn)
        buttons.addWidget(cal_reset)
        buttons.addStretch()
        for w in (heading, explain, self.cal_status):
            cl.addWidget(w)
        cl.addLayout(buttons)
        lay.addWidget(cal_card)

        data_card = QFrame()
        data_card.setObjectName("card")
        dl = QVBoxLayout(data_card)
        dl.setContentsMargins(16, 14, 16, 14)
        dh = QLabel("Your data")
        dh.setObjectName("cardValue")
        dn = QLabel("Sessions are stored as JSON files in the storage folder on this computer. Export a backup, import one, or delete everything.")
        dn.setWordWrap(True)
        dn.setObjectName("muted")
        exp, imp, dele = QPushButton("Export all data"), QPushButton("Import JSON"), QPushButton("Delete all data")
        dele.setObjectName("danger")
        exp.clicked.connect(lambda: export_json(self, self.ctx.repo.export_payload(), "postureai-export"))
        imp.clicked.connect(self._import)
        dele.clicked.connect(self._delete_all)
        brow = QHBoxLayout()
        for b in (exp, imp, dele):
            brow.addWidget(b)
        brow.addStretch()
        dl.addWidget(dh)
        dl.addWidget(dn)
        dl.addLayout(brow)
        lay.addWidget(data_card)
        lay.addStretch()
        self.load()

    def load(self):
        s = self.ctx.settings
        self.sensitivity.setCurrentIndex(self.sensitivity.findData(s["posture_sensitivity"]))
        self.theme.setCurrentIndex(self.theme.findData(s["theme"]))
        for key, (_label, sp) in self.spins.items():
            sp.setValue(s[key])
        self.dist_min.setValue(s["distance_min_cm"])
        self.dist_max.setValue(s["distance_max_cm"])
        self._set_cameras(list(range(max(1, s["camera_index"] + 1))), s["camera_index"])
        self.sound.setChecked(s["sound_enabled"])
        self.notify.setChecked(s["notifications_enabled"])
        self.mirror.setChecked(s["mirror_preview"])
        self._show_calibration()

    def _set_cameras(self, indexes, selected):
        self.camera.clear()
        for i in indexes:
            self.camera.addItem(f"Camera {i}", i)
        self.camera.setCurrentIndex(max(0, self.camera.findData(selected)))

    def _scan_cameras(self):
        found = list_cameras()
        if not found:
            QMessageBox.information(self, "PostureAI", "No cameras were found.")
            return
        self._set_cameras(found, self.ctx.settings["camera_index"])

    def _save(self):
        if self.dist_min.value() >= self.dist_max.value():
            QMessageBox.warning(self, "PostureAI", "The 'too close' distance must be smaller than the 'too far' distance.")
            return
        new = dict(self.ctx.settings)
        new.update({key: sp.value() for key, (_l, sp) in self.spins.items()})
        new.update(posture_sensitivity=self.sensitivity.currentData(), theme=self.theme.currentData(),
                   distance_min_cm=self.dist_min.value(), distance_max_cm=self.dist_max.value(),
                   camera_index=self.camera.currentData() if self.camera.currentData() is not None else 0,
                   sound_enabled=self.sound.isChecked(), notifications_enabled=self.notify.isChecked(),
                   mirror_preview=self.mirror.isChecked())
        self.ctx.save_settings(new)
        self.saved.setText("Saved. Changes apply to the next monitoring session.")

    def _show_calibration(self):
        c = self.ctx.settings["calibration"]
        if c:
            when = datetime.fromisoformat(c["calibrated_at"]).astimezone().strftime("%Y-%m-%d")
            self.cal_status.setText(f"Calibrated on {when}: reference {c['reference_cm']:.0f} cm, face width "
                                    f"{c['reference_face_width'] * 100:.1f}% of the frame. Distances are estimates.")
        else:
            self.cal_status.setText("Not calibrated. PostureAI shows relative distance only.")

    def _calibrate(self):
        dialog = CalibrationDialog(self.ctx, self)
        if dialog.exec() and dialog.result_calibration:
            self.ctx.save_settings({**self.ctx.settings, "calibration": dialog.result_calibration})
            self._show_calibration()

    def _remove_calibration(self):
        self.ctx.save_settings({**self.ctx.settings, "calibration": None})
        self._show_calibration()

    def _import(self):
        if import_json(self, self.ctx):
            self.load()

    def _delete_all(self):
        ok = QMessageBox.question(self, "Delete all data", "This deletes every session and resets your settings. Continue?")
        if ok == QMessageBox.StandardButton.Yes:
            self.ctx.repo.delete_all_data()
            self.ctx.reload_settings()
            self.ctx.sessions_changed.emit()
            self.load()
