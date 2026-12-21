"""Loads the shared specification files (thresholds, defaults, schemas)."""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHARED = ROOT / "shared"
MODELS_DIR = ROOT / "models"


def _load(rel: str):
    return json.loads((SHARED / rel).read_text(encoding="utf-8"))


THRESHOLDS = _load("constants/thresholds.json")
SETTINGS_DEFAULTS = _load("constants/settings.defaults.json")
SCHEMAS = {name: _load(f"schemas/{name}.schema.json") for name in ("session", "event", "settings")}


def default_storage_dir() -> Path:
    """Where settings.json / sessions.json / events.json live. Override with POSTUREAI_STORAGE."""
    override = os.environ.get("POSTUREAI_STORAGE")
    if override:
        return Path(override)
    if getattr(sys, "frozen", False):  # packaged app: the bundle folder is temporary, so use the home folder
        return Path.home() / ".postureai"
    return ROOT / "storage"
