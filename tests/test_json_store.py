import json

import pytest

from python_core.sessions.session_tracker import SessionTracker
from python_core.storage.json_store import JsonStore
from python_core.storage.repository import Repository
from python_core.storage.validators import sanitize_settings, validate


def make_session(n=40):
    t = SessionTracker(now=1_700_000_000.0)
    for s in range(n):
        t.update(1_700_000_000.0 + s, "good")
    t.add_alert({"type": "break", "time": "2026-01-01T00:00:00+00:00", "message": "rest"})
    return t.finish(1_700_000_000.0 + n)


def test_atomic_write_roundtrip_and_no_temp_file_left(tmp_path):
    store = JsonStore(tmp_path / "a.json", dict)
    store.save({"x": 1})
    assert store.load() == {"x": 1}
    assert not (tmp_path / "a.json.tmp").exists()


def test_backup_is_created_on_second_write(tmp_path):
    store = JsonStore(tmp_path / "a.json", dict)
    store.save({"v": 1})
    store.save({"v": 2})
    assert json.loads((tmp_path / "a.json.bak").read_text())["v"] == 1


def test_repository_session_crud_and_events(tmp_path):
    repo = Repository(tmp_path)
    s = make_session()
    repo.save_session(s)
    repo.save_session(s)  # upsert, not duplicate
    assert [x["id"] for x in repo.list_sessions()] == [s["id"]]
    events = json.loads((tmp_path / "events.json").read_text())["events"]
    assert len(events) == 1 and events[0]["session_id"] == s["id"]
    repo.delete_session(s["id"])
    assert repo.list_sessions() == []
    assert json.loads((tmp_path / "events.json").read_text())["events"] == []


def test_invalid_session_is_rejected(tmp_path):
    bad = make_session()
    bad["good_seconds"] = -5
    with pytest.raises(ValueError):
        Repository(tmp_path).save_session(bad)


def test_invalid_records_in_file_are_skipped_not_fatal(tmp_path):
    repo = Repository(tmp_path)
    good = make_session()
    (tmp_path / "sessions.json").write_text(json.dumps({"schema_version": 1, "sessions": [good, {"id": "broken"}, 42]}))
    assert [s["id"] for s in repo.list_sessions()] == [good["id"]]
    assert repo.skipped_records == 2


def test_settings_sanitize_falls_back_per_key():
    s = sanitize_settings({"theme": "purple", "cooldown_seconds": 90, "unknown": 1, "sound_enabled": "yes"})
    assert s["theme"] == "system" and s["cooldown_seconds"] == 90 and s["sound_enabled"] is True and "unknown" not in s


def test_settings_min_distance_must_be_below_max():
    s = sanitize_settings({"distance_min_cm": 90, "distance_max_cm": 50})
    assert (s["distance_min_cm"], s["distance_max_cm"]) == (40, 80)


def test_validator_rejects_nan_and_bool_as_number():
    assert validate(float("nan"), {"type": "number"})
    assert validate(True, {"type": "integer"})


def test_export_import_roundtrip_skips_duplicates_and_invalid(tmp_path):
    a, b = Repository(tmp_path / "a"), Repository(tmp_path / "b")
    s = make_session()
    a.save_session(s)
    payload = a.export_payload()
    assert "calibration" not in payload["settings"] and "camera_index" not in payload["settings"]
    payload["sessions"].append({"id": "junk"})
    first = b.import_payload(payload)
    assert (first["added"], first["skipped_invalid"], first["skipped_duplicate"]) == (1, 1, 0)
    second = b.import_payload(payload)
    assert (second["added"], second["skipped_duplicate"]) == (0, 1)


def test_import_rejects_wrong_shape(tmp_path):
    repo = Repository(tmp_path)
    for bad in ([], {"sessions": "no"}, "text", None):
        with pytest.raises(ValueError):
            repo.import_payload(bad)


def test_import_does_not_overwrite_device_settings(tmp_path):
    repo = Repository(tmp_path)
    repo.save_settings({"camera_index": 2, "calibration": {"reference_cm": 60, "reference_face_width": 0.2, "calibrated_at": "x"}})
    repo.import_payload({"sessions": [], "settings": {"camera_index": 7, "calibration": None, "cooldown_seconds": 200}})
    s = repo.load_settings()
    assert s["camera_index"] == 2 and s["calibration"] is not None and s["cooldown_seconds"] == 200


def test_delete_all_data(tmp_path):
    repo = Repository(tmp_path)
    repo.save_session(make_session())
    repo.save_settings({"cooldown_seconds": 999})
    repo.delete_all_data()
    assert repo.list_sessions() == [] and repo.load_settings()["cooldown_seconds"] == 120
