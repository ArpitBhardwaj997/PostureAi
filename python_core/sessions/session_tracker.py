"""Tracks one monitoring session: time per posture state, warnings, breaks and alert events."""
import uuid

from python_core.alerts.alert_manager import iso_utc
from python_core.config import THRESHOLDS

from .analytics import detection_availability, posture_indicator

STATES = ("good", "needs_adjustment", "poor", "not_detected")


class SessionTracker:
    def __init__(self, now: float, source: str = "desktop", session_id: str = None, max_gap: float = None):
        self.id = session_id or str(uuid.uuid4())
        self.source = source
        self.started = now
        self.ended = None
        self.max_gap = max_gap if max_gap is not None else THRESHOLDS["session"]["max_gap_seconds"]
        self.seconds = {state: 0.0 for state in STATES}
        self.distance_warnings = 0
        self.breaks = 0
        self.events = []
        self._last_time = None
        self._last_state = None

    def update(self, now: float, posture_label: str):
        """Call once per processed frame. The time since the previous frame is credited to the
        previous state. Gaps longer than max_gap (sleep, frozen tab) are not counted at all."""
        if self._last_time is not None:
            dt = min(max(now - self._last_time, 0.0), self.max_gap)
            self.seconds[self._last_state] += dt
        self._last_time = now
        self._last_state = posture_label if posture_label in self.seconds else "not_detected"

    def add_alert(self, alert: dict):
        self.events.append({"type": alert["type"], "time": alert["time"], "message": alert["message"]})
        if alert["type"] == "distance":
            self.distance_warnings += 1

    def add_break(self):
        self.breaks += 1

    def snapshot(self, now: float) -> dict:
        end = self.ended if self.ended is not None else now
        record = {
            "schema_version": 1,
            "id": self.id,
            "source": self.source,
            "started_at": iso_utc(self.started),
            "ended_at": iso_utc(end),
            "duration_seconds": round(max(0.0, end - self.started), 1),
            "good_seconds": round(self.seconds["good"], 1),
            "needs_adjustment_seconds": round(self.seconds["needs_adjustment"], 1),
            "poor_seconds": round(self.seconds["poor"], 1),
            "not_detected_seconds": round(self.seconds["not_detected"], 1),
            "distance_warning_count": self.distance_warnings,
            "break_count": self.breaks,
            "alert_events": list(self.events),
        }
        record["detection_availability"] = detection_availability(record)
        record["posture_indicator"] = posture_indicator(record)
        return record

    def finish(self, now: float) -> dict:
        self.ended = now
        return self.snapshot(now)
