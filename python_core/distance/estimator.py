"""Screen-distance estimation from face size.

Without calibration only a RELATIVE classification is possible (too close / comfortable /
too far). Centimetre values are only produced after the user calibrates a known distance.
"""
from python_core.config import THRESHOLDS
from python_core.posture.smoothing import EmaSmoother, LabelSmoother

TOO_CLOSE, COMFORTABLE, TOO_FAR, UNABLE = "too_close", "comfortable", "too_far", "unable"


def face_measure(points, cfg=None):
    """Bounding box of the face landmarks, in fractions of the frame."""
    cfg = cfg or THRESHOLDS["distance"]
    if not points:
        return None
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    m = cfg["edge_margin"]
    return {
        "width": x1 - x0,
        "height": y1 - y0,
        "cx": (x0 + x1) / 2,
        "cy": (y0 + y1) / 2,
        # a face touching the frame edge is cut off, so its width is only a lower bound
        "clipped": x0 < m or y0 < m or x1 > 1 - m or y1 > 1 - m,
    }


def is_calibrated(cal) -> bool:
    return bool(cal) and cal.get("reference_cm", 0) > 0 and cal.get("reference_face_width", 0) > 0


def classify_distance(face, calibration=None, cfg=None, min_cm=None, max_cm=None):
    """Return {"status", "distance_cm", "calibrated", "reason"} for one measurement."""
    cfg = cfg or THRESHOLDS["distance"]
    calibrated = is_calibrated(calibration)
    if face is None:
        return {"status": UNABLE, "distance_cm": None, "calibrated": calibrated, "reason": "no_face"}
    width = face["width"]
    if width < cfg["min_face_width"]:
        return {"status": UNABLE, "distance_cm": None, "calibrated": calibrated, "reason": "face_too_small"}

    cm = None
    if calibrated:
        near = min_cm if min_cm is not None else cfg["calibrated"]["too_close_cm"]
        far = max_cm if max_cm is not None else cfg["calibrated"]["too_far_cm"]
        # face width is inversely proportional to distance
        cm = calibration["reference_cm"] * calibration["reference_face_width"] / width
        status = TOO_CLOSE if cm < near else (TOO_FAR if cm > far else COMFORTABLE)
    else:
        u = cfg["uncalibrated"]
        status = TOO_CLOSE if width >= u["too_close_face_width"] else (
            TOO_FAR if width <= u["too_far_face_width"] else COMFORTABLE)

    if face.get("clipped") and status != TOO_CLOSE:
        return {"status": UNABLE, "distance_cm": None, "calibrated": calibrated, "reason": "face_clipped"}
    return {"status": status, "distance_cm": cm, "calibrated": calibrated, "reason": None}


class DistanceEstimator:
    """Stateful wrapper that smooths the face width and the resulting status."""

    def __init__(self, calibration=None, min_cm=None, max_cm=None, cfg=None, smoothing=None):
        self.cfg = cfg or THRESHOLDS["distance"]
        sm = smoothing or THRESHOLDS["smoothing"]
        self.calibration, self.min_cm, self.max_cm = calibration, min_cm, max_cm
        self._ema = EmaSmoother(sm["metric_ema_alpha"])
        self._labels = LabelSmoother(sm["label_window_frames"], sm["label_min_fraction"])

    def update(self, face):
        if face is None:
            self._ema.reset()
            res = classify_distance(None, self.calibration, self.cfg, self.min_cm, self.max_cm)
            width = None
        else:
            width = self._ema.update(face["width"])
            res = classify_distance({**face, "width": width}, self.calibration, self.cfg, self.min_cm, self.max_cm)
        return {
            "status": self._labels.update(res["status"]),
            "frame_status": res["status"],
            "distance_cm": res["distance_cm"],
            "calibrated": res["calibrated"],
            "face_width": width,
            "reason": res["reason"],
        }


class Calibrator:
    """Collects face-width samples while the user sits at a known distance."""

    def __init__(self, reference_cm: float, cfg=None):
        if not 20 <= reference_cm <= 200:
            raise ValueError("Reference distance must be between 20 and 200 cm.")
        self.cfg = cfg or THRESHOLDS["distance"]
        self.reference_cm = float(reference_cm)
        self.samples = []

    def add(self, face) -> int:
        """Add one measurement (ignored when the face is missing, cut off or tiny). Returns sample count."""
        if face and not face.get("clipped") and face["width"] >= self.cfg["min_face_width"]:
            self.samples.append(face["width"])
        return len(self.samples)

    @property
    def ready(self) -> bool:
        return len(self.samples) >= self.cfg["calibration_samples"]

    def result(self, calibrated_at: str) -> dict:
        if not self.ready:
            raise ValueError("Not enough samples yet. Keep your face in view.")
        ordered = sorted(self.samples)
        n = len(ordered)
        median = ordered[n // 2] if n % 2 else (ordered[n // 2 - 1] + ordered[n // 2]) / 2
        if (ordered[-1] - ordered[0]) / median > self.cfg["calibration_max_spread"]:
            raise ValueError("Your face moved too much during calibration. Sit still and try again.")
        return {
            "reference_cm": self.reference_cm,
            "reference_face_width": round(median, 5),
            "calibrated_at": calibrated_at,
        }
