"""Analytics definitions (identical in web/js/analytics.js).

posture_indicator = good_seconds / (good + needs_adjustment + poor) * 100, using ONLY time when
a person was actually detected. Returns None when there is less than 10 s of valid data.
It is a simple share of time, not a health score.
"""
from datetime import datetime

from python_core.config import THRESHOLDS


def parse_iso(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def valid_seconds(s: dict) -> float:
    return s["good_seconds"] + s["needs_adjustment_seconds"] + s["poor_seconds"]


def posture_indicator(s: dict):
    valid = valid_seconds(s)
    if valid < THRESHOLDS["session"]["min_valid_seconds_for_indicator"]:
        return None
    return round(100 * s["good_seconds"] / valid, 1)


def detection_availability(s: dict):
    total = valid_seconds(s) + s["not_detected_seconds"]
    return None if total <= 0 else round(valid_seconds(s) / total, 3)


def daily_totals(sessions, tz=None):
    """Group sessions by local calendar day. tz=None uses the machine's time zone."""
    days = {}
    for s in sessions:
        day = parse_iso(s["started_at"]).astimezone(tz).date().isoformat()
        d = days.setdefault(day, {"date": day, "sessions": 0, "monitored_seconds": 0.0, "good_seconds": 0.0,
                                  "needs_adjustment_seconds": 0.0, "poor_seconds": 0.0,
                                  "distance_warnings": 0, "breaks": 0})
        d["sessions"] += 1
        d["monitored_seconds"] += valid_seconds(s) + s["not_detected_seconds"]
        d["good_seconds"] += s["good_seconds"]
        d["needs_adjustment_seconds"] += s["needs_adjustment_seconds"]
        d["poor_seconds"] += s["poor_seconds"]
        d["distance_warnings"] += s["distance_warning_count"]
        d["breaks"] += s["break_count"]
    out = sorted(days.values(), key=lambda d: d["date"])
    for d in out:
        d["posture_indicator"] = posture_indicator(d)
    return out


def summarize(sessions):
    total = {"sessions": len(sessions), "monitored_seconds": 0.0, "good_seconds": 0.0,
             "needs_adjustment_seconds": 0.0, "poor_seconds": 0.0, "distance_warnings": 0, "breaks": 0}
    for s in sessions:
        total["monitored_seconds"] += valid_seconds(s) + s["not_detected_seconds"]
        total["good_seconds"] += s["good_seconds"]
        total["needs_adjustment_seconds"] += s["needs_adjustment_seconds"]
        total["poor_seconds"] += s["poor_seconds"]
        total["distance_warnings"] += s["distance_warning_count"]
        total["breaks"] += s["break_count"]
    total["posture_indicator"] = posture_indicator(total)
    return total


def compare_sessions(sessions, limit: int = 10):
    """The most recent `limit` sessions, oldest first, with their indicator."""
    recent = sorted(sessions, key=lambda s: s["started_at"])[-limit:]
    return [{"id": s["id"], "started_at": s["started_at"],
             "duration_seconds": s["duration_seconds"], "posture_indicator": posture_indicator(s),
             "distance_warnings": s["distance_warning_count"]} for s in recent]
