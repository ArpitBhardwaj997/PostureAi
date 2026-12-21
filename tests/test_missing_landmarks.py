from python_core.posture.engine import PostureEngine, classify_posture, compute_metrics


def lm(x, y, v=0.99):
    return {"x": x, "y": y, "visibility": v}


BASE = {"left_shoulder": lm(0.35, 0.7), "right_shoulder": lm(0.65, 0.7), "left_ear": lm(0.43, 0.55), "right_ear": lm(0.57, 0.55)}


def test_none_and_empty_input():
    assert compute_metrics(None) is None
    assert compute_metrics({}) is None
    assert classify_posture(None)["label"] == "not_detected"


def test_missing_shoulder():
    partial = {k: v for k, v in BASE.items() if k != "left_shoulder"}
    assert classify_posture(partial)["label"] == "not_detected"


def test_low_visibility_counts_as_missing():
    hidden = {**BASE, "right_shoulder": lm(0.65, 0.7, 0.2)}
    assert compute_metrics(hidden) is None


def test_no_ears_means_not_detected():
    partial = {k: v for k, v in BASE.items() if "ear" not in k}
    assert classify_posture(partial)["label"] == "not_detected"


def test_one_ear_is_enough_but_skips_neck_angle():
    one_ear = {**BASE, "right_ear": lm(0.57, 0.55, 0.1)}
    m = compute_metrics(one_ear)
    assert m["neck_inclination_deg"] is None and m["head_drop_ratio"] > 0


def test_engine_reports_not_detected_after_sustained_loss():
    engine = PostureEngine()
    for _ in range(15):
        engine.update(BASE)
    labels = [engine.update(None)["label"] for _ in range(30)]
    assert labels[-1] == "not_detected"
    assert engine.update(None)["metrics"] is None
