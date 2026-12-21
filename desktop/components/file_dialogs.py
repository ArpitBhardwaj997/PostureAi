import json
from datetime import date
from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QMessageBox

from python_core.storage.repository import MAX_IMPORT_BYTES


def export_json(parent, payload: dict, default_name: str):
    path, _ = QFileDialog.getSaveFileName(parent, "Export data", f"{default_name}-{date.today().isoformat()}.json", "JSON files (*.json)")
    if path:
        Path(path).write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        QMessageBox.information(parent, "PostureAI", f"Saved {len(payload.get('sessions', []))} session(s) to:\n{path}")


def import_json(parent, ctx) -> bool:
    """Ask for a file, validate it and merge it. Returns True when something changed."""
    path, _ = QFileDialog.getOpenFileName(parent, "Import data", "", "JSON files (*.json)")
    if not path:
        return False
    try:
        if Path(path).stat().st_size > MAX_IMPORT_BYTES:
            raise ValueError("That file is larger than 20 MB.")
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        result = ctx.repo.import_payload(payload)
    except (OSError, ValueError) as exc:
        QMessageBox.warning(parent, "PostureAI", f"Could not import this file.\n\n{exc}")
        return False
    ctx.reload_settings()
    ctx.sessions_changed.emit()
    QMessageBox.information(
        parent, "PostureAI",
        f"{result['added']} session(s) imported, {result['skipped_duplicate']} already existed, "
        f"{result['skipped_invalid']} invalid skipped.")
    return True
