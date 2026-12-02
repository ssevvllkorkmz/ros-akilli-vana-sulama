#!/usr/bin/env python3
"""Yağış ertelemesi senaryoları (ROS gerektirmez). Sorumlu: Kişi A.

Her parsel tam eşikte (açık = RAW) başlıyor; üç farklı 3 günlük tahminde karar karşılaştırılıyor.
Çalıştırma: python3 src/irrigation_decision/scripts/senaryo.py
"""
import os
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
from irrigation_decision.water_balance import compute_demand, effective_rain  # noqa: E402

PARCELS_YAML = os.path.join(HERE, "..", "..", "irrigation_bringup", "config", "parcels.yaml")

SCENARIOS = [
    ("Kuru (3 gun yagis yok)", [0.0, 0.0, 0.0]),
    ("Yarin yagmur (40 mm, ertesi gun 10 mm)", [0.0, 40.0, 10.0]),
    ("Bugun yagmur (20 mm)", [20.0, 0.0, 0.0]),
]
ET0 = [3.0, 3.0, 3.0]


def main():
    with open(PARCELS_YAML) as f:
        parcels = yaml.safe_load(f)["parcels"]

    for name, precip in SCENARIOS:
        forecast = {"dates": ["gun1", "gun2", "gun3"], "precipitation_mm": precip, "et0_mm": ET0}
        rain48 = effective_rain(precip[1]) + effective_rain(precip[2])
        print("\n=== %s  (ET0 = 3 mm/gun, 48 saatte etkili yagis = %.1f mm) ===" % (name, rain48))
        print("%-10s %-14s %7s %7s %10s   %s" % ("parsel", "bitki", "acik", "esik", "%70 acik", "karar"))
        for p in parcels:
            raw = p["mad"] * p["taw_mm"]
            d = compute_demand(p, forecast, {"deficit_mm": raw})
            if d["postponed"]:
                karar = "ERTELE (yagmur yetecek)"
            elif d["volume_liters"] > 0:
                karar = "SULA %.0f L" % d["volume_liters"]
            else:
                karar = "GEREK YOK"
            print("%-10s %-14s %7.1f %7.1f %10.1f   %s"
                  % (p["id"], p["crop"], d["deficit_mm"], d["raw_mm"], 0.7 * d["deficit_mm"], karar))


if __name__ == "__main__":
    main()
