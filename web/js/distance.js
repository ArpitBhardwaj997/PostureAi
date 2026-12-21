// Same rules as python_core/distance/estimator.py
import { THRESHOLDS } from "./shared-config.js";
import { EmaSmoother, LabelSmoother } from "./smoothing.js";

export const TOO_CLOSE = "too_close", COMFORTABLE = "comfortable", TOO_FAR = "too_far", UNABLE = "unable";

/** points: array of {x, y} or [x, y] in 0..1 frame fractions. */
export function faceMeasure(points, cfg = THRESHOLDS.distance) {
  if (!points || !points.length) return null;
  const xs = points.map((p) => (Array.isArray(p) ? p[0] : p.x));
  const ys = points.map((p) => (Array.isArray(p) ? p[1] : p.y));
  const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  const m = cfg.edge_margin;
  return {
    width: x1 - x0, height: y1 - y0, cx: (x0 + x1) / 2, cy: (y0 + y1) / 2,
    clipped: x0 < m || y0 < m || x1 > 1 - m || y1 > 1 - m,
  };
}

export const isCalibrated = (cal) => !!cal && cal.reference_cm > 0 && cal.reference_face_width > 0;

export function classifyDistance(face, calibration = null, cfg = THRESHOLDS.distance, minCm = null, maxCm = null) {
  const calibrated = isCalibrated(calibration);
  if (!face) return { status: UNABLE, distance_cm: null, calibrated, reason: "no_face" };
  const width = face.width;
  if (width < cfg.min_face_width) return { status: UNABLE, distance_cm: null, calibrated, reason: "face_too_small" };
  let cm = null, status;
  if (calibrated) {
    const near = minCm ?? cfg.calibrated.too_close_cm, far = maxCm ?? cfg.calibrated.too_far_cm;
    cm = (calibration.reference_cm * calibration.reference_face_width) / width;
    status = cm < near ? TOO_CLOSE : cm > far ? TOO_FAR : COMFORTABLE;
  } else {
    const u = cfg.uncalibrated;
    status = width >= u.too_close_face_width ? TOO_CLOSE : width <= u.too_far_face_width ? TOO_FAR : COMFORTABLE;
  }
  if (face.clipped && status !== TOO_CLOSE) return { status: UNABLE, distance_cm: null, calibrated, reason: "face_clipped" };
  return { status, distance_cm: cm, calibrated, reason: null };
}

export class DistanceEstimator {
  constructor({ calibration = null, minCm = null, maxCm = null } = {}, cfg = THRESHOLDS.distance, smoothing = THRESHOLDS.smoothing) {
    this.cfg = cfg; this.calibration = calibration; this.minCm = minCm; this.maxCm = maxCm;
    this.ema = new EmaSmoother(smoothing.metric_ema_alpha);
    this.labels = new LabelSmoother(smoothing.label_window_frames, smoothing.label_min_fraction);
  }
  update(face) {
    let res, width = null;
    if (!face) { this.ema.reset(); res = classifyDistance(null, this.calibration, this.cfg, this.minCm, this.maxCm); }
    else {
      width = this.ema.update(face.width);
      res = classifyDistance({ ...face, width }, this.calibration, this.cfg, this.minCm, this.maxCm);
    }
    return { status: this.labels.update(res.status), frame_status: res.status, distance_cm: res.distance_cm,
             calibrated: res.calibrated, face_width: width, reason: res.reason };
  }
}

export class Calibrator {
  constructor(referenceCm, cfg = THRESHOLDS.distance) {
    if (!(referenceCm >= 20 && referenceCm <= 200)) throw new Error("Reference distance must be between 20 and 200 cm.");
    this.cfg = cfg; this.referenceCm = Number(referenceCm); this.samples = [];
  }
  add(face) {
    if (face && !face.clipped && face.width >= this.cfg.min_face_width) this.samples.push(face.width);
    return this.samples.length;
  }
  get ready() { return this.samples.length >= this.cfg.calibration_samples; }
  result(calibratedAt) {
    if (!this.ready) throw new Error("Not enough samples yet. Keep your face in view.");
    const s = [...this.samples].sort((a, b) => a - b), n = s.length;
    const median = n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2;
    if ((s[n - 1] - s[0]) / median > this.cfg.calibration_max_spread)
      throw new Error("Your face moved too much during calibration. Sit still and try again.");
    return { reference_cm: this.referenceCm, reference_face_width: Math.round(median * 1e5) / 1e5, calibrated_at: calibratedAt };
  }
}
