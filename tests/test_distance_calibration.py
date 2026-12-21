import pytest

from python_core.distance.estimator import Calibrator, DistanceEstimator, classify_distance, face_measure


def face(width, clipped=False):
    return {"width": width, "height": width, "cx": 0.5, "cy": 0.5, "clipped": clipped}


def test_uncalibrated_never_reports_centimetres():
    res = classify_distance(face(0.25))
    assert res["status"] == "comfortable" and res["distance_cm"] is None and not res["calibrated"]


def test_calibrated_distance_is_inversely_proportional():
    cal = {"reference_cm": 60, "reference_face_width": 0.25}
    assert classify_distance(face(0.50), cal)["distance_cm"] == pytest.approx(30)
    assert classify_distance(face(0.125), cal)["distance_cm"] == pytest.approx(120)


def test_custom_comfort_range():
    cal = {"reference_cm": 60, "reference_face_width": 0.25}
    assert classify_distance(face(0.25), cal, min_cm=70)["status"] == "too_close"


def test_face_measure_flags_clipped_faces():
    assert face_measure([(0.4, 0.3), (0.6, 0.6)])["clipped"] is False
    assert face_measure([(-0.1, 0.3), (0.3, 0.6)])["clipped"] is True
    assert face_measure([]) is None


def test_estimator_smooths_and_reports_unable_without_face():
    est = DistanceEstimator()
    for _ in range(20):
        assert est.update(face(0.25))["status"] == "comfortable"
    assert est.update(face(0.45))["status"] == "comfortable"  # single frame ignored
    for _ in range(40):
        out = est.update(None)
    assert out["status"] == "unable"


def test_calibrator_collects_median_and_builds_result():
    cal = Calibrator(60)
    for i in range(30):
        cal.add(face(0.25 + (i % 3 - 1) * 0.002))
    assert cal.ready
    res = cal.result("2026-01-01T00:00:00+00:00")
    assert res["reference_cm"] == 60 and 0.24 < res["reference_face_width"] < 0.26


def test_calibrator_ignores_bad_samples_and_rejects_movement():
    cal = Calibrator(60)
    cal.add(None)
    cal.add(face(0.25, clipped=True))
    cal.add(face(0.01))
    assert cal.samples == []
    with pytest.raises(ValueError):
        cal.result("x")  # not enough samples
    for i in range(30):
        cal.add(face(0.15 if i % 2 else 0.30))
    with pytest.raises(ValueError):
        cal.result("x")  # moved too much


def test_calibrator_validates_reference_distance():
    with pytest.raises(ValueError):
        Calibrator(5)
