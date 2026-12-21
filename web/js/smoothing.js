// Same behaviour as python_core/posture/smoothing.py

export class EmaSmoother {
  constructor(alpha) { this.alpha = alpha; this.value = null; }
  update(x) {
    if (x === null || x === undefined || Number.isNaN(x)) { this.value = null; return null; }
    this.value = this.value === null ? x : this.alpha * x + (1 - this.alpha) * this.value;
    return this.value;
  }
  reset() { this.value = null; }
}

export class LabelSmoother {
  constructor(window, minFraction) {
    this.window = window; this.minFraction = minFraction; this.buf = []; this.stable = null;
  }
  update(label) {
    this.buf.push(label);
    if (this.buf.length > this.window) this.buf.shift();
    const counts = new Map();
    for (const item of this.buf) counts.set(item, (counts.get(item) || 0) + 1);
    let best = null, bestCount = 0;
    for (const [item, count] of counts) if (count > bestCount) { best = item; bestCount = count; }
    if (best !== null && bestCount / this.buf.length >= this.minFraction) this.stable = best;
    else if (this.stable === null) this.stable = label;
    return this.stable;
  }
  reset() { this.buf = []; this.stable = null; }
}
