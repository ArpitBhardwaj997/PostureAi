from python_core.sessions.analytics import compare_sessions, daily_totals, detection_availability, posture_indicator, summarize
from python_core.sessions.session_tracker import SessionTracker
from python_core.storage.validators import validate_session
from datetime import timezone


def simulate():
    t = SessionTracker(now=1000.0, source="desktop")
    for second, label in enumerate(["good"] * 20 + ["poor"] * 10 + ["needs_adjustment"] * 5 + ["not_detected"] * 5):
        t.update(1000.0 + second, label)
    return t


def test_durations_are_credited_to_the_previous_state():
    t = simulate()
    rec = t.finish(1040.0)
    assert rec["good_seconds"] == 20 and rec["poor_seconds"] == 10
    assert rec["needs_adjustment_seconds"] == 5 and rec["not_detected_seconds"] == 4
    assert rec["duration_seconds"] == 40


def test_indicator_uses_only_valid_time():
    rec = simulate().finish(1040.0)
    assert rec["posture_indicator"] == round(100 * 20 / 35, 1)
    assert rec["detection_availability"] == round(35 / 39, 3)


def test_indicator_is_none_without_enough_data():
    t = SessionTracker(now=0.0)
    for s in range(5):
        t.update(float(s), "good")
    assert t.finish(5.0)["posture_indicator"] is None


def test_gaps_longer_than_max_gap_are_not_counted():
    t = SessionTracker(now=0.0, max_gap=3)
    t.update(0.0, "good")
    t.update(100.0, "good")  # tab was frozen for 100 s
    assert t.seconds["good"] == 3


def test_alerts_breaks_and_record_is_valid():
    t = simulate()
    t.add_alert({"type": "distance", "time": "2026-01-01T00:00:00+00:00", "message": "x"})
    t.add_alert({"type": "poor_posture", "time": "2026-01-01T00:00:01+00:00", "message": "y"})
    t.add_break()
    rec = t.finish(1040.0)
    assert rec["distance_warning_count"] == 1 and rec["break_count"] == 1 and len(rec["alert_events"]) == 2
    assert validate_session(rec) == []


def test_unique_session_ids():
    assert SessionTracker(0).id != SessionTracker(0).id


def test_analytics_daily_summary_and_comparison():
    a = simulate().finish(1040.0)
    b = SessionTracker(now=1000.0 + 86400)
    for s in range(30):
        b.update(1000.0 + 86400 + s, "poor")
    b = b.finish(1000.0 + 86400 + 30)
    days = daily_totals([a, b], tz=timezone.utc)
    assert [d["date"] for d in days] == ["1970-01-01", "1970-01-02"]
    assert days[1]["posture_indicator"] == 0.0
    total = summarize([a, b])
    assert total["sessions"] == 2 and total["good_seconds"] == 20
    assert [c["id"] for c in compare_sessions([b, a])] == [a["id"], b["id"]]
    assert posture_indicator(a) == a["posture_indicator"] and detection_availability(a) == a["detection_availability"]
