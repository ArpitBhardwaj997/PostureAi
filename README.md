# PostureAI – AI-Powered Posture & Screen-Distance Monitor

**Build better sitting habits with real-time AI posture monitoring.**

PostureAI is a privacy-focused application that uses computer vision to monitor sitting posture and screen distance through your webcam. It provides real-time feedback, posture alerts, break reminders and session analytics to help users become more aware of their daily working habits.

**Privacy first:** Camera frames are processed locally on your device. No video or images are uploaded or saved.

[GitHub Repository](https://github.com/ArpitBhardwaj997/PostureAi) · [Report an Issue](https://github.com/ArpitBhardwaj997/PostureAi/issues)

---

## Overview

PostureAI provides two applications powered by a shared posture-analysis engine.

| Application | Technologies | Purpose |
|---|---|---|
| Web Application | HTML, CSS, JavaScript, MediaPipe, Chart.js, IndexedDB | Browser-based monitoring without installation |
| Desktop Application | Python, OpenCV, MediaPipe, PySide6, JSON | Background monitoring and desktop notifications |

## Features

### AI Posture Monitoring
- Real-time body pose detection using MediaPipe.
- Shoulder alignment analysis.
- Head-forward posture awareness.
- Upper-body inclination monitoring.
- Temporal smoothing to reduce unnecessary alerts.

### Screen-Distance Monitoring
- Webcam-based face-size analysis.
- Too-close, comfortable and too-far classifications.
- Optional distance calibration.
- Approximate centimetre estimation after calibration.

### Personal Monitoring
- Real-time posture feedback.
- Configurable posture alerts.
- Break reminders.
- Monitoring session tracking.
- Session history and analytics.
- Light and dark themes.

### Privacy & Data Management
- On-device camera processing.
- No camera-frame uploads.
- Local browser storage using IndexedDB.
- Desktop storage using JSON files.
- Data export, import and deletion.
- No remote database required.

---

## How It Works

1. **Set up your camera:** Position your webcam so both ears and shoulders are visible.
2. **Calibrate distance (optional):** Enter your actual screen distance to enable approximate centimetre estimates.
3. **Start monitoring:** Open the dashboard and enable your camera.
4. **Receive feedback:** Get posture and screen-distance alerts.
5. **Review progress:** Explore your session history and analytics.

---

## Technology Stack

| Area | Technologies |
|---|---|
| Frontend | HTML5, CSS3, JavaScript |
| Computer Vision | MediaPipe Tasks Vision |
| Charts | Chart.js |
| Web Storage | IndexedDB |
| Desktop Interface | PySide6 |
| Image Processing | OpenCV, NumPy |
| Backend / Local Development | Python, FastAPI |
| Desktop Storage | JSON |
| Testing | Pytest, Node.js, jsdom |

---

## Project Architecture

```text
PostureAI/
│
├── desktop/
│   ├── main.py
│   ├── worker.py
│   ├── windows/
│   └── components/
│
├── web/
│   ├── index.html
│   ├── dashboard.html
│   ├── analytics.html
│   ├── history.html
│   ├── settings.html
│   ├── css/
│   ├── js/
│   ├── models/
│   └── vendor/
│
├── python_core/
│   ├── camera/
│   ├── detection/
│   ├── posture/
│   ├── distance/
│   ├── alerts/
│   ├── sessions/
│   └── storage/
│
├── shared/
│   ├── constants/
│   ├── schemas/
│   └── specifications/
│
├── server/
├── scripts/
├── tests/
├── docs/
│
├── requirements.txt
├── package.json
└── README.md
```

The web and desktop applications share common posture-analysis rules and test vectors to maintain consistent behaviour across both implementations.

---

## Installation & Setup

### Requirements

- Python 3.10–3.12
- Node.js and npm (for JavaScript tests)
- Webcam
- Windows, macOS or Linux

### 1. Clone the repository

```bash
git clone https://github.com/ArpitBhardwaj997/PostureAi.git
cd PostureAi
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

**Windows PowerShell**
```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**
```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Download MediaPipe models

```bash
python scripts/download_models.py
```

This downloads the required model files. After downloading, local inference can work offline.

### 5. Run the Desktop Application

```bash
python desktop/main.py
```

### 6. Run the Web Application

```bash
python server/dev_server.py
```

Open:

```text
http://localhost:8000
```

The local development server is optional. The web application can also be hosted as static files over HTTPS.

---

## Web Deployment

The `web/` directory contains the static web application.

It can be deployed using:
- GitHub Pages
- Netlify
- Cloudflare Pages
- Vercel

For GitHub Pages:

1. Run the model download script.
2. Ensure the required `.task` model files inside `web/models/` are included in the published files.
3. Open repository Settings → Pages.
4. Select deployment from a branch and configure the `web/` directory as the publishing source.
5. Test camera permissions and monitoring on the HTTPS website.

Read the complete [Deployment Guide](docs/deployment.md).

---

## Testing

### Python Tests

```bash
python -m pytest
```

### JavaScript Tests

```bash
npm install
npm test
```

Both implementations are checked against shared test vectors to maintain consistent posture-analysis behaviour.

For real-world camera validation, follow the [Manual Testing Checklist](docs/manual-test-checklist.md).

---

## Privacy & Limitations

- Camera frames are processed in memory and discarded.
- No video or images are uploaded to a remote server.
- Session statistics are stored locally.
- Camera monitoring runs only when the user starts it.
- Imported files are validated before being stored.
- Users can export or delete their local data.

**Important:** PostureAI is a self-awareness and ergonomic monitoring aid, not a medical device. It cannot diagnose, prevent or treat medical conditions. Its distance estimates depend on camera positioning and calibration.

Read [Thresholds and Limitations](docs/thresholds-and-limitations.md).

---

## Future Improvements

- Personal user profiles and preferences.
- Improved personal dashboard and daily routine insights.
- Optional account authentication.
- Secure multi-user administration, if a centralized service is introduced.
- Improved desktop packaging and distribution.
- Additional analytics and monitoring insights.

---

## Author

**Arpit Bhardwaj**

B.Tech Computer Science & Engineering

- GitHub: [@ArpitBhardwaj997](https://github.com/ArpitBhardwaj997)
- Project: [PostureAI](https://github.com/ArpitBhardwaj997/PostureAi)

---

*PostureAI – Build better posture awareness, one session at a time.*