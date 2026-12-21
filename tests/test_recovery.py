import json

from python_core.storage.json_store import JsonStore
from python_core.storage.repository import Repository


def test_corrupted_file_recovers_from_backup(tmp_path):
    store = JsonStore(tmp_path / "s.json", dict)
    store.save({"v": 1})
    store.save({"v": 2})
    (tmp_path / "s.json").write_text("{ this is not json")
    assert store.load() == {"v": 1}  # the backup holds the previous good version
    assert store.last_status == "recovered_from_backup"
    assert json.loads((tmp_path / "s.json").read_text()) == {"v": 1}  # main file restored
    assert list(tmp_path.glob("s.json.corrupt-*")), "the broken file is kept for inspection"


def test_corrupted_file_without_backup_resets_to_default(tmp_path):
    (tmp_path / "s.json").write_text("garbage")
    store = JsonStore(tmp_path / "s.json", lambda: {"fresh": True})
    assert store.load() == {"fresh": True}
    assert store.last_status == "reset_after_corruption"


def test_missing_file_uses_default(tmp_path):
    store = JsonStore(tmp_path / "none.json", lambda: [])
    assert store.load() == [] and store.last_status == "missing"


def test_missing_main_file_recovers_from_backup(tmp_path):
    store = JsonStore(tmp_path / "s.json", dict)
    store.save({"v": 1})
    store.save({"v": 2})
    (tmp_path / "s.json").unlink()
    assert store.load() == {"v": 1}


def test_a_corrupted_main_file_never_overwrites_a_good_backup(tmp_path):
    store = JsonStore(tmp_path / "s.json", dict)
    store.save({"v": 1})
    store.save({"v": 2})
    (tmp_path / "s.json").write_text("broken")
    store.save({"v": 3})  # the broken file must not replace the .bak
    assert json.loads((tmp_path / "s.json.bak").read_text()) == {"v": 1}


def test_repository_survives_corrupted_settings_file(tmp_path):
    (tmp_path / "settings.json").write_text("not json at all")
    repo = Repository(tmp_path)
    assert repo.load_settings()["theme"] == "system"
