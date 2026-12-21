#!/usr/bin/env python3
"""Regenerate shared/specifications/test_vectors.json.

Each posture case states the label we INTEND (written by hand from the geometry); the script
refuses to write the file if the Python engine disagrees, so the vectors are a real check, and
both the Python and the JavaScript engines are then tested against the same file.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from python_core.distance.estimator import classify_distance, face_measure  # noqa: E402
from python_core.posture.engine import classify_posture  # noqa: E402


def lm(x, y, v=0.99):
    return {"x": x, "y": y, "visibility": v}


def body(ls=(0.35, 0.70), rs=(0.65, 0.70), le=(0.43, 0.55), re=(0.57, 0.55), lh=None, rh=None, vis=None):
    out = {"nose": lm(0.5, 0.45), "left_shoulder": lm(*ls), "right_shoulder": lm(*rs),
           "left_ear": lm(*le), "right_ear": lm(*re)}
    if lh:
        out["left_hip"], out["right_hip"] = lm(*lh), lm(*rh)
    for name, v in (vis or {}).items():
        out[name] = lm(out[name]["x"], out[name]["y"], v)
    return out


POSTURE = [
    ("upright, level shoulders", 1.0, "normal", body(), "good", []),
    ("upright on a 16:9 frame", 16 / 9, "normal", body(ls=(0.40, 0.70), rs=(0.60, 0.70), le=(0.45, 0.55), re=(0.55, 0.55)), "good", []),
    ("shoulders tilted about 7 degrees", 1.0, "normal", body(rs=(0.65, 0.737)), "needs_adjustment", ["shoulder_tilt"]),
    ("shoulders tilted about 15 degrees", 1.0, "normal", body(rs=(0.65, 0.78)), "poor", ["shoulder_tilt"]),
    ("head sunk toward shoulders", 1.0, "normal", body(le=(0.43, 0.66), re=(0.57, 0.66)), "poor", ["head_drop"]),
    ("head leaning sideways", 1.0, "normal", body(le=(0.53, 0.55), re=(0.67, 0.55)), "poor", ["neck_inclination"]),
    ("torso leaning about 16 degrees", 1.0, "normal", body(lh=(0.34, 0.98), rh=(0.50, 0.98)), "needs_adjustment", ["torso_inclination"]),
    ("torso leaning about 23 degrees", 1.0, "normal", body(lh=(0.28, 0.98), rh=(0.48, 0.98)), "poor", ["torso_inclination"]),
    ("hips present but upright", 1.0, "normal", body(lh=(0.40, 0.98), rh=(0.60, 0.98)), "good", []),
    ("hips hidden (low visibility) are ignored", 1.0, "normal", body(lh=(0.10, 0.98), rh=(0.90, 0.98), vis={"left_hip": 0.1, "right_hip": 0.1}), "good", []),
    ("one ear hidden: neck angle skipped", 1.0, "normal", body(vis={"right_ear": 0.1}), "good", []),
    ("both ears hidden", 1.0, "normal", body(vis={"left_ear": 0.1, "right_ear": 0.1}), "not_detected", []),
    ("left shoulder not visible", 1.0, "normal", body(vis={"left_shoulder": 0.2}), "not_detected", []),
    ("shoulders too close together (turned away)", 1.0, "normal", body(ls=(0.47, 0.70), rs=(0.53, 0.70)), "not_detected", []),
    ("6 degree tilt is fine when relaxed", 1.0, "relaxed", body(rs=(0.65, 0.7315)), "good", []),
    ("7 degree tilt needs adjustment when strict", 1.0, "strict", body(rs=(0.65, 0.737)), "needs_adjustment", ["shoulder_tilt"]),
]

DISTANCE_CAL = {"reference_cm": 60, "reference_face_width": 0.25, "calibrated_at": "2026-01-01T00:00:00+00:00"}


def face(width, clipped=False):
    return {"width": width, "height": width * 1.3, "cx": 0.5, "cy": 0.5, "clipped": clipped}


DISTANCE = [
    ("no face", None, None, "unable"),
    ("tiny face", face(0.03), None, "unable"),
    ("uncalibrated comfortable", face(0.25), None, "comfortable"),
    ("uncalibrated too close", face(0.40), None, "too_close"),
    ("uncalibrated too far", face(0.10), None, "too_far"),
    ("clipped but already too close", face(0.45, True), None, "too_close"),
    ("clipped and not too close", face(0.25, True), None, "unable"),
    ("calibrated at reference", face(0.25), DISTANCE_CAL, "comfortable"),
    ("calibrated 75 cm", face(0.20), DISTANCE_CAL, "comfortable"),
    ("calibrated too close (30 cm)", face(0.50), DISTANCE_CAL, "too_close"),
    ("calibrated too far (100 cm)", face(0.15), DISTANCE_CAL, "too_far"),
]

FACE_MEASURE = [
    ("centered face", [[0.4, 0.3], [0.6, 0.3], [0.5, 0.6]], False),
    ("face cut off at the left edge", [[-0.02, 0.3], [0.3, 0.3], [0.2, 0.6]], True),
]


def main():
    vectors = {"description": "Shared test vectors: the Python and JavaScript implementations must both match.",
               "posture": [], "distance": [], "face_measure": []}
    for name, aspect, sens, landmarks, label, issues in POSTURE:
        scale = {"relaxed": 1.25, "normal": 1.0, "strict": 0.8}[sens]
        res = classify_posture(landmarks, aspect, scale)
        if res["label"] != label or res["issues"] != issues:
            sys.exit(f"MISMATCH in '{name}': intended {label} {issues}, engine says {res['label']} {res['issues']}")
        metrics = {k: (None if v is None else round(v, 4)) for k, v in (res["metrics"] or {}).items()} or None
        vectors["posture"].append({"name": name, "aspect": round(aspect, 6), "sensitivity": sens,
                                   "landmarks": landmarks, "expected": {"label": label, "issues": issues, "metrics": metrics}})
    for name, f, cal, status in DISTANCE:
        res = classify_distance(f, cal)
        if res["status"] != status:
            sys.exit(f"MISMATCH in '{name}': intended {status}, engine says {res['status']}")
        cm = None if res["distance_cm"] is None else round(res["distance_cm"], 3)
        vectors["distance"].append({"name": name, "face": f, "calibration": cal,
                                    "expected": {"status": status, "distance_cm": cm}})
    for name, pts, clipped in FACE_MEASURE:
        m = face_measure([tuple(p) for p in pts])
        if m["clipped"] != clipped:
            sys.exit(f"MISMATCH in '{name}'")
        vectors["face_measure"].append({"name": name, "points": pts,
                                        "expected": {"width": round(m["width"], 4), "height": round(m["height"], 4), "clipped": clipped}})
    out = ROOT / "shared" / "specifications" / "test_vectors.json"
    out.write_text(json.dumps(vectors, indent=2), encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)}: {len(vectors['posture'])} posture, {len(vectors['distance'])} distance, {len(vectors['face_measure'])} face cases")


if __name__ == "__main__":
    main()
