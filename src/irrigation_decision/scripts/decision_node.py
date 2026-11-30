#!/usr/bin/env python3
"""/weather/forecast -> parsel bazlı su ihtiyacı -> /irrigation/demand. Sorumlu: Kişi A.

Su açığı günde bir güncellenir: aynı gün içinde gelen tahminlerde günün başındaki
açıktan yeniden hesaplanır, yeni gün başlayınca önceki günün sonucu başlangıç olur.
"""
import rospy
from irrigation_msgs.msg import WaterDemand, WaterDemandArray, WeatherForecast

from irrigation_decision.water_balance import compute_demand


def main():
    rospy.init_node("decision_node")
    parcels = rospy.get_param("/irrigation/parcels", [])
    # Sensör olmadığı için başlangıç açığı = oran x RAW (1.0: demoda hemen sulama kararı görülür)
    initial_ratio = rospy.get_param("~initial_deficit_ratio", 1.0)
    pub = rospy.Publisher("/irrigation/demand", WaterDemandArray, queue_size=1, latch=True)

    if not parcels:
        rospy.logwarn("Parsel listesi boş: /irrigation/parcels yüklenmemiş (central.launch ile başlatın)")

    day_start = {}   # parsel -> (tarih, günün başındaki açık)
    last = {}        # parsel -> son hesaplanan açık

    def on_forecast(msg):
        if not msg.dates:
            rospy.logwarn("Boş tahmin geldi, atlanıyor")
            return
        today = msg.dates[0]
        forecast = {"precipitation_mm": list(msg.precipitation_mm), "et0_mm": list(msg.et0_mm)}

        out = WaterDemandArray()
        out.header.stamp = rospy.Time.now()
        for p in parcels:
            pid = p["id"]
            if pid not in day_start:
                day_start[pid] = (today, initial_ratio * p["mad"] * p["taw_mm"])
            elif day_start[pid][0] != today:
                day_start[pid] = (today, last[pid])

            d = compute_demand(p, forecast, {"deficit_mm": day_start[pid][1]})
            last[pid] = d["deficit_mm"]
            out.demands.append(WaterDemand(**d))
            rospy.loginfo("[%s] açık=%.1f mm, eşik=%.1f mm, hacim=%.0f L, ertelendi=%s (%s)",
                          pid, d["deficit_mm"], d["raw_mm"], d["volume_liters"], d["postponed"], d["reason"])
        # TODO(Hafta 3 - A): verilen su (ValveState.delivered_liters) açıktan düşülecek
        pub.publish(out)

    rospy.Subscriber("/weather/forecast", WeatherForecast, on_forecast, queue_size=1)
    rospy.spin()


if __name__ == "__main__":
    main()
