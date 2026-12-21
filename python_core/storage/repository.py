"""Reads and writes settings.json, sessions.json and events.json with validation.

Corrupted or invalid records are skipped (and counted) instead of breaking the app.
"""
from datetime import datetime, timezone
from pathlib import Path

from python_core.config import SETTINGS_DEFAULTS, default_storage_dir

from .json_store import JsonStore
from .validators import sanitize_settings, strip_device_specific, validate_event, validate_session

MAX_IMPORT_BYTES = 20 * 1024 * 1024
MAX_SESSIONS = 10000


class Repository:
    def __init__(self, directory=None):
        self.dir = Path(directory) if directory else default_storage_dir()
        self._settings = JsonStore(self.dir / "settings.json", dict)
        self._sessions = JsonStore(self.dir / "sessions.json", lambda: {"schema_version": 1, "sessions": []})
        self._events = JsonStore(self.dir / "events.json", lambda: {"schema_version": 1, "events": []})
        self.skipped_records = 0

    # ---- settings -----------------------------------------------------------------
    def load_settings(self) -> dict:
        return sanitize_settings(self._settings.load())

    def save_settings(self, settings: dict) -> dict:
        clean = sanitize_settings(settings)
        self._settings.save(clean)
        return clean

    # ---- sessions -----------------------------------------------------------------
    def list_sessions(self) -> list:
        data = self._sessions.load()
        raw = data.get("sessions", []) if isinstance(data, dict) else []
        valid = [s for s in raw if not validate_session(s)]
        self.skipped_records = len(raw) - len(valid)
        return sorted(valid, key=lambda s: s["started_at"])

    def _write_sessions(self, sessions: list):
        self._sessions.save({"schema_version": 1, "sessions": sessions})

    def save_session(self, session: dict):
        """Insert or update (by id). Also refreshes this session's rows in events.json."""
        self.save_sessions([session])

    def save_sessions(self, records: list):
        """Insert or update several sessions with a single write per file."""
        for record in records:
            errors = validate_session(record)
            if errors:
                raise ValueError("Invalid session: " + "; ".join(errors[:3]))
        ids = {r["id"] for r in records}
        sessions = [s for s in self.list_sessions() if s["id"] not in ids] + list(records)
        self._write_sessions(sessions)
        events = self._events.load()
        rows = events.get("events", []) if isinstance(events, dict) else []
        rows = [e for e in rows if isinstance(e, dict) and e.get("session_id") not in ids and not validate_event(e)]
        for record in records:
            rows += [{"session_id": record["id"], **e} for e in record["alert_events"]]
        self._events.save({"schema_version": 1, "events": rows})

    def delete_session(self, session_id: str):
        self._write_sessions([s for s in self.list_sessions() if s["id"] != session_id])
        events = self._events.load()
        rows = events.get("events", []) if isinstance(events, dict) else []
        self._events.save({"schema_version": 1, "events": [e for e in rows if e.get("session_id") != session_id]})

    def delete_all_data(self):
        """Delete every session and event and reset settings to the defaults."""
        self._write_sessions([])
        self._events.save({"schema_version": 1, "events": []})
        self._settings.save(dict(SETTINGS_DEFAULTS))

    # ---- export / import ----------------------------------------------------------
    def export_payload(self, sessions: list = None) -> dict:
        return {
            "app": "PostureAI",
            "schema_version": 1,
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "settings": strip_device_specific(self.load_settings()),
            "sessions": self.list_sessions() if sessions is None else sessions,
        }

    def import_payload(self, payload) -> dict:
        """Validate and merge an exported file. Duplicate ids are skipped, invalid records ignored."""
        if not isinstance(payload, dict) or not isinstance(payload.get("sessions"), list):
            raise ValueError("Not a PostureAI export (missing 'sessions' list).")
        if len(payload["sessions"]) > MAX_SESSIONS:
            raise ValueError("Too many sessions in one file.")
        existing = {s["id"] for s in self.list_sessions()}
        fresh, invalid, duplicates = [], 0, 0
        for record in payload["sessions"]:
            if validate_session(record):
                invalid += 1
            elif record["id"] in existing:
                duplicates += 1
            else:
                fresh.append(record)
                existing.add(record["id"])
        if fresh:
            self.save_sessions(fresh)
        added = len(fresh)
        settings_imported = False
        if isinstance(payload.get("settings"), dict):
            incoming = strip_device_specific(sanitize_settings(payload["settings"], partial=True))
            if incoming:
                self.save_settings({**self.load_settings(), **incoming})
                settings_imported = True
        return {"added": added, "skipped_invalid": invalid, "skipped_duplicate": duplicates,
                "settings_imported": settings_imported}
