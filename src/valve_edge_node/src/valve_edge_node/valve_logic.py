"""Uç düğüm mantığı (ROS'tan bağımsız). Sorumlu: Kişi C (fail-safe: D).

- Yalnızca 0/30/60/90° kabul edilir; diğerleri reddedilir (ValueError). Gerekçe: docs/vana_modeli.md §3
- Debi modeli (Hafta 3): flow = max_flow_lpm * f(angle)
- Fail-safe (Hafta 4): son heartbeat'ten bu yana > timeout_s geçtiyse hedef açı = 0, mode = FAILSAFE
"""
import math

ALLOWED_ANGLES = (0.0, 30.0, 60.0, 90.0)


def deg_to_rad(angle_deg):
    return math.radians(angle_deg)


def validate_angle(angle_deg):
    """İzinli açıysa float olarak döndürür, değilse ValueError."""
    if angle_deg in ALLOWED_ANGLES:
        return float(angle_deg)
    raise ValueError("Izinli olmayan aci: " + str(angle_deg))


def should_failsafe(now_s, last_heartbeat_s, timeout_s):
    """Son heartbeat'ten bu yana timeout_s'den fazla geçtiyse ya da hiç gelmediyse True."""
    if last_heartbeat_s is None:
        return True
    return now_s - last_heartbeat_s > timeout_s


def flow_from_angle(max_flow_lpm, angle_deg):
    """Vananın anlık açısına göre debi [L/dk]. Açı 0-90 arasına kırpılır.

    Doğrusal model (Dilan'ın planner.flow_for_angle ile aynı): debi = max_debi * açı / 90.
    Vana dönerken ara açılarda (ör. 45°) da çalışır.
    """
    angle = min(max(angle_deg, 0.0), 90.0)
    return max_flow_lpm * angle / 90.0


def add_delivered(total_liters, flow_lpm, dt_s):
    """dt_s saniye boyunca flow_lpm debiyle verilen suyu toplama ekler [L]."""
    if dt_s <= 0:
        return total_liters
    return total_liters + flow_lpm * dt_s / 60.0
