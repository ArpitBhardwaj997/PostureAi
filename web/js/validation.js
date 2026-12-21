// Same rules as python_core/storage/validators.py (JSON-schema subset) plus safe import parsing.
import { SCHEMAS, SETTINGS_DEFAULTS, THRESHOLDS } from "./shared-config.js";

export const MAX_IMPORT_BYTES = 20 * 1024 * 1024;
export const MAX_SESSIONS = 10000;
const isObject = (v) => v !== null && typeof v === "object" && !Array.isArray(v);

function isType(v, t) {
  switch (t) {
    case "null": return v === null;
    case "boolean": return typeof v === "boolean";
    case "integer": return Number.isInteger(v);
    case "number": return typeof v === "number" && Number.isFinite(v);
    case "string": return typeof v === "string";
    case "object": return isObject(v);
    case "array": return Array.isArray(v);
    default: return true;
  }
}

export function validate(value, schema, path = "$") {
  let kinds = schema.type;
  if (kinds !== undefined) {
    kinds = Array.isArray(kinds) ? kinds : [kinds];
    if (!kinds.some((k) => isType(value, k))) return [`${path}: expected ${kinds.join("/")}`];
  }
  const errors = [];
  if (schema.enum && !schema.enum.includes(value)) errors.push(`${path}: must be one of ${schema.enum}`);
  if (isType(value, "number")) {
    if (schema.minimum !== undefined && value < schema.minimum) errors.push(`${path}: below minimum ${schema.minimum}`);
    if (schema.maximum !== undefined && value > schema.maximum) errors.push(`${path}: above maximum ${schema.maximum}`);
  }
  if (typeof value === "string") {
    if (schema.minLength !== undefined && value.length < schema.minLength) errors.push(`${path}: too short`);
    if (schema.maxLength !== undefined && value.length > schema.maxLength) errors.push(`${path}: too long`);
  }
  if (isObject(value)) {
    for (const key of schema.required || []) if (!(key in value)) errors.push(`${path}.${key}: required`);
    for (const [key, sub] of Object.entries(schema.properties || {})) if (key in value) errors.push(...validate(value[key], sub, `${path}.${key}`));
  }
  if (Array.isArray(value) && schema.items) value.forEach((item, i) => errors.push(...validate(item, schema.items, `${path}[${i}]`)));
  return errors;
}

export function validateSession(record) {
  const errors = validate(record, SCHEMAS.session);
  if (!errors.length) {
    if (Number.isNaN(Date.parse(record.started_at)) || (record.ended_at && Number.isNaN(Date.parse(record.ended_at))))
      errors.push("$: started_at / ended_at is not a valid ISO date");
  }
  return errors;
}

/** Keep only known, valid settings. partial=true keeps only valid keys that were present (used on import). */
export function sanitizeSettings(raw, partial = false) {
  raw = isObject(raw) ? raw : {};
  const props = SCHEMAS.settings.properties, out = {};
  for (const [key, def] of Object.entries(SETTINGS_DEFAULTS)) {
    if (key in raw && validate(raw[key], props[key]).length === 0) out[key] = raw[key];
    else if (!partial) out[key] = def !== null && typeof def === "object" ? structuredClone(def) : def;
  }
  if ((out.distance_min_cm ?? 0) >= (out.distance_max_cm ?? 1e9)) {
    out.distance_min_cm = SETTINGS_DEFAULTS.distance_min_cm; out.distance_max_cm = SETTINGS_DEFAULTS.distance_max_cm;
  }
  return out;
}

export const stripDeviceSpecific = (settings) =>
  Object.fromEntries(Object.entries(settings).filter(([k]) => !THRESHOLDS.device_specific_settings.includes(k)));

/** Parse the text of an exported file. Throws a readable Error for anything that is not a valid export. */
export function parseImport(text) {
  if (typeof text !== "string" || text.length > MAX_IMPORT_BYTES) throw new Error("File is too large (limit 20 MB).");
  let data;
  try { data = JSON.parse(text); } catch { throw new Error("This file is not valid JSON."); }
  if (!isObject(data) || !Array.isArray(data.sessions)) throw new Error("This is not a PostureAI export (no 'sessions' list).");
  if (data.sessions.length > MAX_SESSIONS) throw new Error("Too many sessions in one file.");
  const sessions = [];
  let skipped = 0;
  for (const s of data.sessions) (validateSession(s).length === 0 ? sessions.push(s) : skipped++);
  const settings = isObject(data.settings) ? stripDeviceSpecific(sanitizeSettings(data.settings, true)) : null;
  return { sessions, skipped, settings };
}
