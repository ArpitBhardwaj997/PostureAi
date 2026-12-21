# Screen-distance rules

Implemented in `python_core/distance/estimator.py` and `web/js/distance.js`.

## Measurement
Face Landmarker returns about 478 points. `face_measure` takes their bounding box as fractions of the frame:
`width`, `height`, centre. `clipped` is true when the box touches the frame edge (the face is cut off, so the width is
only a lower bound).

## Classification
- No face: **unable**. Width below `min_face_width` (0.05): **unable**.
- **Uncalibrated** (relative only, no centimetres): width >= 0.34 is **too close**, width <= 0.14 is **too far**,
  otherwise **comfortable**. These are typical-laptop-webcam defaults, not measurements.
- **Calibrated**: `distance_cm = reference_cm * reference_face_width / width` (face width is inversely proportional to
  distance). Below `distance_min_cm` (default 40) is **too close**, above `distance_max_cm` (default 80) is **too far**.
- A clipped face can only be reported as **too close**; otherwise the result is **unable**.

Centimetres are shown only when a calibration exists.

## Calibration
The user sits at a comfortable distance and enters the real distance (20 to 200 cm). 30 valid samples (face present, not
clipped) are collected; the median width becomes `reference_face_width`. If the samples differ by more than 30% of the
median the calibration is rejected ("sit still and try again"). A calibration belongs to one camera and is never
exported or imported.

## Smoothing
Same as posture: EMA on the width and a 15-frame vote on the status.
