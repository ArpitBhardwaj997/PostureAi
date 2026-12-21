"""Tiny geometry helpers. Image coordinates: x to the right, y DOWN."""
import math


def angle_from_vertical_deg(dx: float, dy: float) -> float:
    """Angle (0-90) between the vector (dx, dy) and the vertical axis."""
    return math.degrees(math.atan2(abs(dx), abs(dy)))


def angle_from_horizontal_deg(dx: float, dy: float) -> float:
    """Angle (0-90) between the vector (dx, dy) and the horizontal axis."""
    return math.degrees(math.atan2(abs(dy), abs(dx)))


def midpoint(a, b):
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def distance(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])
