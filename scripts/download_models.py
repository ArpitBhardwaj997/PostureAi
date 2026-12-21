#!/usr/bin/env python3
"""Download the two MediaPipe model files (about 14 MB total) into models/ and web/models/.

    python scripts/download_models.py [--force]

The files come from Google's public MediaPipe model storage. They are only downloaded once;
after that the app runs fully offline.
"""
import shutil
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://storage.googleapis.com/mediapipe-models"
MODELS = {
    "pose_landmarker_lite.task": f"{BASE}/pose_landmarker/pose_landmarker_lite/float16/latest/pose_landmarker_lite.task",
    "face_landmarker.task": f"{BASE}/face_landmarker/face_landmarker/float16/latest/face_landmarker.task",
}


def main(force: bool) -> int:
    (ROOT / "models").mkdir(exist_ok=True)
    (ROOT / "web" / "models").mkdir(parents=True, exist_ok=True)
    for name, url in MODELS.items():
        target = ROOT / "models" / name
        if target.exists() and target.stat().st_size > 100_000 and not force:
            print(f"ok      {name} (already downloaded)")
        else:
            print(f"fetch   {name} ...")
            tmp = target.with_suffix(".part")
            try:
                with urllib.request.urlopen(url, timeout=60) as resp, open(tmp, "wb") as out:
                    shutil.copyfileobj(resp, out)
            except Exception as exc:  # network errors, proxies, etc.
                tmp.unlink(missing_ok=True)
                print(f"FAILED  {name}: {exc}\nDownload it manually from:\n  {url}\nand save it as models/{name}")
                return 1
            if tmp.stat().st_size < 100_000:
                tmp.unlink(missing_ok=True)
                print(f"FAILED  {name}: downloaded file is too small")
                return 1
            tmp.replace(target)
            print(f"saved   models/{name} ({target.stat().st_size / 1e6:.1f} MB)")
        shutil.copy2(target, ROOT / "web" / "models" / name)
    print("Models ready for both the desktop app (models/) and the web app (web/models/).")
    return 0


if __name__ == "__main__":
    sys.exit(main("--force" in sys.argv))
