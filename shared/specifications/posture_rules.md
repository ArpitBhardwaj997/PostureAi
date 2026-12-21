# Posture rules (shared by the web and desktop apps)

Implemented in `python_core/posture/engine.py` and `web/js/posture-engine.js`. Numbers live in
`shared/constants/thresholds.json`. Both implementations are checked against `test_vectors.json`.

## Input
Seven landmarks from MediaPipe Pose Landmarker: nose, left/right ear, left/right shoulder, left/right hip.
Each is `{x, y, visibility}` with x, y in 0..1 of the frame (y grows downwards). `aspect = width / height` converts x
into the same unit as y so angles are not distorted.

A landmark counts as present when `visibility >= 0.5`.

## Metrics
| Metric | Definition | Needs |
|---|---|---|
| `shoulder_tilt_deg` | angle of the shoulder line from horizontal | both shoulders |
| `neck_inclination_deg` | angle of the line shoulder-midpoint to ear-midpoint from vertical (sideways head lean) | both shoulders + both ears |
| `head_drop_ratio` | (shoulder-midpoint y minus ear-midpoint y) / shoulder width; smaller = head sunk toward the shoulders (slouch) | both shoulders + at least one ear |
| `torso_inclination_deg` | angle of the line hip-midpoint to shoulder-midpoint from vertical | both shoulders + both hips (optional, hips are usually out of frame) |

Not detected: a shoulder is missing, no ear is visible, or the shoulders are closer together than `min_shoulder_width`
(body turned sideways or too far away, so the ratios would be meaningless).

## Classification (per metric, then worst wins)
| Metric | Good | Needs adjustment | Poor |
|---|---|---|---|
| shoulder tilt | <= 5 deg | <= 10 deg | > 10 deg |
| neck inclination | <= 15 deg | <= 25 deg | > 25 deg |
| head drop ratio | >= 0.30 | >= 0.22 | < 0.22 |
| torso inclination | <= 10 deg | <= 20 deg | > 20 deg |

Sensitivity multiplies the limits: relaxed x1.25, normal x1, strict x0.8 (ratio limits are divided instead).

## Smoothing
1. Each metric is smoothed with an exponential moving average (alpha 0.3). A lost signal resets it.
2. The label is a vote over the last 15 frames: it only changes when another label holds at least 60% of them.

Result: one noisy frame cannot change the status.

## Labels
`good`, `needs_adjustment`, `poor`, `not_detected` (shown as Good posture, Needs adjustment, Poor posture, Not detected).
