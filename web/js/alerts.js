// Same behaviour as python_core/alerts/alert_manager.py. `now` is epoch seconds.
import { THRESHOLDS } from "./shared-config.js";

export const ALERT_MESSAGES = {
  poor_posture: "Poor posture for a while. Sit upright and relax your shoulders.",
  distance: "You are too close to the screen. Move back a little.",
  break: "Time for a short break. Stand up, stretch and rest your eyes.",
};
export const isoUtc = (ts) => new Date(ts * 1000).toISOString();

export class PersistentCondition {
  constructor(threshold, grace) { this.threshold = threshold; this.grace = grace; this.since = null; this.lastActive = null; }
  update(active, now) {
    if (active) {
      this.lastActive = now;
      if (this.since === null) this.since = now;
    } else if (this.since !== null && now - this.lastActive > this.grace) this.since = null;
    return this.since !== null && now - this.since >= this.threshold;
  }
  reset() { this.since = null; this.lastActive = null; }
}

export class AlertManager {
  constructor(settings, startTime, grace = THRESHOLDS.alerts.grace_seconds) {
    this.cooldown = settings.cooldown_seconds;
    this.breakInterval = settings.break_interval_minutes * 60;
    this.posture = new PersistentCondition(settings.poor_posture_seconds, grace);
    this.distance = new PersistentCondition(settings.distance_seconds, grace);
    this.breakRef = startTime;
    this.lastFired = {};
  }
  _fire(kind, now, out) {
    const last = this.lastFired[kind];
    if (last !== undefined && now - last < this.cooldown) return;
    this.lastFired[kind] = now;
    out.push({ type: kind, time: isoUtc(now), message: ALERT_MESSAGES[kind] });
  }
  update(now, postureLabel, distanceStatus) {
    const out = [];
    if (this.posture.update(postureLabel === "poor", now)) this._fire("poor_posture", now, out);
    if (this.distance.update(distanceStatus === "too_close", now)) this._fire("distance", now, out);
    if (now - this.breakRef >= this.breakInterval) this._fire("break", now, out);
    return out;
  }
  registerBreak(now) { this.breakRef = now; this.posture.reset(); this.distance.reset(); }
}
