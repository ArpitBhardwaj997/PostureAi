// Camera + detectors + posture/distance engines in one reusable loop (used by the Dashboard and by calibration).
import { openCamera, stopStream } from "./camera.js";
import { loadDetectors } from "./detector.js";
import { toNamed } from "./landmarks.js";
import { PostureEngine } from "./posture-engine.js";
import { DistanceEstimator, faceMeasure } from "./distance.js";
import { drawOverlay, clearOverlay } from "./overlay.js";

const TARGET_FPS = 12;

export class Monitor {
  constructor({ video, canvas, usePose = true, onResult, onError, onState }) {
    Object.assign(this, { video, canvas, usePose, onResult, onError, onState });
    this.running = false; this.stream = null; this.timer = null; this.lastTs = 0; this.wake = null;
    this._tick = this._tick.bind(this);
    this._onVisible = () => { if (this.running && document.visibilityState === "visible") this._wakeLock(); };
  }

  async start(settings) {
    if (this.running) return;
    this.onState?.("starting");
    try {
      this.stream = await openCamera(settings.camera_device_id);
      this.video.srcObject = this.stream;
      this.video.muted = true;
      await this.video.play();
      this.detectors = await loadDetectors({ pose: this.usePose, face: true });
    } catch (err) {
      this._cleanup();
      this.onState?.("idle");
      throw err;
    }
    this.posture = new PostureEngine(settings.posture_sensitivity);
    this.distance = new DistanceEstimator({ calibration: settings.calibration, minCm: settings.distance_min_cm, maxCm: settings.distance_max_cm });
    this.running = true;
    this.stream.getVideoTracks()[0]?.addEventListener("ended", () => { this.onError?.(new Error("The camera was disconnected.")); this.stop(); });
    document.addEventListener("visibilitychange", this._onVisible);
    this._wakeLock();
    this.onState?.("running");
    this._tick();
  }

  stop() {
    const wasRunning = this.running;
    this.running = false;
    clearTimeout(this.timer);
    document.removeEventListener("visibilitychange", this._onVisible);
    this._cleanup();
    if (wasRunning || this.stream === null) this.onState?.("idle");
  }

  _cleanup() {
    stopStream(this.stream);
    this.stream = null;
    this.video.srcObject = null;
    clearOverlay(this.canvas);
    this.wake?.release?.().catch(() => {});
    this.wake = null;
  }

  _wakeLock() {
    navigator.wakeLock?.request("screen").then((l) => { this.wake = l; }).catch(() => {});
  }

  _tick() {
    if (!this.running) return;
    const t0 = performance.now();
    try { this._process(); } catch (err) { console.error(err); this.onError?.(err); }
    this.timer = setTimeout(this._tick, Math.max(0, 1000 / TARGET_FPS - (performance.now() - t0)));
  }

  _process() {
    const v = this.video;
    if (v.readyState < 2 || !v.videoWidth) return;
    if (this.canvas.width !== v.videoWidth || this.canvas.height !== v.videoHeight) {
      this.canvas.width = v.videoWidth; this.canvas.height = v.videoHeight;
    }
    let ts = performance.now();
    if (ts <= this.lastTs) ts = this.lastTs + 1;
    this.lastTs = ts;
    const aspect = v.videoWidth / v.videoHeight;

    let named = null;
    if (this.detectors.pose) {
      const landmarks = this.detectors.pose.detectForVideo(v, ts).landmarks?.[0];
      if (landmarks) named = toNamed(landmarks);
    }
    const faceLandmarks = this.detectors.face.detectForVideo(v, ts).faceLandmarks?.[0];
    const face = faceLandmarks ? faceMeasure(faceLandmarks) : null;

    const posture = this.usePose ? this.posture.update(named, aspect) : null;
    const distance = this.distance.update(face);
    drawOverlay(this.canvas, { named, face, label: posture?.label });
    this.onResult?.({ time: Date.now() / 1000, posture, distance, face, named, aspect });
  }
}
