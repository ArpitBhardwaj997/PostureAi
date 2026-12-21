import test from "node:test";
import assert from "node:assert/strict";
import { PostureEngine } from "../../web/js/posture-engine.js";
import { DistanceEstimator, Calibrator } from "../../web/js/distance.js";
import { AlertManager } from "../../web/js/alerts.js";
import { SessionTracker } from "../../web/js/session.js";
import { dailyTotals, summarize, compareSessions } from "../../web/js/analytics.js";
import { LabelSmoother, EmaSmoother } from "../../web/js/smoothing.js";
import { parseImport, sanitizeSettings, validateSession } from "../../web/js/validation.js";
import { SETTINGS_DEFAULTS } from "../../web/js/shared-config.js";

const lm = (x, y, v = 0.99) => ({ x, y, visibility: v });
const GOOD = { left_shoulder: lm(0.35, 0.7), right_shoulder: lm(0.65, 0.7), left_ear: lm(0.43, 0.55), right_ear: lm(0.57, 0.55) };
const TILTED = { ...GOOD, right_shoulder: lm(0.65, 0.78) };
const SETTINGS = { poor_posture_seconds: 30, distance_seconds: 20, cooldown_seconds: 120, break_interval_minutes: 30 };
const run = (mgr, a, b, posture = "good", distance = "comfortable", step = 1) => {
  const fired = [];
  for (let t = a; t <= b; t += step) fired.push(...mgr.update(t, posture, distance));
  return fired;
};

test("smoothers", () => {
  const e = new EmaSmoother(0.5);
  assert.equal(e.update(10), 10); assert.equal(e.update(20), 15); assert.equal(e.update(null), null);
  const s = new LabelSmoother(4, 0.75);
  ["a", "a", "a", "a"].forEach((l) => s.update(l));
  assert.equal(s.update("b"), "a"); assert.equal(s.update("b"), "a");
});

test("a single bad frame does not flip the status; a sustained change does", () => {
  const eng = new PostureEngine();
  for (let i = 0; i < 20; i++) assert.equal(eng.update(GOOD).label, "good");
  assert.equal(eng.update(TILTED).label, "good");
  let last;
  for (let i = 0; i < 30; i++) last = eng.update(TILTED).label;
  assert.equal(last, "poor");
});

test("missing landmarks end in not_detected", () => {
  const eng = new PostureEngine();
  for (let i = 0; i < 15; i++) eng.update(GOOD);
  let out;
  for (let i = 0; i < 30; i++) out = eng.update(null);
  assert.equal(out.label, "not_detected"); assert.equal(out.metrics, null);
});

test("distance estimator and calibration", () => {
  const est = new DistanceEstimator();
  const face = (w) => ({ width: w, height: w, cx: 0.5, cy: 0.5, clipped: false });
  for (let i = 0; i < 20; i++) est.update(face(0.25));
  assert.equal(est.update(face(0.45)).status, "comfortable");
  const cal = new Calibrator(60);
  for (let i = 0; i < 30; i++) cal.add(face(0.25 + ((i % 3) - 1) * 0.002));
  const r = cal.result("2026-01-01T00:00:00.000Z");
  assert.equal(r.reference_cm, 60); assert.ok(r.reference_face_width > 0.24 && r.reference_face_width < 0.26);
  assert.throws(() => new Calibrator(5));
  const moving = new Calibrator(60);
  for (let i = 0; i < 30; i++) moving.add(face(i % 2 ? 0.15 : 0.3));
  assert.throws(() => moving.result("x"));
});

test("alerts need persistence, respect cooldown and break reminders work", () => {
  let m = new AlertManager(SETTINGS, 0);
  assert.deepEqual(run(m, 0, 29, "poor"), []);
  assert.deepEqual(run(m, 30, 30, "poor").map((a) => a.type), ["poor_posture"]);
  m = new AlertManager(SETTINGS, 0);
  assert.equal(run(m, 0, 100, "poor").length, 1);
  assert.equal(run(m, 101, 200, "poor").length, 1);
  m = new AlertManager(SETTINGS, 0);
  assert.deepEqual(run(m, 0, 25, "good", "too_close").map((a) => a.type), ["distance"]);
  m = new AlertManager(SETTINGS, 0);
  assert.deepEqual(run(m, 0, 200, "needs_adjustment"), []);
  m = new AlertManager(SETTINGS, 0);
  assert.deepEqual(run(m, 0, 1799, "good", "comfortable", 10), []);
  assert.deepEqual(m.update(1800, "good", "comfortable").map((a) => a.type), ["break"]);
  m.registerBreak(1800);
  assert.deepEqual(run(m, 1801, 3000, "good", "comfortable", 10), []);
});

function simulate() {
  const t = new SessionTracker(1000, "web");
  ["good", 20, "poor", 10, "needs_adjustment", 5, "not_detected", 5].forEach(() => {});
  const seq = [...Array(20).fill("good"), ...Array(10).fill("poor"), ...Array(5).fill("needs_adjustment"), ...Array(5).fill("not_detected")];
  seq.forEach((label, i) => t.update(1000 + i, label));
  return t;
}

test("session tracking matches the Python implementation", () => {
  const t = simulate();
  t.addAlert({ type: "distance", time: "2026-01-01T00:00:00.000Z", message: "x" });
  t.addBreak();
  const rec = t.finish(1040);
  assert.equal(rec.good_seconds, 20); assert.equal(rec.poor_seconds, 10);
  assert.equal(rec.needs_adjustment_seconds, 5); assert.equal(rec.not_detected_seconds, 4);
  assert.equal(rec.posture_indicator, Math.round((100 * 20 / 35) * 10) / 10);
  assert.equal(rec.distance_warning_count, 1); assert.equal(rec.break_count, 1);
  assert.deepEqual(validateSession(rec), []);
  assert.notEqual(new SessionTracker(0).id, new SessionTracker(0).id);
  const short = new SessionTracker(0); for (let s = 0; s < 5; s++) short.update(s, "good");
  assert.equal(short.finish(5).posture_indicator, null);
  const gap = new SessionTracker(0, "web", null, 3); gap.update(0, "good"); gap.update(100, "good");
  assert.equal(gap.seconds.good, 3);
});

test("analytics", () => {
  const a = simulate().finish(1040);
  const b = new SessionTracker(1000 + 86400); for (let s = 0; s < 30; s++) b.update(1000 + 86400 + s, "poor");
  const rb = b.finish(1000 + 86400 + 30);
  const days = dailyTotals([a, rb], 0);
  assert.deepEqual(days.map((d) => d.date), ["1970-01-01", "1970-01-02"]);
  assert.equal(days[1].posture_indicator, 0);
  assert.equal(summarize([a, rb]).sessions, 2);
  assert.deepEqual(compareSessions([rb, a]).map((c) => c.id), [a.id, rb.id]);
});

test("settings sanitising and import validation", () => {
  const s = sanitizeSettings({ theme: "purple", cooldown_seconds: 90, unknown: 1, sound_enabled: "yes" });
  assert.equal(s.theme, "system"); assert.equal(s.cooldown_seconds, 90); assert.equal(s.sound_enabled, true); assert.ok(!("unknown" in s));
  const r = sanitizeSettings({ distance_min_cm: 90, distance_max_cm: 50 });
  assert.deepEqual([r.distance_min_cm, r.distance_max_cm], [40, 80]);

  const good = simulate().finish(1040);
  const parsed = parseImport(JSON.stringify({ sessions: [good, { id: "junk" }], settings: { cooldown_seconds: 200, camera_index: 5, calibration: null } }));
  assert.equal(parsed.sessions.length, 1); assert.equal(parsed.skipped, 1);
  assert.deepEqual(parsed.settings, { cooldown_seconds: 200 });
  for (const bad of ["not json", "[]", '{"sessions":"no"}', "null"]) assert.throws(() => parseImport(bad));
  assert.equal(SETTINGS_DEFAULTS.calibration, null);
});
