"""Crash-safe JSON file storage: atomic writes, a .bak backup and corruption recovery."""
import json
import os
import shutil
import time
from pathlib import Path


class JsonStore:
    """last_status after load(): ok | missing | recovered_from_backup | reset_after_corruption"""

    def __init__(self, path, default):
        self.path = Path(path)
        self.backup_path = self.path.with_name(self.path.name + ".bak")
        self._default = default
        self.last_status = "missing"

    @staticmethod
    def _read(path: Path):
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)

    def load(self):
        if self.path.exists():
            try:
                data = self._read(self.path)
                self.last_status = "ok"
                return data
            except (OSError, ValueError):
                return self._recover(quarantine=True)
        if self.backup_path.exists():  # main file vanished (e.g. crash between replace steps)
            return self._recover(quarantine=False)
        self.last_status = "missing"
        return self._default()

    def _recover(self, quarantine: bool):
        if quarantine and self.path.exists():
            # keep the broken file for inspection instead of deleting it
            self.path.replace(self.path.with_name(f"{self.path.name}.corrupt-{int(time.time())}"))
        try:
            data = self._read(self.backup_path)
        except (OSError, ValueError):
            self.last_status = "reset_after_corruption"
            return self._default()
        shutil.copy2(self.backup_path, self.path)
        self.last_status = "recovered_from_backup"
        return data

    def save(self, data):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_name(self.path.name + ".tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)
            fh.flush()
            os.fsync(fh.fileno())
        if self.path.exists():
            try:
                self._read(self.path)  # only back up a file that is itself valid
                shutil.copy2(self.path, self.backup_path)
            except (OSError, ValueError):
                pass
        os.replace(tmp, self.path)  # atomic on the same filesystem
