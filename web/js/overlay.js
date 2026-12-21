// Draws the detection overlay on a canvas that sits on top of the video.
const COLORS = { good: "#2bb673", needs_adjustment: "#f0a020", poor: "#ee5a4f", not_detected: "#9aa7b2" };

export function clearOverlay(canvas) {
  canvas.getContext("2d").clearRect(0, 0, canvas.width, canvas.height);
}

export function drawOverlay(canvas, { named, face, label }) {
  const ctx = canvas.getContext("2d"), w = canvas.width, h = canvas.height;
  ctx.clearRect(0, 0, w, h);
  const color = COLORS[label] || "#6aa1ff";
  ctx.lineWidth = Math.max(2, w / 220);
  ctx.strokeStyle = color; ctx.fillStyle = color; ctx.lineCap = "round";
  const ok = (p) => p && p.visibility >= 0.5;
  const xy = (p) => [p.x * w, p.y * h];
  const line = (a, b) => { ctx.beginPath(); ctx.moveTo(...xy(a)); ctx.lineTo(...xy(b)); ctx.stroke(); };

  if (face) {
    ctx.save(); ctx.globalAlpha = 0.7; ctx.setLineDash([6, 5]);
    ctx.strokeRect((face.cx - face.width / 2) * w, (face.cy - face.height / 2) * h, face.width * w, face.height * h);
    ctx.restore();
  }
  if (!named) return;
  const { left_shoulder: ls, right_shoulder: rs, left_ear: le, right_ear: re, left_hip: lh, right_hip: rh } = named;
  if (ok(ls) && ok(rs)) {
    line(ls, rs);
    // plumb line: a vertical reference through the middle of the shoulders
    const mid = { x: (ls.x + rs.x) / 2, y: (ls.y + rs.y) / 2 };
    ctx.save(); ctx.globalAlpha = 0.55; ctx.setLineDash([3, 6]);
    ctx.beginPath(); ctx.moveTo(mid.x * w, mid.y * h); ctx.lineTo(mid.x * w, 0); ctx.stroke(); ctx.restore();
  }
  if (ok(ls) && ok(le)) line(ls, le);
  if (ok(rs) && ok(re)) line(rs, re);
  if (ok(lh) && ok(rh)) { line(lh, rh); if (ok(ls) && ok(rs)) line({ x: (ls.x + rs.x) / 2, y: (ls.y + rs.y) / 2 }, { x: (lh.x + rh.x) / 2, y: (lh.y + rh.y) / 2 }); }
  for (const p of [ls, rs, le, re, lh, rh]) if (ok(p)) { ctx.beginPath(); ctx.arc(...xy(p), Math.max(3, w / 130), 0, Math.PI * 2); ctx.fill(); }
}
