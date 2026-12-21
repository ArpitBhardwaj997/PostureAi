import math

from python_core.posture.geometry import angle_from_horizontal_deg, angle_from_vertical_deg, distance, midpoint


def test_vertical_vector_has_zero_vertical_angle():
    assert angle_from_vertical_deg(0, 5) == 0


def test_45_degrees():
    assert math.isclose(angle_from_vertical_deg(1, 1), 45)
    assert math.isclose(angle_from_horizontal_deg(1, 1), 45)


def test_sign_does_not_matter():
    assert math.isclose(angle_from_horizontal_deg(-3, 1), angle_from_horizontal_deg(3, -1))


def test_horizontal_line_is_level():
    assert angle_from_horizontal_deg(4, 0) == 0
    assert angle_from_vertical_deg(4, 0) == 90


def test_midpoint_and_distance():
    assert midpoint((0, 0), (2, 4)) == (1, 2)
    assert distance((0, 0), (3, 4)) == 5
