import { initShell, toast, downloadJson, importFromFile, formatDuration, h } from "../app.js";
import { listSessions, getSkippedCount, exportPayload, deleteSession } from "../storage.js";
import { localDay, postureIndicator } from "../analytics.js";

const $ = (id) => document.getElementById(id);
const TYPE_TEXT = { poor_posture: "Poor posture", distance: "Too close", break: "Break reminder" };
let all = [], shown = [], selected = null;

async function load() {
  all = await listSessions();
  if (getSkippedCount()) toast(`${getSkippedCount()} unreadable record(s) were skipped.`, "warn");
  applyFilter();
}

function applyFilter() {
  const from = $("fromDate").value, to = $("toDate").value;
  shown = all.filter((s) => { const d = localDay(s.started_at); return (!from || d >= from) && (!to || d <= to); }).reverse();
  if (selected && !shown.some((s) => s.id === selected.id)) selected = null;
  render();
}

function render() {
  $("emptyState").hidden = shown.length > 0;
  $("tableWrap").hidden = shown.length === 0;
  $("exportBtn").disabled = shown.length === 0;
  $("rows").replaceChildren(...shown.map((s) => {
    const pct = postureIndicator(s);
    const tr = h("tr", { tabindex: "0", class: selected?.id === s.id ? "selected" : null },
      h("td", {}, new Date(s.started_at).toLocaleString()), h("td", {}, formatDuration(s.duration_seconds)),
      h("td", {}, pct === null ? "n/a" : `${pct}%`), h("td", {}, formatDuration(s.poor_seconds)),
      h("td", {}, s.distance_warning_count), h("td", {}, s.break_count), h("td", {}, s.source));
    tr.addEventListener("click", () => select(s));
    tr.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); select(s); } });
    return tr;
  }));
  renderDetail();
}

function select(s) { selected = s; render(); }

function renderDetail() {
  $("detail").hidden = !selected;
  if (!selected) return;
  const s = selected, pct = postureIndicator(s);
  const rows = [
    ["Started", new Date(s.started_at).toLocaleString()], ["Ended", s.ended_at ? new Date(s.ended_at).toLocaleString() : "n/a"],
    ["Length", formatDuration(s.duration_seconds)], ["Good-posture share", pct === null ? "Not enough detected time" : `${pct}%`],
    ["Good posture", formatDuration(s.good_seconds)], ["Needs adjustment", formatDuration(s.needs_adjustment_seconds)],
    ["Poor posture", formatDuration(s.poor_seconds)], ["Not detected", formatDuration(s.not_detected_seconds)],
    ["Distance warnings", s.distance_warning_count], ["Breaks taken", s.break_count], ["Recorded by", s.source], ["Session ID", s.id],
  ];
  $("detailBody").replaceChildren(...rows.flatMap(([k, v]) => [h("dt", {}, k), h("dd", {}, v)]));
  $("detailAlerts").replaceChildren(...s.alert_events.map((a) =>
    h("li", { class: a.type }, `${TYPE_TEXT[a.type] ?? a.type}: ${a.message}`, h("time", {}, new Date(a.time).toLocaleTimeString()))));
  $("detailNoAlerts").hidden = s.alert_events.length > 0;
}

const stamp = () => new Date().toISOString().slice(0, 10);
(async () => {
  await initShell("history");
  $("fromDate").addEventListener("change", applyFilter);
  $("toDate").addEventListener("change", applyFilter);
  $("clearFilter").addEventListener("click", () => { $("fromDate").value = ""; $("toDate").value = ""; applyFilter(); });
  $("exportBtn").addEventListener("click", async () => downloadJson(`postureai-sessions-${stamp()}.json`, await exportPayload(shown)));
  $("exportOne").addEventListener("click", async () => selected && downloadJson(`postureai-session-${selected.id.slice(0, 8)}.json`, await exportPayload([selected])));
  $("deleteOne").addEventListener("click", async () => {
    if (!selected || !confirm("Delete this session? This cannot be undone.")) return;
    await deleteSession(selected.id); selected = null; toast("Session deleted.", "success"); await load();
  });
  $("importFile").addEventListener("change", async (e) => { await importFromFile(e.target.files[0]); e.target.value = ""; await load(); });
  await load();
})();
