"""Uç düğüm mantığı (ROS'tan bağımsız). Sorumlu: Kişi C (fail-safe: D).

- Yalnızca 0/30/60/90° kabul edilir; diğerleri reddedilir (ValueError). Gerekçe: docs/vana_modeli.md §3
- Süreli komut: duration_s > 0 ise süre dolunca vana kendiliğinden kapanır (ValveTarget)
- Debi modeli (Hafta 3): flow = max_flow_lpm * f(angle)
- Fail-safe (Hafta 4): son heartbeat'ten bu yana > timeout_s geçtiyse hedef açı = 0, mode = FAILSAFE
"""
import math

ALLOWED_ANGLES = (0.0, 30.0, 60.0, 90.0)
ANGLE_TOLERANCE_DEG = 1e-6


def deg_to_rad(angle_deg):
    return math.radians(angle_deg)


def rad_to_deg(angle_rad):
    return math.degrees(angle_rad)


def validate_angle(angle_deg):
    """İzinli açıysa float olarak döndürür, değilse ValueError.

    Yuvarlama yapılmaz: 45° gibi bir komut sessizce 30° ya da 60°'ye çevrilirse
    scheduler'ın planladığı debi ile gerçekleşen debi farklı olur (docs/vana_modeli.md §3).
    """
    try:
        angle = float(angle_deg)
    except (TypeError, ValueError):
        raise ValueError("Açı sayı olmalı: %r" % (angle_deg,))
    if math.isnan(angle):
        raise ValueError("Açı NaN olamaz")
    for allowed in ALLOWED_ANGLES:
        if abs(angle - allowed) <= ANGLE_TOLERANCE_DEG:
            return allowed
    raise ValueError("İzinli olmayan açı: %.2f° (izinli: %s)"
                     % (angle, ", ".join("%.0f" % a for a in ALLOWED_ANGLES)))


class ValveTarget:
    """Vananın hedef açısını ve (varsa) komut süresini tutar.

    apply(): yeni komutu doğrular ve uygular. Geçersiz komutta ValueError fırlatır
             ve önceki hedef DEĞİŞMEZ.
    update(): süre dolduysa hedefi 0°'ye çeker; hedef değiştiyse True döner.
    """

    def __init__(self):
        self.angle_deg = 0.0
        self.expires_at = None          # None = süresiz

    def apply(self, angle_deg, duration_s, now_s):
        angle = validate_angle(angle_deg)
        if duration_s is None or duration_s < 0 or math.isnan(duration_s):
            raise ValueError("Süre negatif/NaN olamaz: %r" % (duration_s,))
        self.angle_deg = angle
        self.expires_at = now_s + duration_s if duration_s > 0 and angle > 0 else None
        return self.angle_deg

    def update(self, now_s):
        if self.expires_at is not None and now_s >= self.expires_at:
            self.angle_deg = 0.0
            self.expires_at = None
            return True
        return False

    def remaining_s(self, now_s):
        if self.expires_at is None:
            return None
        return max(0.0, self.expires_at - now_s)


def analyze_step(times_s, positions, target, start=0.0, band=0.02):
    """Adım yanıtı analizi (PID ayarı için).

    times_s, positions: komut anından itibaren örnekler (aynı uzunlukta)
    target: hedef konum, start: başlangıç konumu, band: oturma bandı (0.02 = %2)

    Dönüş: {"rise_time_s", "overshoot_pct", "settling_time_s", "steady_state_error"}
      rise_time_s     : %10 → %90 arası süre (ulaşamadıysa None)
      overshoot_pct   : hedefi aşma yüzdesi (adım büyüklüğüne göre)
      settling_time_s : yanıtın band içinde kaldığı ilk an (oturmadıysa None)
    """
    if len(times_s) != len(positions) or not times_s:
        raise ValueError("times_s ve positions aynı uzunlukta ve boş olmamalı")
    step = target - start
    if step == 0:
        raise ValueError("Adım büyüklüğü sıfır olamaz")
    # normalize: 0 = başlangıç, 1 = hedef
    norm = [(p - start) / step for p in positions]

    def first_time(level):
        for t, y in zip(times_s, norm):
            if y >= level:
                return t
        return None

    t10, t90 = first_time(0.1), first_time(0.9)
    rise = (t90 - t10) if (t10 is not None and t90 is not None) else None

    overshoot = max(0.0, (max(norm) - 1.0) * 100.0)

    settling = None
    for i in range(len(norm)):
        if all(abs(y - 1.0) <= band for y in norm[i:]):
            settling = times_s[i]
            break

    return {
        "rise_time_s": rise,
        "overshoot_pct": overshoot,
        "settling_time_s": settling,
        "steady_state_error": positions[-1] - target,
    }


def should_failsafe(now_s, last_heartbeat_s, timeout_s):
    # TODO(Hafta 4 - D)
    raise NotImplementedError
