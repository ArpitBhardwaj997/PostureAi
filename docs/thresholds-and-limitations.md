# Thresholds and limitations

PostureAI is a self-awareness aid. It is **not a medical device** and does not diagnose, treat or prevent anything.

## Where the numbers come from
The defaults in `shared/constants/thresholds.json` are reasonable starting points chosen from the geometry of a seated
person facing a laptop camera. They are **not clinically validated**. Use the Posture sensitivity setting (relaxed,
normal, strict) to tune them to your desk, and see `shared/specifications/` for the exact rules.

## What a 2D webcam cannot see
- It sees your body from the front, so it cannot measure how far your head sits in front of your shoulders. Head
  position is inferred from how high your ears sit above your shoulder line (a sunk head is a slouch) and from sideways lean.
- Camera height and angle change every measurement. Put the camera at about eye level, facing you.
- Both shoulders and both ears should be visible. Hair, hoods, headphones or a very close camera can hide them and
  the status becomes "Not detected" instead of guessing.
- Hips are usually out of frame, so torso lean is only used when the hips are visible.
- Dim, uneven or back-lit light reduces landmark confidence.

## Distance
- Without calibration the app only says too close, comfortable or too far, using typical webcam field-of-view defaults.
- With calibration it shows approximate centimetres. The estimate assumes your face size and camera stay the same, so
  turning your head, tilting it, or changing camera zoom shifts the number. Treat it as an estimate.
- A different camera needs a new calibration.

## Behaviour limits
- Alerts need a condition to last N seconds, so brief slouches are ignored on purpose.
- Browsers slow hidden tabs. Keep the web dashboard visible, or use the desktop app for background monitoring.
- Pages that need the camera must be served over HTTPS or from localhost.
- The good-posture share counts only time when a person was detected. It is a share of time, not a score of health.
