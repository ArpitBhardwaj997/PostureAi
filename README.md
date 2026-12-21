# PostureAI: AI posture and screen-distance monitor

Uses your webcam to watch your sitting posture and how close you are to the screen, then reminds you when a bad habit
lasts too long. **Everything runs on your device. Camera frames are never uploaded or saved.**

Two apps, one set of rules:

| App | Stack | Best for |
|---|---|---|
| **Web** (`web/`) | HTML, CSS, JavaScript, MediaPipe Tasks Vision, Chart.js, IndexedDB | phones, laptops, no install |
| **Desktop** (`desktop/`) | Python, OpenCV, MediaPipe, PySide6, JSON files | background monitoring, desktop notifications |

PostureAI is a self-awareness aid, not a medical device. Read [docs/thresholds-and-limitations.md](docs/thresholds-and-limitations.md).

## Quick start

Use Python 3.10 to 3.12 (MediaPipe's supported range).

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python scripts/download_models.py        # one time, about 14 MB, then it works offline
```

**Desktop app**
```bash
python desktop/main.py
```

**Web app** (any browser; localhost counts as a secure page, so the camera works)
```bash
python server/dev_server.py              # then open http://localhost:8000
```
To use it on a phone, host `web/` on any static HTTPS host. See [docs/deployment.md](docs/deployment.md).

## Using it
1. Face the camera so both shoulders and both ears are visible.
2. Optional: Settings > Distance calibration (sit comfortably, enter your real distance in cm). This enables centimetre estimates.
3. Dashboard > Start monitoring. Stop turns the camera off.
4. History and Analytics fill up as you save sessions. Settings has alerts, break interval, theme, export, import and delete.

## Tests
```bash
python -m pytest                          # Python logic, storage, recovery, server, desktop UI (headless)
npm install && npm test                   # JavaScript logic, shared vectors, web pages in jsdom
```
The Python and JavaScript engines are both checked against `shared/specifications/test_vectors.json`, so they stay equivalent.
The desktop UI test needs PySide6 and is skipped if it is not installed. The web page tests need `npm install` (dev tools only).

What the tests cannot do is judge real camera images. Use [docs/manual-test-checklist.md](docs/manual-test-checklist.md).

## Project map: what each file is for

| Path | Purpose |
|---|---|
| `shared/constants/thresholds.json` | All posture, distance, smoothing, session numbers (both apps read this) |
| `shared/constants/settings.defaults.json` | Default user settings |
| `shared/schemas/*.json` | Rules that validate sessions, events, settings and imported files |
| `shared/specifications/` | Plain-language rules (`*.md`) and `test_vectors.json` (cross-language test cases) |
| `scripts/download_models.py` | Downloads the two MediaPipe model files into `models/` and `web/models/` |
| `scripts/sync_shared.py` | Regenerates `web/js/shared-config.js` from `shared/` (run it after editing `shared/`) |
| `scripts/make_test_vectors.py` | Regenerates the test vectors and refuses to if the engine disagrees with the intended result |
| `python_core/camera/` | Webcam capture (OpenCV) |
| `python_core/detection/` | MediaPipe Pose and Face wrappers, landmark helpers |
| `python_core/posture/` | Geometry, posture engine (metrics to label), temporal smoothing |
| `python_core/distance/` | Face-size distance estimate, calibration |
| `python_core/alerts/` | Persistence and cooldown alert logic, notification/sound hook |
| `python_core/sessions/` | Session tracker and analytics definitions |
| `python_core/storage/` | Atomic JSON store with backup and recovery, validators, repository |
| `desktop/main.py` | Desktop entry point |
| `desktop/worker.py` | Background thread: camera, detection, analysis, alerts, session |
| `desktop/windows/` | Dashboard, Analytics, History, Settings pages and the main window |
| `desktop/components/` | Video view, status card, bar chart, calibration dialog, file dialogs |
| `desktop/themes.py` | Light and dark stylesheets |
| `server/dev_server.py` | Optional localhost-only FastAPI server that serves `web/` |
| `web/index.html` | Home: intro, features, privacy |
| `web/dashboard.html` + `js/pages/dashboard.js` | Live camera, status, timer, alerts, controls |
| `web/analytics.html` + `js/pages/analytics-page.js` | Chart.js charts |
| `web/history.html` + `js/pages/history.js` | Session list, date filter, details, export, import |
| `web/settings.html` + `js/pages/settings.js` | Camera, alerts, calibration, theme, data |
| `web/js/monitor.js` | Camera + detectors + engines in one loop |
| `web/js/detector.js`, `camera.js`, `overlay.js` | MediaPipe loading, getUserMedia, drawing |
| `web/js/posture-engine.js`, `distance.js`, `smoothing.js` | Same rules as the Python engine |
| `web/js/alerts.js`, `session.js`, `analytics.js` | Same logic as the Python versions |
| `web/js/storage.js`, `validation.js` | IndexedDB persistence, validation of imports |
| `web/js/shared-config.js` | Generated from `shared/`. Do not edit by hand |
| `web/vendor/` | Local copies of MediaPipe Tasks Vision 0.10.35 and Chart.js 4.5.1 |
| `docs/` | Architecture, limitations, deployment, manual test checklist |
| `tests/` | Python tests (`test_*.py`) and JavaScript tests (`tests/web/*.test.mjs`) |

## Privacy
- Frames are analysed in memory and discarded. No image or video is stored or sent anywhere.
- Only per-session numbers (seconds per posture state, warnings, breaks, alert times) are stored locally.
- The camera is on only while monitoring, with a visible status badge and a Stop button.
- Imported JSON files are validated and size-limited; imported text is never rendered as HTML.
- The optional dev server listens on 127.0.0.1 only.
