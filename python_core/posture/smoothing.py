"""Temporal smoothing so one noisy frame cannot flip the posture status."""
from collections import deque


class EmaSmoother:
    """Exponential moving average. Passing None resets it (the signal was lost)."""

    def __init__(self, alpha: float):
        self.alpha = alpha
        self.value = None

    def update(self, x):
        if x is None:
            self.value = None
            return None
        self.value = x if self.value is None else self.alpha * x + (1 - self.alpha) * self.value
        return self.value

    def reset(self):
        self.value = None


class LabelSmoother:
    """Sliding-window vote. The stable label only changes when another label holds at
    least `min_fraction` of the last `window` frames."""

    def __init__(self, window: int, min_fraction: float):
        self.buf = deque(maxlen=window)
        self.min_fraction = min_fraction
        self.stable = None

    def update(self, label):
        self.buf.append(label)
        counts = {}
        for item in self.buf:
            counts[item] = counts.get(item, 0) + 1
        best, best_count = None, 0
        for item, count in counts.items():
            if count > best_count:
                best, best_count = item, count
        if best is not None and best_count / len(self.buf) >= self.min_fraction:
            self.stable = best
        elif self.stable is None:
            self.stable = label
        return self.stable

    def reset(self):
        self.buf.clear()
        self.stable = None
