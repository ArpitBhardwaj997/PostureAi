"""Python side of the cross-language check. tests/web/shared-vectors.test.mjs runs the same file."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from python_core.distance.estimator import classify_distance, face_measure
from python_core.posture.engine import classify_posture

ROOT = Path(__file__).resolve().parents[1]
VECTORS = json.loads((ROOT / "shared" / "specifications" / "test_vectors.json").read_text())
SCALE = {"relaxed": 1.25, "normal": 1.0, "strict": 0.8}


@pytest.mark.parametrize("case", VECTORS["posture"], ids=lambda c: c["name"])
def test_posture_vectors(case):
    res = classify_posture(case["landmarks"], case["aspect"], SCALE[case["sensitivity"]])
    assert res["label"] == case["expected"]["label"]
    assert res["issues"] == case["expected"]["issues"]
    expected = case["expected"]["metrics"]
    if expected is None:
        assert res["metrics"] is None
    else:
        for key, value in expected.items():
            assert (res["metrics"][key] is None) == (value is None)
            if value is not None:
                assert res["metrics"][key] == pytest.approx(value, abs=1e-3)


@pytest.mark.parametrize("case", VECTORS["distance"], ids=lambda c: c["name"])
def test_distance_vectors(case):
    res = classify_distance(case["face"], case["calibration"])
    assert res["status"] == case["expected"]["status"]
    if case["expected"]["distance_cm"] is None:
        assert res["distance_cm"] is None
    else:
        assert res["distance_cm"] == pytest.approx(case["expected"]["distance_cm"], abs=1e-2)


@pytest.mark.parametrize("case", VECTORS["face_measure"], ids=lambda c: c["name"])
def test_face_measure_vectors(case):
    m = face_measure([tuple(p) for p in case["points"]])
    assert m["clipped"] == case["expected"]["clipped"]
    assert m["width"] == pytest.approx(case["expected"]["width"], abs=1e-3)


def test_generated_js_config_is_in_sync_with_shared_files():
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "sync_shared.py"), "--check"], capture_output=True, text=True)
    assert out.returncode == 0, out.stdout
