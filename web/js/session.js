// Same behaviour as python_core/sessions/session_tracker.py
import { THRESHOLDS } from "./shared-config.js";
import { isoUtc } from "./alerts.js";
import { detectionAvailability, postureIndicator } from "./analytics.js";

const STATES = ["good", "needs_adjustment", "poor", "not_detected"];
const round1 = (x) => Math.round(x * 10) / 10;
export const newId = () =>
  globalThis.crypto?.randomUUID ? crypto.randomUUID() : `s-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`;

export class SessionTracker {
  constructor(now, source = "web", id = null, maxGap = THRESHOLDS.session.max_gap_seconds) {
    this.id = id || newId(); this.source = source; this.started = now; this.ended = null; this.maxGap = maxGap;
    this.seconds = Object.fromEntries(STATES.map((s) => [s, 0]));
    this.distanceWarnings = 0; this.breaks = 0; this.events = [];
    this.lastTime = null; this.lastState = null;
  }
  /** Call once per processed frame. Time since the last frame is credited to the previous state;
   *  gaps longer than maxGap (frozen tab, sleep) are not counted. */
  update(now, postureLabel) {
    if (this.lastTime !== null) {
      const dt = Math.min(Math.max(now - this.lastTime, 0), this.maxGap);
      this.seconds[this.lastState] += dt;
    }
    this.lastTime = now;
    this.lastState = STATES.includes(postureLabel) ? postureLabel : "not_detected";
  }
  addAlert(alert) {
    this.events.push({ type: alert.type, time: alert.time, message: alert.message });
    if (alert.type === "distance") this.distanceWarnings += 1;
  }
  addBreak() { this.breaks += 1; }
  snapshot(now) {
    const end = this.ended !== null ? this.ended : now;
    const rec = {
      schema_version: 1, id: this.id, source: this.source,
      started_at: isoUtc(this.started), ended_at: isoUtc(end),
      duration_seconds: round1(Math.max(0, end - this.started)),
      good_seconds: round1(this.seconds.good), needs_adjustment_seconds: round1(this.seconds.needs_adjustment),
      poor_seconds: round1(this.seconds.poor), not_detected_seconds: round1(this.seconds.not_detected),
      distance_warning_count: this.distanceWarnings, break_count: this.breaks,
      alert_events: [...this.events],
    };
    rec.detection_availability = detectionAvailability(rec);
    rec.posture_indicator = postureIndicator(rec);
    return rec;
  }
  finish(now) { this.ended = now; return this.snapshot(now); }
}
