# Analytics definitions

Implemented in `python_core/sessions/analytics.py` and `web/js/analytics.js`.

- **Valid time** = good + needs_adjustment + poor seconds (a person was detected).
- **Good-posture share** (`posture_indicator`) = good_seconds / valid time x 100, rounded to 0.1.
  `null` when valid time is under 10 seconds. It is a share of time, not a health score.
- **Detection availability** = valid time / (valid time + not_detected seconds).
- **Distance warnings** = number of "too close" alerts that fired in the session (after persistence and cooldown).
- **Breaks** = number of times the user pressed "I took a break".
- **Session length** = wall-clock end minus start. Time between two processed frames is credited to the previous
  state; gaps longer than 3 seconds (frozen tab, sleep) are not counted at all.
- **Daily totals** group sessions by the local calendar day of their start time.

## Session record (`shared/schemas/session.schema.json`)
`schema_version, id (unique), source (web|desktop), started_at, ended_at, duration_seconds, good_seconds,
needs_adjustment_seconds, poor_seconds, not_detected_seconds, distance_warning_count, break_count, alert_events[],
detection_availability, posture_indicator`.

## Export file
`{ app: "PostureAI", schema_version: 1, exported_at, settings, sessions[] }`. The same file imports on web and desktop.
Device-specific settings (calibration, camera choice) are left out.
