"""Uç düğüm vana mantığı testleri."""
import math

import pytest

from valve_edge_node.valve_logic import (ALLOWED_ANGLES, ValveTarget, analyze_step,
                                         deg_to_rad, rad_to_deg, validate_angle)


# ---------------- açı dönüşümleri ----------------
@pytest.mark.parametrize("deg,rad", [(0, 0.0), (30, math.pi / 6), (60, math.pi / 3), (90, math.pi / 2)])
def test_deg_to_rad(deg, rad):
    assert deg_to_rad(deg) == pytest.approx(rad)
    assert rad_to_deg(rad) == pytest.approx(deg)


def test_allowed_angles_within_joint_limits():
    # URDF limiti: 0 - pi/2 rad
    for a in ALLOWED_ANGLES:
        assert 0.0 <= deg_to_rad(a) <= math.pi / 2 + 1e-9


# ---------------- validate_angle ----------------
@pytest.mark.parametrize("angle", [0.0, 30.0, 60.0, 90.0])
def test_validate_angle_accepts_allowed(angle):
    assert validate_angle(angle) == angle


def test_validate_angle_accepts_int_and_float_noise():
    assert validate_angle(60) == 60.0
    assert validate_angle(30.0000000001) == 30.0      # float32 mesaj alanı yuvarlaması


@pytest.mark.parametrize("angle", [-10.0, 15.0, 45.0, 95.0, 180.0])
def test_validate_angle_rejects_others(angle):
    # Karar (docs/vana_modeli.md §3): yuvarlama yok, reddet
    with pytest.raises(ValueError):
        validate_angle(angle)


@pytest.mark.parametrize("bad", [float("nan"), "abc", None])
def test_validate_angle_rejects_non_numbers(bad):
    with pytest.raises(ValueError):
        validate_angle(bad)


# ---------------- ValveTarget (süreli komut) ----------------
def test_target_starts_closed():
    v = ValveTarget()
    assert v.angle_deg == 0.0 and v.remaining_s(0.0) is None


def test_open_without_duration_stays_open():
    v = ValveTarget()
    v.apply(60, duration_s=0, now_s=100.0)
    assert v.update(now_s=10_000.0) is False
    assert v.angle_deg == 60.0


def test_duration_closes_valve_when_expired():
    v = ValveTarget()
    v.apply(90, duration_s=30, now_s=100.0)
    assert v.remaining_s(110.0) == pytest.approx(20.0)
    assert v.update(129.9) is False and v.angle_deg == 90.0
    assert v.update(130.0) is True and v.angle_deg == 0.0
    assert v.update(131.0) is False                 # bir kez kapanır


def test_new_command_replaces_timer():
    v = ValveTarget()
    v.apply(90, duration_s=30, now_s=0.0)
    v.apply(30, duration_s=0, now_s=10.0)           # süresiz yeni komut
    assert v.update(100.0) is False and v.angle_deg == 30.0


def test_invalid_command_keeps_previous_target():
    v = ValveTarget()
    v.apply(60, duration_s=0, now_s=0.0)
    with pytest.raises(ValueError):
        v.apply(45, duration_s=0, now_s=1.0)
    assert v.angle_deg == 60.0


@pytest.mark.parametrize("bad", [-1.0, float("nan")])
def test_invalid_duration_rejected(bad):
    v = ValveTarget()
    with pytest.raises(ValueError):
        v.apply(30, duration_s=bad, now_s=0.0)
    assert v.angle_deg == 0.0


def test_close_command_has_no_timer():
    v = ValveTarget()
    v.apply(0, duration_s=50, now_s=0.0)
    assert v.remaining_s(0.0) is None


# ---------------- analyze_step (PID ayarı) ----------------
def first_order(tau, target, dt=0.01, t_end=5.0):
    ts = [i * dt for i in range(int(t_end / dt) + 1)]
    return ts, [target * (1 - math.exp(-t / tau)) for t in ts]


def test_analyze_first_order_response():
    ts, ys = first_order(tau=0.5, target=1.0)
    r = analyze_step(ts, ys, target=1.0)
    assert r["overshoot_pct"] == pytest.approx(0.0)
    assert r["rise_time_s"] == pytest.approx(0.5 * math.log(9), abs=0.02)      # 2.2 τ
    assert r["settling_time_s"] == pytest.approx(0.5 * math.log(50), abs=0.02)  # %2: 3.9 τ


def test_analyze_overshoot():
    ts = [0, 1, 2, 3, 4, 5]
    ys = [0, 0.8, 1.2, 0.99, 1.0, 1.0]
    r = analyze_step(ts, ys, target=1.0)
    assert r["overshoot_pct"] == pytest.approx(20.0)
    assert r["settling_time_s"] == 3


def test_analyze_not_settled():
    r = analyze_step([0, 1, 2], [0, 0.5, 0.7], target=1.0)
    assert r["settling_time_s"] is None
    assert r["steady_state_error"] == pytest.approx(-0.3)


def test_analyze_downward_step():
    ts, ys = first_order(tau=0.2, target=1.0)
    down = [1.0 - y for y in ys]                     # 1 -> 0
    r = analyze_step(ts, down, target=0.0, start=1.0)
    assert r["overshoot_pct"] == pytest.approx(0.0)
    assert r["settling_time_s"] is not None


def test_analyze_rejects_bad_input():
    with pytest.raises(ValueError):
        analyze_step([0, 1], [0], target=1.0)
    with pytest.raises(ValueError):
        analyze_step([0], [0], target=0.0)
