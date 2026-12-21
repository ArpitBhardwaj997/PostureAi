"""Persistent-condition alerts with cooldown. One bad frame never triggers a warning.

Times are epoch seconds (float) passed in by the caller, which keeps this class testable.
"""
from datetime import datetime, timezone

from python_core.config import THRESHOLDS

MESSAGES = {
    "poor_posture": "Poor posture for a while. Sit upright and relax your shoulders.",
    "distance": "You are too close to the screen. Move back a little.",
    "break": "Time for a short break. Stand up, stretch and rest your eyes.",
}


def iso_utc(ts: float) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).isoformat()


class PersistentCondition:
    """True once a condition has stayed active for `threshold` seconds.
    Short gaps (up to `grace` seconds) do not restart the timer."""

    def __init__(self, threshold: float, grace: float):
        self.threshold, self.grace = threshold, grace
        self.since = None
        self.last_active = None

    def update(self, active: bool, now: float) -> bool:
        if active:
            self.last_active = now
            if self.since is None:
                self.since = now
        elif self.since is not None and now - self.last_active > self.grace:
            self.since = None
        return self.since is not None and now - self.since >= self.threshold

    def reset(self):
        self.since = None
        self.last_active = None


class AlertManager:
    def __init__(self, settings: dict, start_time: float, grace: float = None):
        grace = THRESHOLDS["alerts"]["grace_seconds"] if grace is None else grace
        self.cooldown = settings["cooldown_seconds"]
        self.break_interval = settings["break_interval_minutes"] * 60
        self._posture = PersistentCondition(settings["poor_posture_seconds"], grace)
        self._distance = PersistentCondition(settings["distance_seconds"], grace)
        self._break_ref = start_time
        self._last_fired = {}

    def _fire(self, kind: str, now: float, out: list):
        last = self._last_fired.get(kind)
        if last is not None and now - last < self.cooldown:
            return
        self._last_fired[kind] = now
        out.append({"type": kind, "time": iso_utc(now), "message": MESSAGES[kind]})

    def update(self, now: float, posture_label: str, distance_status: str) -> list:
        """Return the alerts that fire at this moment (usually an empty list)."""
        out = []
        if self._posture.update(posture_label == "poor", now):
            self._fire("poor_posture", now, out)
        if self._distance.update(distance_status == "too_close", now):
            self._fire("distance", now, out)
        if now - self._break_ref >= self.break_interval:
            self._fire("break", now, out)
        return out

    def register_break(self, now: float):
        """The user took a break: restart the break timer and the persistence timers."""
        self._break_ref = now
        self._posture.reset()
        self._distance.reset()
