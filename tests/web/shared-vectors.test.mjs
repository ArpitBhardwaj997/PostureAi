// JavaScript side of the cross-language check: runs the SAME vectors as tests/test_shared_vectors.py
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { classifyPosture } from "../../web/js/posture-engine.js";
import { classifyDistance, faceMeasure } from "../../web/js/distance.js";

const vectors = JSON.parse(readFileSync(new URL("../../shared/specifications/test_vectors.json", import.meta.url)));
const SCALE = { relaxed: 1.25, normal: 1.0, strict: 0.8 };
const near = (a, b, tol) => assert.ok(Math.abs(a - b) <= tol, `${a} is not within ${tol} of ${b}`);

for (const c of vectors.posture) {
  test(`posture: ${c.name}`, () => {
    const res = classifyPosture(c.landmarks, c.aspect, SCALE[c.sensitivity]);
    assert.equal(res.label, c.expected.label);
    assert.deepEqual(res.issues, c.expected.issues);
    if (c.expected.metrics === null) assert.equal(res.metrics, null);
    else for (const [k, v] of Object.entries(c.expected.metrics)) {
      if (v === null) assert.equal(res.metrics[k], null);
      else near(res.metrics[k], v, 1e-3);
    }
  });
}
for (const c of vectors.distance) {
  test(`distance: ${c.name}`, () => {
    const res = classifyDistance(c.face, c.calibration);
    assert.equal(res.status, c.expected.status);
    if (c.expected.distance_cm === null) assert.equal(res.distance_cm, null);
    else near(res.distance_cm, c.expected.distance_cm, 1e-2);
  });
}
for (const c of vectors.face_measure) {
  test(`face measure: ${c.name}`, () => {
    const m = faceMeasure(c.points);
    assert.equal(m.clipped, c.expected.clipped);
    near(m.width, c.expected.width, 1e-3);
  });
}
