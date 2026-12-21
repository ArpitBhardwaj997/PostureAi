// Shared page shell: navigation, theme, toasts and small helpers used by every page.
import { getSettings, usingMemoryFallback, importText } from "./storage.js";
import { MAX_IMPORT_BYTES } from "./validation.js";

export const POSTURE_TEXT = { good: "Good posture", needs_adjustment: "Needs adjustment", poor: "Poor posture", not_detected: "Not detected" };
export const DISTANCE_TEXT = { too_close: "Too close", comfortable: "Comfortable", too_far: "Too far", unable: "Unable to estimate" };
export const ISSUE_TEXT = {
  shoulder_tilt: "Your shoulders are uneven.",
  neck_inclination: "Your head is leaning to one side.",
  head_drop: "Your head is sinking toward your shoulders.",
  torso_inclination: "Your upper body is leaning.",
};
const NAV = [["index", "Home"], ["dashboard", "Dashboard"], ["analytics", "Analytics"], ["history", "History"], ["settings", "Settings"]];

/** Create a DOM element. Text is always inserted as text, never as HTML (imported data is untrusted). */
export function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") el.className = v;
    else if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const c of children.flat()) if (c !== null && c !== undefined && c !== false) el.append(c.nodeType ? c : document.createTextNode(String(c)));
  return el;
}

export function applyTheme(pref) {
  const dark = pref === "dark" || (pref === "system" && matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  try { localStorage.setItem("postureai-theme", pref); } catch { /* theme only; ignore */ }
}

export async function initShell(active) {
  const settings = await getSettings();
  applyTheme(settings.theme);
  const mark = document.createElement("span");
  mark.className = "mark";
  mark.innerHTML = '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><circle cx="12" cy="5" r="3" fill="currentColor"/><path d="M12 9v13" stroke="currentColor" stroke-width="2" stroke-dasharray="2 2.5" fill="none"/><path d="M6 12h12" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';
  document.body.prepend(h("header", { class: "topbar" },
    h("a", { class: "brand", href: "index.html" }, mark, "PostureAI"),
    h("nav", { class: "nav", "aria-label": "Main" },
      NAV.map(([page, label]) => h("a", { href: `${page}.html`, class: page === active ? "active" : null, "aria-current": page === active ? "page" : null }, label)))));
  document.body.append(h("footer", { class: "footer" },
    "Everything runs on your device. Camera images are never uploaded or saved. PostureAI is a self-awareness aid, not a medical device."));
  document.body.append(h("div", { class: "toasts", id: "toasts", "aria-live": "polite" }));
  if (usingMemoryFallback) toast("Browser storage is unavailable, so sessions will not be saved after you close this tab.", "error", 9000);
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", async () => {
    const s = await getSettings(); if (s.theme === "system") applyTheme("system");
  });
  return settings;
}

export function toast(message, kind = "info", ms = 4500) {
  const box = document.getElementById("toasts");
  if (!box) return;
  const el = h("div", { class: `toast ${kind}`, role: kind === "error" ? "alert" : "status" }, message);
  box.append(el);
  setTimeout(() => el.remove(), ms);
}

export function formatDuration(sec) {
  sec = Math.max(0, Math.round(sec));
  const hh = Math.floor(sec / 3600), mm = Math.floor((sec % 3600) / 60), ss = sec % 60;
  if (hh) return `${hh} h ${String(mm).padStart(2, "0")} min`;
  if (mm) return `${mm} min ${String(ss).padStart(2, "0")} s`;
  return `${ss} s`;
}
export const formatClock = (sec) => {
  sec = Math.max(0, Math.floor(sec));
  const p = (n) => String(n).padStart(2, "0");
  return `${p(Math.floor(sec / 3600))}:${p(Math.floor((sec % 3600) / 60))}:${p(sec % 60)}`;
};

export function downloadJson(filename, obj) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(obj, null, 2)], { type: "application/json" }));
  const a = h("a", { href: url, download: filename });
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

let audio = null;
export function beep() {
  try {
    audio ??= new (window.AudioContext || window.webkitAudioContext)();
    if (audio.state === "suspended") audio.resume();
    const osc = audio.createOscillator(), gain = audio.createGain();
    osc.type = "sine"; osc.frequency.value = 880;
    gain.gain.setValueAtTime(0.0001, audio.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.25, audio.currentTime + 0.02);
    gain.gain.exponentialRampToValueAtTime(0.0001, audio.currentTime + 0.4);
    osc.connect(gain).connect(audio.destination);
    osc.start(); osc.stop(audio.currentTime + 0.42);
  } catch { /* sound is optional */ }
}

export async function askNotificationPermission() {
  if (!("Notification" in window) || Notification.permission !== "default") return;
  try { await Notification.requestPermission(); } catch { /* optional */ }
}
export function notifyUser(title, body) {
  if ("Notification" in window && Notification.permission === "granted") {
    try { new Notification(title, { body, silent: true }); } catch { /* some mobile browsers only allow service-worker notifications */ }
  }
}

/** Import an exported JSON file chosen by the user and report the result. Returns the summary or null. */
export async function importFromFile(file) {
  if (!file) return null;
  if (file.size > MAX_IMPORT_BYTES) { toast("That file is larger than 20 MB, so it was not imported.", "error"); return null; }
  try {
    const r = await importText(await file.text());
    const parts = [`${r.added} session${r.added === 1 ? "" : "s"} imported`];
    if (r.skipped_duplicate) parts.push(`${r.skipped_duplicate} already existed`);
    if (r.skipped_invalid) parts.push(`${r.skipped_invalid} invalid skipped`);
    if (r.settings_imported) parts.push("settings updated");
    toast(`${parts.join(", ")}.`, r.added || r.settings_imported ? "success" : "warn");
    return r;
  } catch (err) { toast(err.message, "error"); return null; }
}
