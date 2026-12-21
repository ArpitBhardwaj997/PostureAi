import { initShell, toast, beep, notifyUser, askNotificationPermission, POSTURE_TEXT, DISTANCE_TEXT, ISSUE_TEXT, formatDuration, formatClock, h } from "../app.js";
import { Monitor } from "../monitor.js";
import { AlertManager } from "../alerts.js";
import { SessionTracker } from "../session.js";
import { postureIndicator } from "../analytics.js";
import { getSettings, putSession } from "../storage.js";
import { THRESHOLDS } from "../shared-config.js";

const $ = (id) => document.getElementById(id);
const REASON_TEXT = {
  no_face: "No face in view.",
  face_too_small: "Your face is too small to measure. Move a little closer.",
  face_clipped: "Part of your face is outside the frame.",
};
let settings, tracker = null, alerts = null, timerId = null, autosaveId = null;

const monitor = new Monitor({
  video: $("video"), canvas: $("overlay"),
  onResult: handleResult,
  onError: (err) => toast(err.message, "error"),
  onState: handleState,
});

function setPill(text, cls = "") { const p = $("statusPill"); p.textContent = text; p.className = `pill ${cls}`; }

function resetStatus() {
  $("postureCard").className = "stat"; $("postureValue").textContent = "Not monitoring";
  $("postureNote").textContent = ""; $("postureIssues").replaceChildren();
  $("distanceCard").className = "stat"; $("distanceValue").textContent = "Not monitoring"; $("distanceNote").textContent = "";
}

function handleState(state) {
  const running = state === "running";
  $("startBtn").disabled = state !== "idle";
  $("stopBtn").disabled = !running;
  $("breakBtn").disabled = !running;
  $("videoEmpty").classList.toggle("hidden", state !== "idle");
  if (state === "starting") setPill("Starting camera and models...", "busy");
  else if (running) setPill("Monitoring: camera is on", "live");
  else { setPill("Camera off"); resetStatus(); finishSession(); }
}

function handleResult(r) {
  if (!tracker) return;
  const { time, posture, distance } = r;
  tracker.update(time, posture.label);
  for (const alert of alerts.update(time, posture.label, distance.status)) { tracker.addAlert(alert); showAlert(alert); }
  render(r);
}

function render({ posture, distance }) {
  $("postureCard").className = `stat ${posture.label}`;
  $("postureValue").textContent = POSTURE_TEXT[posture.label];
  const issues = posture.label === "poor" || posture.label === "needs_adjustment" ? posture.issues : [];
  $("postureIssues").replaceChildren(...issues.map((i) => h("li", {}, ISSUE_TEXT[i])));
  $("postureNote").textContent = posture.label === "not_detected" ? "Sit so both shoulders and both ears are in view." : "";

  $("distanceCard").className = `stat ${distance.status === "unable" ? "" : distance.status}`;
  $("distanceValue").textContent = DISTANCE_TEXT[distance.status];
  let note = "";
  if (distance.status === "unable") note = REASON_TEXT[distance.reason] || "";
  else if (distance.calibrated && distance.distance_cm) note = `About ${Math.round(distance.distance_cm)} cm from the camera`;
  else if (!distance.calibrated) note = "Relative estimate. Calibrate in Settings to see centimetres.";
  $("distanceNote").textContent = note;
}

function showAlert(alert) {
  const list = $("alertList");
  list.prepend(h("li", { class: alert.type }, alert.message, h("time", {}, new Date(alert.time).toLocaleTimeString())));
  while (list.children.length > 5) list.lastChild.remove();
  $("alertEmpty").hidden = true;
  toast(alert.message, "warn", 7000);
  if (settings.sound_enabled) beep();
  if (settings.notifications_enabled) notifyUser("PostureAI", alert.message);
}

function tickTimer() {
  if (!tracker) return;
  const now = Date.now() / 1000;
  $("timerValue").textContent = formatClock(now - tracker.started);
  const pct = postureIndicator(tracker.snapshot(now));
  $("ring").style.setProperty("--pct", pct ?? 0);
  $("ringValue").textContent = pct === null ? "n/a" : `${Math.round(pct)}%`;
  $("indicatorNote").textContent = pct === null ? "Needs about 10 seconds of detected posture." : "Share of detected time spent in good posture.";
}

async function finishSession() {
  if (!tracker) return;
  const t = tracker;
  tracker = null; alerts = null;
  clearInterval(timerId); clearInterval(autosaveId);
  const record = t.finish(Date.now() / 1000);
  if (record.duration_seconds < 5) { toast("That session was too short to save.", "info"); return; }
  try {
    await putSession(record);
    showSummary(record);
    toast("Session saved.", "success");
  } catch (err) { toast(`Could not save the session: ${err.message}`, "error"); }
}

function showSummary(rec) {
  const rows = [
    ["Length", formatDuration(rec.duration_seconds)],
    ["Good-posture share", rec.posture_indicator === null ? "Not enough detected time" : `${rec.posture_indicator}%`],
    ["Good posture", formatDuration(rec.good_seconds)],
    ["Needs adjustment", formatDuration(rec.needs_adjustment_seconds)],
    ["Poor posture", formatDuration(rec.poor_seconds)],
    ["Detected for", rec.detection_availability === null ? "n/a" : `${Math.round(rec.detection_availability * 100)}% of the session`],
    ["Distance warnings", rec.distance_warning_count],
    ["Breaks taken", rec.break_count],
  ];
  $("summaryBody").replaceChildren(...rows.flatMap(([k, v]) => [h("dt", {}, k), h("dd", {}, v)]));
  $("summaryCard").hidden = false;
}

async function start() {
  $("startBtn").disabled = true;
  settings = await getSettings();
  $("videoWrap").classList.toggle("mirror", settings.mirror_preview);
  if (settings.notifications_enabled) askNotificationPermission();
  try { await monitor.start(settings); }
  catch (err) { toast(err.message, "error", 8000); return; }
  const now = Date.now() / 1000;
  tracker = new SessionTracker(now, "web");
  alerts = new AlertManager(settings, now);
  $("alertList").replaceChildren(); $("alertEmpty").hidden = false; $("summaryCard").hidden = true;
  timerId = setInterval(tickTimer, 1000);
  autosaveId = setInterval(() => { if (tracker) putSession(tracker.snapshot(Date.now() / 1000)).catch(() => {}); }, THRESHOLDS.session.autosave_seconds * 1000);
  tickTimer();
}

(async () => {
  settings = await initShell("dashboard");
  $("videoWrap").classList.toggle("mirror", settings.mirror_preview);
  $("startBtn").addEventListener("click", start);
  $("stopBtn").addEventListener("click", () => monitor.stop());
  $("breakBtn").addEventListener("click", () => {
    if (!tracker) return;
    alerts.registerBreak(Date.now() / 1000); tracker.addBreak();
    toast("Break recorded. The break timer has restarted.", "success");
  });
  window.addEventListener("pagehide", () => { if (monitor.running) monitor.stop(); });
})();
