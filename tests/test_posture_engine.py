from python_core.posture.engine import PostureEngine, classify_posture, compute_metrics
from python_core.posture.smoothing import EmaSmoother, LabelSmoother


def lm(x, y, v=0.99):
    return {"x": x, "y": y, "visibility": v}


GOOD = {"left_shoulder": lm(0.35, 0.7), "right_shoulder": lm(0.65, 0.7), "left_ear": lm(0.43, 0.55), "right_ear": lm(0.57, 0.55)}
TILTED = {**GOOD, "right_shoulder": lm(0.65, 0.78)}


def test_good_posture_metrics():
    m = compute_metrics(GOOD)
    assert m["shoulder_tilt_deg"] == 0
    assert abs(m["head_drop_ratio"] - 0.5) < 1e-9
    assert m["torso_inclination_deg"] is None  # no hips supplied


def test_shoulder_alignment_detects_tilt():
    res = classify_posture(TILTED)
    assert res["label"] == "poor" and res["issues"] == ["shoulder_tilt"]


def test_aspect_ratio_changes_angle():
    # the same normalised points on a wide frame are a flatter, wider shape
    wide = compute_metrics(TILTED, aspect=16 / 9)["shoulder_tilt_deg"]
    square = compute_metrics(TILTED, aspect=1.0)["shoulder_tilt_deg"]
    assert wide < square


def test_sensitivity_scales_thresholds():
    slightly_tilted = {**GOOD, "right_shoulder": lm(0.65, 0.737)}  # about 7 degrees
    assert classify_posture(slightly_tilted, scale=1.0)["label"] == "needs_adjustment"
    assert classify_posture(slightly_tilted, scale=1.25)["label"] == "needs_adjustment"
    assert classify_posture({**GOOD, "right_shoulder": lm(0.65, 0.7315)}, scale=1.25)["label"] == "good"


def test_ema_smoothing_and_reset():
    ema = EmaSmoother(0.5)
    assert ema.update(10) == 10
    assert ema.update(20) == 15
    assert ema.update(None) is None
    assert ema.update(8) == 8


def test_single_bad_frame_does_not_flip_status():
    engine = PostureEngine()
    for _ in range(20):
        assert engine.update(GOOD)["label"] == "good"
    assert engine.update(TILTED)["label"] == "good"  # one glitch frame is ignored


def test_sustained_change_flips_status():
    engine = PostureEngine()
    for _ in range(15):
        engine.update(GOOD)
    labels = [engine.update(TILTED)["label"] for _ in range(30)]
    assert labels[-1] == "poor"


def test_label_smoother_keeps_previous_when_no_majority():
    s = LabelSmoother(window=4, min_fraction=0.75)
    for label in ("a", "a", "a", "a"):
        s.update(label)
    assert s.update("b") == "a"  # 3 of 4 still a (0.75)
    assert s.update("b") == "a"  # 2 vs 2: nobody has 75%, keep previous
