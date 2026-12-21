// Loads MediaPipe Tasks Vision (local copy in /vendor) and the two model files in /models.
// Everything runs in the browser through WebAssembly/WebGL. No frame ever leaves the page.
import { FilesetResolver, PoseLandmarker, FaceLandmarker } from "../vendor/tasks-vision/vision_bundle.mjs";

const WASM_PATH = new URL("../vendor/tasks-vision/wasm", import.meta.url).href;
let fileset = null;
const cache = {};

async function create(Cls, modelFile, options) {
  fileset ??= await FilesetResolver.forVisionTasks(WASM_PATH);
  const modelAssetPath = new URL(`../models/${modelFile}`, import.meta.url).href;
  let lastError;
  for (const delegate of ["GPU", "CPU"]) {
    try {
      return await Cls.createFromOptions(fileset, { baseOptions: { modelAssetPath, delegate }, runningMode: "VIDEO", ...options });
    } catch (err) { lastError = err; }
  }
  throw new Error(`Could not load ${modelFile}. Run "python scripts/download_models.py" (or copy the file into web/models/). Details: ${lastError?.message ?? lastError}`);
}

export async function loadDetectors({ pose = true, face = true } = {}) {
  const out = {};
  if (pose) out.pose = cache.pose ??= await create(PoseLandmarker, "pose_landmarker_lite.task",
    { numPoses: 1, minPoseDetectionConfidence: 0.5, minPosePresenceConfidence: 0.5, minTrackingConfidence: 0.5 });
  if (face) out.face = cache.face ??= await create(FaceLandmarker, "face_landmarker.task",
    { numFaces: 1, minFaceDetectionConfidence: 0.5, minFacePresenceConfidence: 0.5, minTrackingConfidence: 0.5 });
  return out;
}
