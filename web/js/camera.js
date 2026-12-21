// Camera access through getUserMedia. Frames are only shown and analysed locally.

function friendly(err) {
  const map = {
    NotAllowedError: "Camera permission was denied. Allow camera access for this site in your browser settings, then try again.",
    SecurityError: "Camera permission was denied. Allow camera access for this site in your browser settings, then try again.",
    NotFoundError: "No camera was found on this device.",
    NotReadableError: "The camera is being used by another app. Close it and try again.",
    OverconstrainedError: "The selected camera is not available.",
  };
  return new Error(map[err.name] || err.message || "Could not open the camera.");
}

export async function openCamera(deviceId = null) {
  if (!navigator.mediaDevices?.getUserMedia)
    throw new Error("This browser cannot access the camera. Use a current Chrome, Edge, Firefox or Safari.");
  if (!window.isSecureContext)
    throw new Error("Camera access needs a secure page. Open this app over HTTPS (or http://localhost).");
  const video = { width: { ideal: 640 }, height: { ideal: 480 }, frameRate: { ideal: 30 } };
  if (deviceId) video.deviceId = { exact: deviceId }; else video.facingMode = "user";
  try {
    return await navigator.mediaDevices.getUserMedia({ video, audio: false });
  } catch (err) {
    if (deviceId && (err.name === "OverconstrainedError" || err.name === "NotFoundError")) return openCamera(null);
    throw friendly(err);
  }
}

export function stopStream(stream) {
  if (stream) stream.getTracks().forEach((t) => t.stop());
}

/** Device labels are only available after the user has granted camera permission once. */
export async function listCameras() {
  const devices = await navigator.mediaDevices.enumerateDevices();
  return devices.filter((d) => d.kind === "videoinput").map((d, i) => ({ id: d.deviceId, label: d.label || `Camera ${i + 1}` }));
}
