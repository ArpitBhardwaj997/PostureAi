from python_core.alerts.alert_manager import AlertManager, PersistentCondition

SETTINGS = {"poor_posture_seconds": 30, "distance_seconds": 20, "cooldown_seconds": 120, "break_interval_minutes": 30}


def run(mgr, start, end, posture="good", distance="comfortable", step=1):
    fired = []
    t = start
    while t <= end:
        fired += mgr.update(t, posture, distance)
        t += step
    return fired


def test_persistent_condition_needs_full_duration():
    c = PersistentCondition(10, grace=2)
    assert not any(c.update(True, t) for t in range(0, 10))
    assert c.update(True, 10)


def test_short_gap_does_not_reset_but_long_gap_does():
    c = PersistentCondition(10, grace=2)
    for t in range(0, 8):
        c.update(True, t)
    c.update(False, 8)  # 1 s gap, inside the grace period
    assert c.update(True, 10)
    c2 = PersistentCondition(10, grace=2)
    for t in range(0, 8):
        c2.update(True, t)
    c2.update(False, 11)  # 4 s gap: timer restarts
    assert not c2.update(True, 12)


def test_poor_posture_alert_after_threshold_only():
    mgr = AlertManager(SETTINGS, 0)
    assert run(mgr, 0, 29, posture="poor") == []
    assert [a["type"] for a in run(mgr, 30, 30, posture="poor")] == ["poor_posture"]


def test_single_bad_frame_never_alerts():
    mgr = AlertManager(SETTINGS, 0)
    assert run(mgr, 0, 100, posture="good") == []
    assert mgr.update(101, "poor", "comfortable") == []


def test_cooldown_blocks_repeat_then_allows_it():
    mgr = AlertManager(SETTINGS, 0)
    fired = run(mgr, 0, 100, posture="poor")
    assert len(fired) == 1  # fired at t=30, cooldown lasts until t=150
    fired = run(mgr, 101, 200, posture="poor")
    assert len(fired) == 1 and fired[0]["type"] == "poor_posture"


def test_distance_alert():
    mgr = AlertManager(SETTINGS, 0)
    fired = run(mgr, 0, 25, distance="too_close")
    assert [a["type"] for a in fired] == ["distance"]


def test_needs_adjustment_does_not_alert():
    mgr = AlertManager(SETTINGS, 0)
    assert run(mgr, 0, 200, posture="needs_adjustment") == []


def test_break_reminder_and_register_break():
    mgr = AlertManager(SETTINGS, 0)
    assert run(mgr, 0, 1799, step=10) == []
    assert [a["type"] for a in mgr.update(1800, "good", "comfortable")] == ["break"]
    mgr.register_break(1800)
    assert run(mgr, 1801, 3000, step=10) == []
    assert [a["type"] for a in mgr.update(3600, "good", "comfortable")] == ["break"]
