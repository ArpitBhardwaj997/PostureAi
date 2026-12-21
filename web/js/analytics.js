// Same definitions as python_core/sessions/analytics.py
import { THRESHOLDS } from "./shared-config.js";

export const validSeconds = (s) => s.good_seconds + s.needs_adjustment_seconds + s.poor_seconds;
const round1 = (x) => Math.round(x * 10) / 10;

/** Share of valid (person detected) time spent in good posture, in percent. Not a health score. */
export function postureIndicator(s) {
  const valid = validSeconds(s);
  if (valid < THRESHOLDS.session.min_valid_seconds_for_indicator) return null;
  return round1((100 * s.good_seconds) / valid);
}
export function detectionAvailability(s) {
  const total = validSeconds(s) + s.not_detected_seconds;
  return total <= 0 ? null : Math.round((validSeconds(s) / total) * 1000) / 1000;
}

export const localDay = (iso, offsetMinutes = null) => {
  const d = new Date(iso);
  if (offsetMinutes === null) {
    const p = (n) => String(n).padStart(2, "0");
    return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
  }
  return new Date(d.getTime() + offsetMinutes * 60000).toISOString().slice(0, 10);
};

const emptyTotals = () => ({ sessions: 0, monitored_seconds: 0, good_seconds: 0, needs_adjustment_seconds: 0, poor_seconds: 0, distance_warnings: 0, breaks: 0 });
function add(t, s) {
  t.sessions += 1;
  t.monitored_seconds += validSeconds(s) + s.not_detected_seconds;
  t.good_seconds += s.good_seconds; t.needs_adjustment_seconds += s.needs_adjustment_seconds; t.poor_seconds += s.poor_seconds;
  t.distance_warnings += s.distance_warning_count; t.breaks += s.break_count;
}

/** offsetMinutes: pass 0 for UTC in tests; null uses the browser's local time zone. */
export function dailyTotals(sessions, offsetMinutes = null) {
  const days = new Map();
  for (const s of sessions) {
    const day = localDay(s.started_at, offsetMinutes);
    if (!days.has(day)) days.set(day, { date: day, ...emptyTotals() });
    add(days.get(day), s);
  }
  const out = [...days.values()].sort((a, b) => (a.date < b.date ? -1 : 1));
  out.forEach((d) => { d.posture_indicator = postureIndicator(d); });
  return out;
}
export function summarize(sessions) {
  const t = emptyTotals();
  sessions.forEach((s) => add(t, s));
  t.posture_indicator = postureIndicator(t);
  return t;
}
export function compareSessions(sessions, limit = 10) {
  return [...sessions].sort((a, b) => (a.started_at < b.started_at ? -1 : 1)).slice(-limit).map((s) => ({
    id: s.id, started_at: s.started_at, duration_seconds: s.duration_seconds,
    posture_indicator: postureIndicator(s), distance_warnings: s.distance_warning_count,
  }));
}
