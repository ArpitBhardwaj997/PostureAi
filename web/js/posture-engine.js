// Same rules as python_core/posture/engine.py. Thresholds come from shared/constants/thresholds.json.
// These are heuristics from a 2D webcam image, not a medical measurement.
import { THRESHOLDS } from "./shared-config.js";
import { EmaSmoother, LabelSmoother } from "./smoothing.js";

export const GOOD = "good", ADJUST = "needs_adjustment", POOR = "poor", NOT_DETECTED = "not_detected";
const LABEL_BY_LEVEL = [GOOD, ADJUST, POOR];
const METRICS = [
  ["shoulder_tilt_deg", "shoulder_tilt", "low"],
  ["neck_inclination_deg", "neck_inclination", "low"],
  ["head_drop_ratio", "head_drop", "high"],
  ["torso_inclination_deg", "torso_inclination", "low"],
];

const toDeg = (r) => (r * 180) / Math.PI;
export const angleFromVertical = (dx, dy) => toDeg(Math.atan2(Math.abs(dx), Math.abs(dy)));
export const angleFromHorizontal = (dx, dy) => toDeg(Math.atan2(Math.abs(dy), Math.abs(dx)));
const isVisible = (lm, min) => !!lm && (lm.visibility ?? 1) >= min;

export function computeMetrics(lm, aspect = 1, cfg = THRESHOLDS.posture) {
  if (!lm) return null;
  const vmin = cfg.min_landmark_visibility;
  const ls = lm.left_shoulder, rs = lm.right_shoulder;
  if (!(isVisible(ls, vmin) && isVisible(rs, vmin))) return null;
  const pt = (p) => [p.x * aspect, p.y];
  const left = pt(ls), right = pt(rs);
  const shoulderWidth = Math.hypot(right[0] - left[0], right[1] - left[1]);
  if (shoulderWidth < cfg.min_shoulder_width) return null;
  const mid = [(left[0] + right[0]) / 2, (left[1] + right[1]) / 2];

  const ears = ["left_ear", "right_ear"].filter((n) => isVisible(lm[n], vmin)).map((n) => pt(lm[n]));
  if (!ears.length) return null;
  const earMid = [ears.reduce((a, e) => a + e[0], 0) / ears.length, ears.reduce((a, e) => a + e[1], 0) / ears.length];
  const neck = ears.length === 2 ? angleFromVertical(earMid[0] - mid[0], earMid[1] - mid[1]) : null;

  let torso = null;
  if (isVisible(lm.left_hip, vmin) && isVisible(lm.right_hip, vmin)) {
    const a = pt(lm.left_hip), b = pt(lm.right_hip);
    const hipMid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
    torso = angleFromVertical(mid[0] - hipMid[0], mid[1] - hipMid[1]);
  }
  return {
    shoulder_tilt_deg: angleFromHorizontal(right[0] - left[0], right[1] - left[1]),
    neck_inclination_deg: neck,
    head_drop_ratio: (mid[1] - earMid[1]) / shoulderWidth,
    torso_inclination_deg: torso,
  };
}

const levelLow = (v, rule, s) => (v <= rule.good_max * s ? 0 : v <= rule.adjust_max * s ? 1 : 2);
const levelHigh = (v, rule, s) => (v >= rule.good_min / s ? 0 : v >= rule.adjust_min / s ? 1 : 2);

export function classifyMetrics(metrics, cfg = THRESHOLDS.posture, scale = 1) {
  if (!metrics) return { label: NOT_DETECTED, issues: [], levels: {} };
  const levels = {}, issues = [];
  for (const [key, issue, direction] of METRICS) {
    const value = metrics[key];
    if (value === null || value === undefined) continue;
    levels[key] = (direction === "low" ? levelLow : levelHigh)(value, cfg[key], scale);
    if (levels[key] >= 1) issues.push(issue);
  }
  return { label: LABEL_BY_LEVEL[Math.max(...Object.values(levels))], issues, levels };
}

export function classifyPosture(lm, aspect = 1, scale = 1, cfg = THRESHOLDS.posture) {
  const metrics = computeMetrics(lm, aspect, cfg);
  return { metrics, ...classifyMetrics(metrics, cfg, scale) };
}

export class PostureEngine {
  constructor(sensitivity = "normal", cfg = THRESHOLDS.posture, smoothing = THRESHOLDS.smoothing) {
    this.cfg = cfg;
    this.scale = THRESHOLDS.sensitivity[sensitivity] ?? 1;
    this.ema = Object.fromEntries(METRICS.map(([k]) => [k, new EmaSmoother(smoothing.metric_ema_alpha)]));
    this.labels = new LabelSmoother(smoothing.label_window_frames, smoothing.label_min_fraction);
  }
  update(landmarks, aspect = 1) {
    const raw = computeMetrics(landmarks, aspect, this.cfg);
    let smoothed = null;
    if (raw === null) Object.values(this.ema).forEach((e) => e.reset());
    else smoothed = Object.fromEntries(Object.keys(this.ema).map((k) => [k, this.ema[k].update(raw[k])]));
    const result = classifyMetrics(smoothed, this.cfg, this.scale);
    return { label: this.labels.update(result.label), frame_label: result.label, metrics: smoothed, issues: result.issues };
  }
  reset() { Object.values(this.ema).forEach((e) => e.reset()); this.labels.reset(); }
}
