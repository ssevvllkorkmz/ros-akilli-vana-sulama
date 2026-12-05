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
        raise ValueError("izinli olmayan açı: %s" % angle_deg)
    return max_flow_lpm * angle_deg / 90.0


def usage_at(slots, t):
    """t anında açık vanaların toplam debisi [L/dk]."""
    return sum(s["flow_lpm"] for s in slots
               if s["start_min"] <= t < s["start_min"] + s["duration_min"])


def fits(slots, start, end, flow, capacity):
    """[start, end) aralığına flow eklenince pompa kapasitesi aşılmıyor mu?"""
    points = [start] + [s["start_min"] for s in slots if start < s["start_min"] < end]
    return all(usage_at(slots, p) + flow <= capacity + 1e-6 for p in points)

def make_plan(demands, parcels, pump_capacity_lpm, window_start, window_end):
    """Öncelik sıralı açgözlü yerleştirme.

    demands:  [{"parcel_id", "volume_liters", "priority", "postponed"}, ...]
    parcels:  [{"id", "max_flow_lpm", ...}, ...]   (parcels.yaml)
    window_start, window_end: gece yarısından itibaren dakika (05:00 -> 300)

    Dönüş: [{"parcel_id", "angle_deg", "start_min", "duration_min",
             "flow_lpm", "planned_volume_liters"}, ...]
    """

    max_flow = {p["id"]: p["max_flow_lpm"] for p in parcels}
    todo = [d for d in demands if not d["postponed"] and d["volume_liters"] > 0]
    todo.sort(key=lambda d: d["priority"], reverse=True)

    slots = []
    for d in todo:
        times = sorted({window_start} | {s["start_min"] + s["duration_min"] for s in slots})
        placed = False
        for t in times:
            for angle in sorted(ALLOWED_ANGLES, reverse=True):
                flow = flow_for_angle(max_flow[d["parcel_id"]], angle)
                duration = d["volume_liters"] / flow
                if t + duration > window_end + 1e-6:
                    continue
                if fits(slots, t, t + duration, flow, pump_capacity_lpm):
                    slots.append({"parcel_id": d["parcel_id"], "angle_deg": angle,
                                  "start_min": t, "duration_min": duration,
                                  "flow_lpm": flow, "planned_volume_liters": d["volume_liters"]})
                    placed = True
                    break
            if placed:
                break
    return slots
