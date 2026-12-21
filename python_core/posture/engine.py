"""Posture analysis engine: landmarks -> geometric metrics -> status label.

All thresholds live in shared/constants/thresholds.json so the browser app uses the same rules.
These are heuristics from a 2D webcam image, NOT a medical measurement. See
docs/thresholds-and-limitations.md.
"""
import math

from python_core.config import THRESHOLDS
from python_core.detection.landmarks import is_visible

from .geometry import angle_from_horizontal_deg, angle_from_vertical_deg
from .smoothing import EmaSmoother, LabelSmoother

GOOD, ADJUST, POOR, NOT_DETECTED = "good", "needs_adjustment", "poor", "not_detected"
_LABEL_BY_LEVEL = [GOOD, ADJUST, POOR]

# (metric key, issue name, which direction is better)
METRICS = (
    ("shoulder_tilt_deg", "shoulder_tilt", "low"),
    ("neck_inclination_deg", "neck_inclination", "low"),
    ("head_drop_ratio", "head_drop", "high"),
    ("torso_inclination_deg", "torso_inclination", "low"),
)


def compute_metrics(lm, aspect: float = 1.0, cfg=None):
    """Return the posture metrics, or None when the needed landmarks are missing.

    aspect = frame width / frame height. It converts normalised x into the same unit as y so
    angles are not distorted on wide frames.
    Needs both shoulders and at least one ear. Hips are optional (usually out of frame).
    """
    cfg = cfg or THRESHOLDS["posture"]
    if not lm:
        return None
    vmin = cfg["min_landmark_visibility"]
    ls, rs = lm.get("left_shoulder"), lm.get("right_shoulder")
    if not (is_visible(ls, vmin) and is_visible(rs, vmin)):
        return None

    def pt(p):
        return (p["x"] * aspect, p["y"])

    left, right = pt(ls), pt(rs)
    shoulder_width = math.hypot(right[0] - left[0], right[1] - left[1])
    if shoulder_width < cfg["min_shoulder_width"]:
        return None  # body turned sideways or too far away: ratios would be meaningless
    mid = ((left[0] + right[0]) / 2, (left[1] + right[1]) / 2)

    ears = [pt(lm[n]) for n in ("left_ear", "right_ear") if is_visible(lm.get(n), vmin)]
    if not ears:
        return None
    ear_mid = (sum(e[0] for e in ears) / len(ears), sum(e[1] for e in ears) / len(ears))
    # With one ear hidden (head turned) the sideways angle would be biased, so skip it.
    neck = angle_from_vertical_deg(ear_mid[0] - mid[0], ear_mid[1] - mid[1]) if len(ears) == 2 else None

    torso = None
    lh, rh = lm.get("left_hip"), lm.get("right_hip")
    if is_visible(lh, vmin) and is_visible(rh, vmin):
        a, b = pt(lh), pt(rh)
        hip_mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        torso = angle_from_vertical_deg(mid[0] - hip_mid[0], mid[1] - hip_mid[1])

    return {
        "shoulder_tilt_deg": angle_from_horizontal_deg(right[0] - left[0], right[1] - left[1]),
        "neck_inclination_deg": neck,
        # how far the ears sit above the shoulder line, in shoulder widths (smaller = head sunk / slouched)
        "head_drop_ratio": (mid[1] - ear_mid[1]) / shoulder_width,
        "torso_inclination_deg": torso,
    }


def _level_low(value, rule, scale):
    if value <= rule["good_max"] * scale:
        return 0
    return 1 if value <= rule["adjust_max"] * scale else 2


def _level_high(value, rule, scale):
    if value >= rule["good_min"] / scale:
        return 0
    return 1 if value >= rule["adjust_min"] / scale else 2


def classify_metrics(metrics, cfg=None, scale: float = 1.0):
    """Turn metrics into {"label", "issues", "levels"}. The worst metric decides the label."""
    cfg = cfg or THRESHOLDS["posture"]
    if metrics is None:
        return {"label": NOT_DETECTED, "issues": [], "levels": {}}
    levels, issues = {}, []
    for key, issue, direction in METRICS:
        value = metrics.get(key)
        if value is None:
            continue
        fn = _level_low if direction == "low" else _level_high
        levels[key] = fn(value, cfg[key], scale)
        if levels[key] >= 1:
            issues.append(issue)
    return {"label": _LABEL_BY_LEVEL[max(levels.values())], "issues": issues, "levels": levels}


def classify_posture(lm, aspect: float = 1.0, scale: float = 1.0, cfg=None):
    """One-frame classification without smoothing (used by the shared test vectors)."""
    metrics = compute_metrics(lm, aspect, cfg)
    result = classify_metrics(metrics, cfg, scale)
    return {"metrics": metrics, **result}


class PostureEngine:
    """Stateful engine: smooths metrics (EMA) and the final label (sliding vote)."""

    def __init__(self, sensitivity: str = "normal", cfg=None, smoothing=None):
        self.cfg = cfg or THRESHOLDS["posture"]
        sm = smoothing or THRESHOLDS["smoothing"]
        self.scale = THRESHOLDS["sensitivity"].get(sensitivity, 1.0)
        self._ema = {key: EmaSmoother(sm["metric_ema_alpha"]) for key, _, _ in METRICS}
        self._labels = LabelSmoother(sm["label_window_frames"], sm["label_min_fraction"])

    def update(self, landmarks, aspect: float = 1.0):
        raw = compute_metrics(landmarks, aspect, self.cfg)
        if raw is None:
            for ema in self._ema.values():
                ema.reset()
            smoothed = None
        else:
            smoothed = {key: self._ema[key].update(raw[key]) for key in self._ema}
        result = classify_metrics(smoothed, self.cfg, self.scale)
        return {
            "label": self._labels.update(result["label"]),
            "frame_label": result["label"],
            "metrics": smoothed,
            "issues": result["issues"],
        }

    def reset(self):
        for ema in self._ema.values():
            ema.reset()
        self._labels.reset()
