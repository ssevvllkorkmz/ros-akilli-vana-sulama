"""Debi modeli ve verilen su hesabı testleri (Hafta 3 - C)."""
import pytest

from valve_edge_node.valve_logic import add_delivered, flow_from_angle


@pytest.mark.parametrize("angle,expected", [
    (0, 0.0), (30, 20.0), (45, 30.0), (60, 40.0), (90, 60.0),
])
def test_flow_linear(angle, expected):
    assert flow_from_angle(60, angle) == pytest.approx(expected)


@pytest.mark.parametrize("angle,expected", [(-5, 0.0), (90.3, 60.0), (180, 60.0)])
def test_flow_clipped(angle, expected):
    assert flow_from_angle(60, angle) == pytest.approx(expected)


def test_one_minute_full_flow():
    # 60 L/dk ile 60 saniye = 60 L
    assert add_delivered(0.0, 60.0, 60.0) == pytest.approx(60.0)


def test_adds_to_previous_total():
    # 30 L/dk ile 2 saniye = 1 L
    assert add_delivered(10.0, 30.0, 2.0) == pytest.approx(11.0)


def test_zero_or_negative_time_does_nothing():
    assert add_delivered(5.0, 60.0, 0.0) == 5.0
    assert add_delivered(5.0, 60.0, -1.0) == 5.0


def test_five_hz_for_one_minute():
    # Uç düğüm saniyede 5 kez ekliyor: 45 L/dk ile 60 s -> 45 L
    total = 0.0
    for _ in range(300):
        total = add_delivered(total, 45.0, 0.2)
    assert total == pytest.approx(45.0)
