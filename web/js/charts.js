// Chart.js helpers (Chart.js is loaded as a global from vendor/chart.umd.min.js).
const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
export const palette = () => ({ good: css("--good"), warn: css("--warn"), bad: css("--bad"), accent: css("--accent"), muted: css("--muted"), grid: css("--border") });
const instances = new Map();

export function drawChart(canvasId, build) {
  if (!globalThis.Chart) throw new Error("The chart library did not load.");
  const c = palette();
  Chart.defaults.color = c.muted;
  Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
  instances.get(canvasId)?.destroy();
  const config = build(c);
  config.options = { responsive: true, maintainAspectRatio: false, ...config.options };
  instances.set(canvasId, new Chart(document.getElementById(canvasId), config));
}
export const gridScale = (c, extra = {}) => ({ grid: { color: c.grid }, border: { color: c.grid }, ...extra });
