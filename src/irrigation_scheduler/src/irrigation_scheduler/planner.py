"""Hidrolik çizelgeleme. Sorumlu: Kişi B — tasarım Hafta 1, uygulama Hafta 2.

Tasarım: docs/scheduler_tasarim.md

Kısıt: herhangi bir anda açık vanaların toplam debisi <= pump_capacity_lpm.
Amaç:  yüksek öncelikli (deficit/RAW büyük) parseller önce, tüm hacim sulama penceresine sığsın.
Açılar: 30° / 60° / 90° -> debi = max_flow_lpm * (angle / 90)  (C'nin debi modeli ile aynı olmalı)
"""

ALLOWED_ANGLES = (30.0, 60.0, 90.0)


def flow_for_angle(max_flow_lpm, angle_deg):
    """Vana açısına göre debi [L/dk]. İzinli olmayan açıda ValueError."""
    if angle_deg not in ALLOWED_ANGLES:
        raise ValueError("Izinli olmayan aci: " + str(angle_deg))
    return max_flow_lpm * angle_deg / 90.0


def _peak_usage(slots, start, end):
    """[start, end) aralığında pompadan çekilen en yüksek toplam debi.

    Kullanım sadece bir slot başlarken artabilir; bu yüzden aralığın başını ve
    aralık içinde başlayan slotların başlangıçlarını kontrol etmek yeterli.
    """
    points = [start] + [s["start_min"] for s in slots if start < s["start_min"] < end]
    peak = 0.0
    for x in points:
        used = 0.0
        for s in slots:
            if s["start_min"] <= x < s["start_min"] + s["duration_min"]:
                used = used + s["flow_lpm"]
        peak = max(peak, used)
    return peak


def make_plan(demands, parcels, pump_capacity_lpm, window_start, window_end):
    """Öncelik sıralı açgözlü yerleştirme.

    demands:  [{"parcel_id", "volume_liters", "priority", "postponed"}, ...]
    parcels:  [{"id", "max_flow_lpm", ...}, ...]   (parcels.yaml)
    window_start, window_end: gece yarısından itibaren dakika (05:00 -> 300)

    Dönüş: [{"parcel_id", "angle_deg", "start_min", "duration_min",
             "flow_lpm", "planned_volume_liters"}, ...]
    Pencereye sığmayan parsel planda yer almaz (Hafta 3'te karar verilecek).
    """
    max_flow = {}
    for p in parcels:
        max_flow[p["id"]] = p["max_flow_lpm"]

    # 1-2. Ertelenen ve boş istekleri at, kalanları önceliğe göre sırala
    requests = [d for d in demands if not d["postponed"] and d["volume_liters"] > 0]
    requests.sort(key=lambda d: d["priority"], reverse=True)

    slots = []
    for d in requests:
        placed = False
        # 3. Aday zamanlar: pencere başı + her slotun bittiği an
        candidate_times = sorted({window_start} | {s["start_min"] + s["duration_min"] for s in slots})
        for t in candidate_times:
            for angle in (90.0, 60.0, 30.0):
                flow = flow_for_angle(max_flow[d["parcel_id"]], angle)
                duration = d["volume_liters"] / flow
                end = t + duration
                if end > window_end:
                    continue
                if _peak_usage(slots, t, end) + flow <= pump_capacity_lpm:
                    slots.append({
                        "parcel_id": d["parcel_id"],
                        "angle_deg": angle,
                        "start_min": t,
                        "duration_min": duration,
                        "flow_lpm": flow,
                        "planned_volume_liters": d["volume_liters"],
                    })
                    placed = True
                    break
            if placed:
                break
    return slots
