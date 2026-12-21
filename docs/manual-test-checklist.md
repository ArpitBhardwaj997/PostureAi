# Manual test checklist

Automated tests cover the logic, storage, alerts, UI wiring and the app loop with a fake camera. They cannot judge real
camera images, so run this once on each device you care about.

## Camera and detection
- [ ] First start shows the browser camera prompt; denying it shows a clear message, allowing it shows the preview.
- [ ] The status badge says the camera is on while monitoring; Stop turns the camera light off.
- [ ] Both shoulders and ears in view: landmarks and the dashed plumb line are drawn.
- [ ] Cover one shoulder or leave the frame: status becomes Not detected (not a wrong guess).

## Posture (sit naturally, then exaggerate)
- [ ] Sit upright: Good posture within a few seconds.
- [ ] Raise one shoulder: shoulder message, Needs adjustment then Poor.
- [ ] Let your head sink toward your shoulders: head message.
- [ ] Lean your head to the side: lean message.
- [ ] A single quick movement does not flip the status.
- [ ] Try Relaxed and Strict sensitivity.

## Distance
- [ ] Lean in close: Too close. Sit back: Too far. Normal seat: Comfortable.
- [ ] Calibrate at a measured distance: centimetres appear and roughly match a tape measure at 2 other distances.
- [ ] Remove calibration: centimetres disappear.

## Alerts and sessions
- [ ] Hold poor posture past the set time: one alert (sound + notification), then silence until the cooldown passes.
- [ ] Lean in close past the distance time: distance alert and the warning count goes up.
- [ ] Set break interval to 5 minutes: reminder appears; "I took a break" restarts the timer and counts a break.
- [ ] Stop: the session appears in History with sensible numbers; Analytics charts update.

## Data
- [ ] Export, delete all data, import: sessions return. Importing a damaged or unrelated JSON file shows an error and changes nothing.
- [ ] Desktop: corrupt `storage/sessions.json` by hand; the app starts, restores the backup and keeps a `.corrupt-` copy.

## Conditions to try
- [ ] Bright window behind you, dim room, desk lamp from the side.
- [ ] Camera low (laptop on knees), high, and tilted.
- [ ] Phone portrait and landscape; a small and a large monitor.
- [ ] Chrome, Edge, Firefox, Safari (desktop), Chrome on Android, Safari on iPhone.
