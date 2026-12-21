"""Landmark helpers shared by the detectors and the posture engine.

Landmarks are plain dicts: {"x": 0..1, "y": 0..1, "visibility": 0..1}. Coordinates are
normalised to the frame (y grows DOWNWARDS), exactly as MediaPipe returns them.
"""

# MediaPipe Pose Landmarker indices for the seven landmarks PostureAI uses
POSE_INDEX = {
    "nose": 0,
    "left_ear": 7,
    "right_ear": 8,
    "left_shoulder": 11,
    "right_shoulder": 12,
    "left_hip": 23,
    "right_hip": 24,
}


def to_named(pose_landmarks) -> dict:
    """Convert a MediaPipe landmark list into {name: {x, y, visibility}}."""
    named = {}
    for name, idx in POSE_INDEX.items():
        lm = pose_landmarks[idx]
        named[name] = {
            "x": float(lm.x),
            "y": float(lm.y),
            "visibility": float(getattr(lm, "visibility", None) or 0.0),
        }
    return named


def is_visible(lm, min_visibility: float) -> bool:
    return lm is not None and lm.get("visibility", 1.0) >= min_visibility
