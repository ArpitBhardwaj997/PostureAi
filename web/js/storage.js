// Local persistence with IndexedDB. Everything stays in this browser; nothing is uploaded.
// If IndexedDB is unavailable (some private modes) an in-memory fallback keeps the app usable.
import { sanitizeSettings, validateSession, parseImport, stripDeviceSpecific } from "./validation.js";
import { SETTINGS_DEFAULTS } from "./shared-config.js";

const DB_NAME = "postureai", DB_VERSION = 1;
export let usingMemoryFallback = false;
let skipped = 0;
let dbPromise = null;
const memory = { settings: null, sessions: new Map() };

function openDb() {
  if (!dbPromise) {
    dbPromise = new Promise((resolve) => {
      if (!("indexedDB" in globalThis)) { usingMemoryFallback = true; return resolve(null); }
      let req;
      try { req = indexedDB.open(DB_NAME, DB_VERSION); } catch { usingMemoryFallback = true; return resolve(null); }
      req.onupgradeneeded = () => {
        const db = req.result;
        db.createObjectStore("settings", { keyPath: "key" });
        db.createObjectStore("sessions", { keyPath: "id" }).createIndex("started_at", "started_at");
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => { usingMemoryFallback = true; resolve(null); };
    });
  }
  return dbPromise;
}

async function run(store, mode, fn) {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(store, mode);
    const req = fn(tx.objectStore(store));
    tx.oncomplete = () => resolve(req ? req.result : undefined);
    tx.onerror = tx.onabort = () => reject(tx.error);
  });
}

// ---- settings ---------------------------------------------------------------------
export async function getSettings() {
  const db = await openDb();
  const row = db ? await run("settings", "readonly", (s) => s.get("main")) : memory.settings;
  return sanitizeSettings(row ? row.value : null);
}

export async function saveSettings(settings) {
  const clean = sanitizeSettings(settings);
  const db = await openDb();
  if (db) await run("settings", "readwrite", (s) => s.put({ key: "main", value: clean }));
  else memory.settings = { key: "main", value: clean };
  return clean;
}

// ---- sessions ---------------------------------------------------------------------
/** All valid sessions, oldest first. Corrupted records are skipped (see getSkippedCount). */
export async function listSessions() {
  const db = await openDb();
  const raw = db ? await run("sessions", "readonly", (s) => s.getAll()) : [...memory.sessions.values()];
  const valid = raw.filter((r) => validateSession(r).length === 0);
  skipped = raw.length - valid.length;
  return valid.sort((a, b) => (a.started_at < b.started_at ? -1 : 1));
}
export const getSkippedCount = () => skipped;

export async function putSessions(records) {
  for (const r of records) {
    const errors = validateSession(r);
    if (errors.length) throw new Error(`Invalid session: ${errors.slice(0, 3).join("; ")}`);
  }
  const db = await openDb();
  if (!db) { records.forEach((r) => memory.sessions.set(r.id, r)); return; }
  await run("sessions", "readwrite", (s) => { let last; for (const r of records) last = s.put(r); return last; });
}
export const putSession = (record) => putSessions([record]);

export async function deleteSession(id) {
  const db = await openDb();
  if (db) await run("sessions", "readwrite", (s) => s.delete(id)); else memory.sessions.delete(id);
}

export async function deleteAllData() {
  const db = await openDb();
  if (db) {
    await run("sessions", "readwrite", (s) => s.clear());
    await run("settings", "readwrite", (s) => s.clear());
  } else { memory.sessions.clear(); memory.settings = null; }
}

// ---- export / import ----------------------------------------------------------------
export async function exportPayload(sessions = null) {
  return {
    app: "PostureAI", schema_version: 1, exported_at: new Date().toISOString(),
    settings: stripDeviceSpecific(await getSettings()),
    sessions: sessions ?? (await listSessions()),
  };
}

/** Validate and merge an exported file. Duplicate ids are skipped, invalid records ignored. */
export async function importText(text) {
  const parsed = parseImport(text);
  const existing = new Set((await listSessions()).map((s) => s.id));
  const fresh = parsed.sessions.filter((s) => !existing.has(s.id));
  if (fresh.length) await putSessions(fresh);
  let settingsImported = false;
  if (parsed.settings && Object.keys(parsed.settings).length) {
    await saveSettings({ ...(await getSettings()), ...parsed.settings });
    settingsImported = true;
  }
  return { added: fresh.length, skipped_invalid: parsed.skipped, skipped_duplicate: parsed.sessions.length - fresh.length, settings_imported: settingsImported };
}

export { SETTINGS_DEFAULTS };
