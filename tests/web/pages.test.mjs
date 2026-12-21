// Runs the real page scripts (bundled with esbuild) inside jsdom with a fake IndexedDB, a fake camera and fake
// MediaPipe detectors. Skipped when the dev dependencies are not installed (run `npm install` first).
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
let esbuild, JSDOM, IDBFactory;
try {
  esbuild = await import("esbuild");
  ({ JSDOM } = await import("jsdom"));
  ({ IDBFactory } = await import("fake-indexeddb"));
} catch { /* dependencies missing: tests below are skipped */ }
const skip = !esbuild ? "run `npm install` to enable the page tests" : false;

const STUB_VISION = `
const lm = () => Array.from({ length: 33 }, () => ({ x: 0.5, y: 0.5, visibility: 0 }));
const POSE = lm();
Object.assign(POSE, { 0: { x: 0.5, y: 0.45, visibility: 1 }, 7: { x: 0.43, y: 0.55, visibility: 1 }, 8: { x: 0.57, y: 0.55, visibility: 1 },
  11: { x: 0.35, y: 0.7, visibility: 1 }, 12: { x: 0.65, y: 0.78, visibility: 1 } });
const FACE = [{ x: 0.35, y: 0.3 }, { x: 0.65, y: 0.3 }, { x: 0.5, y: 0.6 }];
export const FilesetResolver = { forVisionTasks: async () => ({}) };
export const PoseLandmarker = { createFromOptions: async () => ({ detectForVideo: () => ({ landmarks: [POSE] }) }) };
export const FaceLandmarker = { createFromOptions: async () => ({ detectForVideo: () => ({ faceLandmarks: [FACE] }) }) };
`;
const stubPlugin = { name: "stub-vision", setup(b) {
  b.onResolve({ filter: /vision_bundle\.mjs$/ }, () => ({ path: "stub-vision", namespace: "stub" }));
  b.onLoad({ filter: /.*/, namespace: "stub" }, () => ({ contents: STUB_VISION, loader: "js" }));
} };
const bundles = new Map();
async function bundle(key, opts) {
  if (!bundles.has(key)) {
    const r = await esbuild.build({ bundle: true, format: "iife", write: false, plugins: [stubPlugin], logLevel: "silent",
      define: { "import.meta.url": '"http://localhost/js/detector.js"' }, ...opts });
    bundles.set(key, r.outputFiles[0].text);
  }
  return bundles.get(key);
}
const pageBundle = (name) => bundle(name, { entryPoints: [path.join(ROOT, "web/js/pages", `${name}.js`)] });
const storageBundle = () => bundle("storage", { stdin: { contents: `import * as s from "./storage.js"; window.__s = s;`, resolveDir: path.join(ROOT, "web/js"), loader: "js" } });

const until = async (fn, ms = 8000) => {
  const end = Date.now() + ms;
  while (Date.now() < end) { const v = await fn(); if (v) return v; await new Promise((r) => setTimeout(r, 25)); }
  throw new Error("timed out waiting for the page");
};

/** Load a page in jsdom. `idb` is shared between loads so pages see each other's data. */
async function loadPage(html, script, idb, extra = () => {}) {
  const body = readFileSync(path.join(ROOT, "web", `${html}.html`), "utf8").replace(/<script[^>]*src=[^>]*><\/script>/g, "").replace(/<script type="module">[\s\S]*?<\/script>/g, "");
  const dom = new JSDOM(body, { runScripts: "outside-only", pretendToBeVisual: true, url: "http://localhost/" });
  const w = dom.window;
  w.indexedDB = idb; w.structuredClone = structuredClone; w.isSecureContext = true;
  w.matchMedia = () => ({ matches: false, addEventListener() {} });
  w.HTMLCanvasElement.prototype.getContext = () => new Proxy({}, { get: () => () => {}, set: () => true });
  w.confirm = () => true;
  extra(w);
  w.eval(await pageBundle(script));
  await until(() => w.document.querySelector("header.topbar"));
  return w;
}
const rawStore = (idb, store, mode = "readonly") => new Promise((res, rej) => {
  const r = idb.open("postureai", 1);
  r.onupgradeneeded = () => { r.result.createObjectStore("settings", { keyPath: "key" }); r.result.createObjectStore("sessions", { keyPath: "id" }).createIndex("started_at", "started_at"); };
  r.onsuccess = () => res(r.result.transaction(store, mode).objectStore(store));
  r.onerror = () => rej(r.error);
});
const idbGetAll = async (idb, store) => new Promise(async (res) => { const req = (await rawStore(idb, store)).getAll(); req.onsuccess = () => res(req.result); });
const idbPut = async (idb, store, value) => new Promise(async (res) => { const tx = (await rawStore(idb, store, "readwrite")); const req = tx.put(value); req.onsuccess = () => res(); });

const session = (n, extra = {}) => ({
  schema_version: 1, id: `sess-${n}`, source: "web", started_at: new Date(Date.UTC(2026, 11, n, 10)).toISOString(),
  ended_at: new Date(Date.UTC(2026, 11, n, 11)).toISOString(), duration_seconds: 3600, good_seconds: 2400, needs_adjustment_seconds: 600,
  poor_seconds: 400, not_detected_seconds: 200, distance_warning_count: n, break_count: 2, alert_events: [], ...extra,
});

test("history page lists sessions, skips corrupted records, filters by date and shows details safely", { skip }, async () => {
  const idb = new IDBFactory();
  const evil = `<img src=x onerror="window.__pwned=1">`;
  await idbPut(idb, "sessions", session(1));
  await idbPut(idb, "sessions", session(5, { alert_events: [{ type: "poor_posture", time: new Date().toISOString(), message: evil }] }));
  await idbPut(idb, "sessions", session(9));
  await idbPut(idb, "sessions", { id: "corrupt", started_at: "not a date" });
  const w = await loadPage("history", "history", idb);
  await until(() => w.document.querySelectorAll("#rows tr").length === 3);
  assert.match(w.document.getElementById("rows").textContent, /web/);
  const from = w.document.getElementById("fromDate"); from.value = "2026-12-04"; from.dispatchEvent(new w.Event("change"));
  await until(() => w.document.querySelectorAll("#rows tr").length === 2);
  w.document.querySelectorAll("#rows tr")[1].click(); // the Dec 5 session (list is newest first)
  await until(() => !w.document.getElementById("detail").hidden);
  assert.match(w.document.getElementById("detailAlerts").textContent, /<img src=x/);
  assert.equal(w.document.querySelectorAll("#detailAlerts img").length, 0, "imported text must never become HTML");
  assert.equal(w.__pwned, undefined);
  w.document.getElementById("deleteOne").click();
  await until(async () => (await idbGetAll(idb, "sessions")).every((s) => s.id !== "sess-5"));
});

test("analytics page draws four charts from saved sessions and shows an empty state otherwise", { skip }, async () => {
  const idb = new IDBFactory();
  const charts = [];
  const withChart = (w) => { w.Chart = class { constructor(el, cfg) { charts.push(cfg); } destroy() {} }; w.Chart.defaults = { font: {} }; };
  let w = await loadPage("analytics", "analytics-page", idb, withChart);
  await until(() => !w.document.getElementById("emptyState").hidden);
  assert.equal(w.document.getElementById("content").hidden, true);
  await idbPut(idb, "sessions", session(1)); await idbPut(idb, "sessions", session(2));
  charts.length = 0;
  w = await loadPage("analytics", "analytics-page", idb, withChart);
  w.document.getElementById("range").value = "0"; w.document.getElementById("range").dispatchEvent(new w.Event("change"));
  await until(() => charts.length >= 4);
  assert.equal(w.document.getElementById("content").hidden, false);
  assert.match(w.document.getElementById("summary").textContent, /Sessions2/);
  const posture = charts.find((c) => c.data.datasets.length === 3);
  assert.deepEqual(Array.from(posture.data.datasets[0].data), [40, 40]); // 2400 s of good posture on each day = 40 min
});

test("settings page validates input, saves valid values and applies the theme", { skip }, async () => {
  const idb = new IDBFactory();
  const w = await loadPage("settings", "settings", idb);
  const doc = w.document;
  assert.equal(doc.getElementById("cooldown_seconds").value, "120");
  assert.equal(doc.getElementById("cooldown_seconds").min, "10");
  doc.getElementById("cooldown_seconds").value = "5"; // below the allowed minimum
  doc.getElementById("settingsForm").dispatchEvent(new w.Event("submit", { cancelable: true }));
  await until(() => doc.querySelector(".toast.error"));
  assert.equal((await idbGetAll(idb, "settings")).length, 0, "invalid values must not be saved");
  doc.getElementById("cooldown_seconds").value = "300";
  doc.getElementById("theme").value = "dark";
  doc.getElementById("posture_sensitivity").value = "strict";
  doc.getElementById("settingsForm").dispatchEvent(new w.Event("submit", { cancelable: true }));
  await until(async () => (await idbGetAll(idb, "settings")).length === 1);
  const saved = (await idbGetAll(idb, "settings"))[0].value;
  assert.equal(saved.cooldown_seconds, 300); assert.equal(saved.posture_sensitivity, "strict");
  assert.equal(doc.documentElement.dataset.theme, "dark");
  // calibration status reflects "not calibrated" and the export/import controls exist
  assert.match(doc.getElementById("calStatus").textContent, /Not calibrated/);
});

test("storage layer: import validates, merges without duplicates, strips device settings; delete-all resets", { skip }, async () => {
  const idb = new IDBFactory();
  const w = new JSDOM("<body></body>", { runScripts: "outside-only", url: "http://localhost/" }).window;
  w.indexedDB = idb; w.structuredClone = structuredClone;
  w.eval(await storageBundle());
  const s = w.__s;
  await s.putSession(session(1));
  const payload = JSON.stringify({ app: "PostureAI", sessions: [session(1), session(2), { id: "junk" }], settings: { cooldown_seconds: 200, camera_device_id: "abc", calibration: null } });
  const r = await s.importText(payload);
  assert.deepEqual([r.added, r.skipped_duplicate, r.skipped_invalid, r.settings_imported], [1, 1, 1, true]);
  const settings = await s.getSettings();
  assert.equal(settings.cooldown_seconds, 200); assert.equal(settings.camera_device_id, null);
  const out = await s.exportPayload();
  assert.equal(out.sessions.length, 2); assert.ok(!("camera_device_id" in out.settings));
  await assert.rejects(() => s.importText("[1,2,3]"));
  await assert.rejects(() => s.putSession({ ...session(3), good_seconds: -1 }));
  await s.deleteAllData();
  assert.equal((await s.listSessions()).length, 0);
  assert.equal((await s.getSettings()).cooldown_seconds, 120);
});

test("dashboard: real monitor loop with a fake camera raises a persistent poor-posture alert and saves the session", { skip, timeout: 40000 }, async () => {
  const idb = new IDBFactory();
  await idbPut(idb, "settings", { key: "main", value: { poor_posture_seconds: 5 } });
  const track = { stop() { this.stopped = true; }, addEventListener() {} };
  const w = await loadPage("dashboard", "dashboard", idb, (win) => {
    win.navigator.mediaDevices = { getUserMedia: async () => ({ getTracks: () => [track], getVideoTracks: () => [track] }) };
    win.HTMLMediaElement.prototype.play = async () => {};
    win.HTMLVideoElement.prototype.play = async () => {};
    for (const [k, v] of [["readyState", 4], ["videoWidth", 640], ["videoHeight", 480]]) Object.defineProperty(win.HTMLVideoElement.prototype, k, { get: () => v });
  });
  const doc = w.document;
  doc.getElementById("startBtn").click();
  await until(() => doc.getElementById("postureValue").textContent === "Poor posture");
  assert.match(doc.getElementById("statusPill").textContent, /Monitoring/);
  assert.equal(doc.getElementById("distanceValue").textContent, "Comfortable");
  assert.match(doc.getElementById("distanceNote").textContent, /Calibrate/);
  assert.match(doc.getElementById("postureIssues").textContent, /shoulders are uneven/);
  await until(() => doc.querySelectorAll("#alertList li").length >= 1, 15000); // persisted for 5 s, so the alert fires once
  assert.match(doc.getElementById("alertList").textContent, /Poor posture for a while/);
  doc.getElementById("breakBtn").click();
  doc.getElementById("stopBtn").click();
  await until(() => !doc.getElementById("summaryCard").hidden);
  assert.equal(track.stopped, true, "the camera track must be stopped");
  assert.equal(doc.getElementById("statusPill").textContent, "Camera off");
  const [saved] = await idbGetAll(idb, "sessions");
  assert.equal(saved.source, "web"); assert.ok(saved.poor_seconds > 3); assert.equal(saved.good_seconds, 0);
  assert.equal(saved.break_count, 1); assert.equal(saved.alert_events[0].type, "poor_posture");
});
