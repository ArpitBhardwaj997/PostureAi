// Pose landmark indices used by PostureAI (same as python_core/detection/landmarks.py)
export const POSE_INDEX = {
  nose: 0, left_ear: 7, right_ear: 8, left_shoulder: 11, right_shoulder: 12, left_hip: 23, right_hip: 24,
};

/** Convert a MediaPipe landmark array into {name: {x, y, visibility}}. */
export function toNamed(landmarks) {
  const out = {};
  for (const [name, i] of Object.entries(POSE_INDEX)) {
    const p = landmarks[i];
    out[name] = { x: p.x, y: p.y, visibility: p.visibility ?? 0 };
  }
  return out;
}
