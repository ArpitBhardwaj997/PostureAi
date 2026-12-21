# Architecture

```
            shared/                      one source of truth
   thresholds.json  settings.defaults.json  schemas/*.json  test_vectors.json
        |                     |                                   |
        |   scripts/sync_shared.py  ->  web/js/shared-config.js   |
        v                                                         v
  python_core/  (no UI code)                         web/js/  (no build step)
   camera  detection  posture  distance               camera detector posture-engine distance
   alerts  sessions   storage                         alerts session analytics storage validation
        ^                                                         ^
        |                                                         |
  desktop/ (PySide6 UI + worker thread)              web/*.html + js/pages/* (UI)
        |                                                         |
  JSON files in storage/                             IndexedDB in the browser
  settings.json sessions.json events.json            + JSON export / import
```

## Why two implementations
A phone browser must work with no server, and a desktop app should run in the background, so the logic exists in
Python and in JavaScript. They cannot drift silently: both load the same thresholds and both are tested against the
same `test_vectors.json` (`tests/test_shared_vectors.py` and `tests/web/shared-vectors.test.mjs`).

## Data flow (both apps)
camera frame -> Pose Landmarker + Face Landmarker (local) -> posture engine + distance estimator (smoothing) ->
alert manager (persistence, cooldown) + session tracker -> storage. Frames exist only in memory.

## Key decisions
- **MediaPipe Tasks, VIDEO mode**: tracks between frames, cheaper and steadier than per-image detection.
- **Face bounding box for distance**: lightweight, and honest about being relative until calibrated.
- **JSON storage**: atomic write (temp file, fsync, `os.replace`), a `.bak` of the last good file, corrupted files are
  quarantined as `*.corrupt-<time>`, invalid records are skipped and counted instead of crashing.
- **Alerts**: a condition must hold for N seconds (short gaps up to 3 s are tolerated), then a per-type cooldown applies.
- **No OpenCV.js**: MediaPipe already returns landmarks and the app only draws a few lines, so OpenCV.js (about 8 MB)
  would add weight with no benefit. OpenCV is used on the desktop for camera capture and drawing.
- **FastAPI is optional**: `server/dev_server.py` only serves `web/` on localhost. The web app is plain static files.
- **Vendored libraries**: MediaPipe JS and Chart.js live in `web/vendor/` so the app works offline and never calls a CDN.
