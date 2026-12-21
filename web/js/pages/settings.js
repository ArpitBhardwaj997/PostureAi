import { initShell, toast, applyTheme, downloadJson, importFromFile } from "../app.js";
import { getSettings, saveSettings, exportPayload, deleteAllData } from "../storage.js";
import { listCameras, openCamera, stopStream } from "../camera.js";
import { Monitor } from "../monitor.js";
import { Calibrator } from "../distance.js";
import { SCHEMAS, THRESHOLDS } from "../shared-config.js";
import { validate } from "../validation.js";

const $ = (id) => document.getElementById(id);
const NUMBERS = ["poor_posture_seconds", "distance_seconds", "cooldown_seconds", "break_interval_minutes", "distance_min_cm", "distance_max_cm"];
const CHECKS = ["sound_enabled", "notifications_enabled", "mirror_preview"];
const SELECTS = ["posture_sensitivity", "theme"];
const props = SCHEMAS.settings.properties;
let settings, calibrator = null;

function fillForm() {
  for (const key of NUMBERS) {
    const el = $(key); el.value = settings[key];
    el.min = props[key].minimum; el.max = props[key].maximum; el.step = props[key].type === "integer" ? 1 : "any";
  }
  CHECKS.forEach((k) => { $(k).checked = settings[k]; });
  SELECTS.forEach((k) => { $(k).value = settings[k]; });
  setCameraOptions([], settings.camera_device_id);
  showCalibration();
}

function setCameraOptions(cameras, selectedId) {
  const sel = $("camera");
  sel.replaceChildren(new Option("Default (front camera)", ""));
  cameras.forEach((c) => sel.add(new Option(c.label, c.id)));
  if (selectedId && !cameras.some((c) => c.id === selectedId)) sel.add(new Option("Previously selected camera", selectedId));
  sel.value = selectedId || "";
}

async function saveForm(event) {
  event.preventDefault();
  const values = {};
  const errors = [];
  for (const key of NUMBERS) {
    values[key] = Number($(key).value);
    if ($(key).value.trim() === "" || validate(values[key], props[key]).length)
      errors.push(`${document.querySelector(`label[for=${key}]`).textContent}: enter a number from ${props[key].minimum} to ${props[key].maximum}${props[key].type === "integer" ? " (whole number)" : ""}`);
  }
  if (!errors.length && values.distance_min_cm >= values.distance_max_cm) errors.push("The 'too close' distance must be smaller than the 'too far' distance.");
  if (errors.length) { toast(errors[0], "error", 7000); return; }
  CHECKS.forEach((k) => { values[k] = $(k).checked; });
  SELECTS.forEach((k) => { values[k] = $(k).value; });
  settings = await saveSettings({ ...settings, ...values, camera_device_id: $("camera").value || null });
  applyTheme(settings.theme);
  toast("Settings saved.", "success");
}

async function findCameras() {
  try {
    stopStream(await openCamera(null)); // permission prompt, so the device names become available
    setCameraOptions(await listCameras(), $("camera").value || settings.camera_device_id);
  } catch (err) { toast(err.message, "error", 8000); }
}

// ---- calibration ----------------------------------------------------------------------
const calMonitor = new Monitor({
  video: $("calVideo"), canvas: $("calOverlay"), usePose: false,
  onResult: handleCalibrationFrame,
  onError: (err) => toast(err.message, "error"),
  onState: (state) => {
    $("calStart").disabled = state !== "idle";
    $("calCancel").disabled = state !== "running";
    $("calEmpty").classList.toggle("hidden", state !== "idle");
    if (state === "idle") calibrator = null;
  },
});

function showCalibration() {
  const c = settings.calibration;
  $("calStatus").textContent = c
    ? `Calibrated on ${new Date(c.calibrated_at).toLocaleDateString()}: reference ${c.reference_cm} cm, face width ${(c.reference_face_width * 100).toFixed(1)}% of the frame. Distances are estimates.`
    : "Not calibrated. PostureAI shows relative distance only.";
  if (c) $("calRef").value = c.reference_cm;
}

async function startCalibration() {
  try { calibrator = new Calibrator(Number($("calRef").value)); } catch (err) { toast(err.message, "error"); return; }
  $("calProgress").value = 0;
  $("calMessage").textContent = "Starting the camera...";
  $("calWrap").classList.toggle("mirror", settings.mirror_preview);
  try { await calMonitor.start(settings); } catch (err) { toast(err.message, "error", 8000); calibrator = null; return; }
  $("calMessage").textContent = "Keep still and look at the screen while the bar fills.";
}

async function handleCalibrationFrame({ face }) {
  if (!calibrator) return;
  const n = calibrator.add(face);
  $("calProgress").value = Math.min(100, (n / THRESHOLDS.distance.calibration_samples) * 100);
  if (!face) $("calMessage").textContent = "No face in view. Look at the camera.";
  else if (face.clipped) $("calMessage").textContent = "Move back until your whole face is in view.";
  else $("calMessage").textContent = "Keep still and look at the screen while the bar fills.";
  if (!calibrator.ready) return;
  const done = calibrator;
  calibrator = null;
  try {
    settings = await saveSettings({ ...settings, calibration: done.result(new Date().toISOString()) });
    showCalibration();
    toast("Calibration saved.", "success");
    $("calMessage").textContent = "Done. Your distance estimates now use this reference.";
  } catch (err) { toast(err.message, "error", 8000); $("calMessage").textContent = err.message; }
  calMonitor.stop();
}

(async () => {
  settings = await initShell("settings");
  fillForm();
  $("settingsForm").addEventListener("submit", saveForm);
  $("refreshCameras").addEventListener("click", findCameras);
  $("calStart").addEventListener("click", startCalibration);
  $("calCancel").addEventListener("click", () => { calMonitor.stop(); $("calMessage").textContent = "Calibration cancelled."; });
  $("calReset").addEventListener("click", async () => {
    settings = await saveSettings({ ...settings, calibration: null }); showCalibration(); toast("Calibration removed.", "success");
  });
  $("exportAll").addEventListener("click", async () => downloadJson(`postureai-export-${new Date().toISOString().slice(0, 10)}.json`, await exportPayload()));
  $("importFile").addEventListener("change", async (e) => {
    await importFromFile(e.target.files[0]); e.target.value = "";
    settings = await getSettings(); fillForm(); applyTheme(settings.theme);
  });
  $("deleteAll").addEventListener("click", () => { $("deleteConfirm").hidden = false; });
  $("deleteNo").addEventListener("click", () => { $("deleteConfirm").hidden = true; });
  $("deleteYes").addEventListener("click", async () => {
    await deleteAllData(); settings = await getSettings(); fillForm(); applyTheme(settings.theme);
    $("deleteConfirm").hidden = true; toast("All data deleted.", "success");
  });
  window.addEventListener("pagehide", () => calMonitor.stop());
})();
