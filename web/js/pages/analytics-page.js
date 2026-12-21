import { initShell, formatDuration, h } from "../app.js";
import { listSessions } from "../storage.js";
import { dailyTotals, summarize, compareSessions } from "../analytics.js";
import { drawChart, gridScale } from "../charts.js";

const $ = (id) => document.getElementById(id);
const minutes = (s) => Math.round((s / 60) * 10) / 10;
let sessions = [];

function inRange(days) {
  if (!days) return sessions;
  const cutoff = Date.now() - days * 86400000;
  return sessions.filter((s) => new Date(s.started_at).getTime() >= cutoff);
}

function card(label, value, note = "") {
  return h("div", { class: "stat" }, h("div", { class: "label" }, label), h("div", { class: "value num" }, value), note && h("div", { class: "hint" }, note));
}

function render() {
  const data = inRange(Number($("range").value));
  $("emptyState").hidden = data.length > 0;
  $("content").hidden = data.length === 0;
  if (!data.length) return;

  const total = summarize(data);
  $("summary").replaceChildren(
    card("Sessions", total.sessions),
    card("Monitored time", formatDuration(total.monitored_seconds)),
    card("Good-posture share", total.posture_indicator === null ? "n/a" : `${total.posture_indicator}%`, total.posture_indicator === null ? "Not enough detected time yet" : "of detected time"),
    card("Distance warnings", total.distance_warnings),
    card("Breaks taken", total.breaks),
  );

  const days = dailyTotals(data), labels = days.map((d) => d.date);
  drawChart("chartPosture", (c) => ({
    type: "bar",
    data: { labels, datasets: [
      { label: "Good", data: days.map((d) => minutes(d.good_seconds)), backgroundColor: c.good, stack: "t" },
      { label: "Needs adjustment", data: days.map((d) => minutes(d.needs_adjustment_seconds)), backgroundColor: c.warn, stack: "t" },
      { label: "Poor", data: days.map((d) => minutes(d.poor_seconds)), backgroundColor: c.bad, stack: "t" },
    ] },
    options: { scales: { x: { stacked: true, ...gridScale(c) }, y: { stacked: true, beginAtZero: true, title: { display: true, text: "minutes" }, ...gridScale(c) } } },
  }));
  drawChart("chartTime", (c) => ({
    type: "bar",
    data: { labels, datasets: [{ label: "Monitored minutes", data: days.map((d) => minutes(d.monitored_seconds)), backgroundColor: c.accent }] },
    options: { plugins: { legend: { display: false } }, scales: { x: gridScale(c), y: { beginAtZero: true, title: { display: true, text: "minutes" }, ...gridScale(c) } } },
  }));
  drawChart("chartDistance", (c) => ({
    type: "line",
    data: { labels, datasets: [{ label: "Distance warnings", data: days.map((d) => d.distance_warnings), borderColor: c.warn, backgroundColor: c.warn, tension: 0.25 }] },
    options: { plugins: { legend: { display: false } }, scales: { x: gridScale(c), y: { beginAtZero: true, ticks: { precision: 0 }, ...gridScale(c) } } },
  }));
  const recent = compareSessions(data, 10);
  drawChart("chartSessions", (c) => ({
    type: "bar",
    data: { labels: recent.map((s) => new Date(s.started_at).toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" })),
      datasets: [{ label: "Good-posture share (%)", data: recent.map((s) => s.posture_indicator), backgroundColor: c.accent }] },
    options: { plugins: { legend: { display: false } }, scales: { x: gridScale(c), y: { min: 0, max: 100, title: { display: true, text: "% of detected time" }, ...gridScale(c) } } },
  }));
}

(async () => {
  await initShell("analytics");
  sessions = await listSessions();
  $("range").addEventListener("change", render);
  render();
})();
