"""Dijital ikiz renk ve yazı kuralları (ROS'tan bağımsız). Sorumlu: Kişi D.

Parsel rengi, su açığının eşiğe (RAW) oranına göre belirlenir:
  oran < 0.8   -> yeterli (yeşil)
  0.8 - 1.0    -> eşiğe yakın (sarı)
  >= 1.0       -> sulanacak (kırmızı)
  ertelendi    -> mavi (yağmur bekleniyor)
  veri yok     -> toprak rengi
"""

COLORS = {
    "veri_yok": (0.45, 0.30, 0.15),
    "yeterli": (0.20, 0.70, 0.30),
    "yaklasiyor": (0.95, 0.80, 0.20),
    "sulanacak": (0.85, 0.20, 0.15),
    "ertelendi": (0.20, 0.45, 0.90),
}

# RViz yazıları Türkçe karakter gösteremediği için ASCII
LABELS = {
    "veri_yok": "VERI YOK",
    "yeterli": "YETERLI",
    "yaklasiyor": "ESIGE YAKIN",
    "sulanacak": "SULANACAK",
    "ertelendi": "ERTELENDI (yagmur)",
}


def status(demand):
    """demand: deficit_mm, raw_mm, postponed alanları olan dict ya da None."""
    if demand is None:
        return "veri_yok"
    if demand["postponed"]:
        return "ertelendi"
    if demand["raw_mm"] <= 0:
        return "veri_yok"
    ratio = demand["deficit_mm"] / demand["raw_mm"]
    if ratio >= 1.0:
        return "sulanacak"
    if ratio >= 0.8:
        return "yaklasiyor"
    return "yeterli"


def label(parcel, demand, valve_angle=None):
    """Parselin üstünde gösterilecek çok satırlı yazı."""
    lines = ["%s (%s)" % (parcel["id"], parcel.get("crop", "")), LABELS[status(demand)]]
    if demand is not None:
        lines.append("acik %.1f / esik %.1f mm" % (demand["deficit_mm"], demand["raw_mm"]))
        if demand["volume_liters"] > 0:
            lines.append("%.0f L" % demand["volume_liters"])
    if valve_angle is not None:
        lines.append("vana %.0f derece" % valve_angle)
    return "\n".join(lines)
