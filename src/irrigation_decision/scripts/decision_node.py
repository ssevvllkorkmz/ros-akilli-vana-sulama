#!/usr/bin/env python3
"""/weather/forecast + /parcel_N/valve/state -> parsel bazlı su ihtiyacı -> /irrigation/demand.
Sorumlu: Kişi A.

- Su açığı günde bir güncellenir: aynı gün içinde günün başındaki açıktan yeniden hesaplanır.
- Hafta 3: vanaların verdiği su (ValveState.delivered_liters) mm'ye çevrilip açıktan düşülür;
  yeni su geldiğinde ihtiyaç 5 s içinde yeniden yayınlanır.
"""
import rospy
from irrigation_msgs.msg import ValveState, WaterDemand, WaterDemandArray, WeatherForecast

from irrigation_decision.water_balance import compute_demand, delivered_increase, liters_to_mm


def main():
    rospy.init_node("decision_node")
    parcels = rospy.get_param("/irrigation/parcels", [])
    # Sensör olmadığı için başlangıç açığı = oran x RAW (1.0: demoda hemen sulama kararı görülür)
    initial_ratio = rospy.get_param("~initial_deficit_ratio", 1.0)
    pub = rospy.Publisher("/irrigation/demand", WaterDemandArray, queue_size=1, latch=True)
    max_age_s = rospy.get_param("~max_forecast_age_h", 48.0) * 3600.0
    if not parcels:
        rospy.logwarn("Parsel listesi boş: /irrigation/parcels yüklenmemiş (central.launch ile başlatın)")

    area = {p["id"]: p["area_m2"] for p in parcels}
    day_start = {}                                 # parsel -> (tarih, günün başındaki açık)
    last = {}                                      # parsel -> son hesaplanan açık
    irrigated_mm = {p["id"]: 0.0 for p in parcels}  # parsel -> bugün verilen su [mm]
    last_delivered = {}                            # parsel -> son okunan delivered_liters
    logged = {}                                    # parsel -> son loglanan (açık mm, ertelendi)
    s = {"forecast": None, "dirty": False}

    def forecast_too_old():
        return (rospy.Time.now() - s["forecast"].header.stamp).to_sec() > max_age_s

    def compute_and_publish():
        if forecast_too_old():
            rospy.logwarn_throttle(60, "Güvenli mod: tahmin %.0f saatten eski, sulama planlanmıyor",
                                   max_age_s / 3600.0)
            empty = WaterDemandArray()
            empty.header.stamp = rospy.Time.now()
            pub.publish(empty)
            return
        msg = s["forecast"]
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
                irrigated_mm[pid] = 0.0            # dünün suyu dünkü açığa işlendi

            d = compute_demand(p, forecast, {"deficit_mm": day_start[pid][1],
                                             "irrigation_mm": irrigated_mm[pid]})
            last[pid] = d["deficit_mm"]
            out.demands.append(WaterDemand(**d))
            key = (round(d["deficit_mm"]), d["postponed"])
            if logged.get(pid) == key:
                continue
            logged[pid] = key
            rospy.loginfo("[%s] açık=%.1f mm (bugün verilen %.1f mm), eşik=%.1f mm, hacim=%.0f L, ertelendi=%s (%s)",
                          pid, d["deficit_mm"], irrigated_mm[pid], d["raw_mm"], d["volume_liters"],
                          d["postponed"], d["reason"])
        pub.publish(out)

    def on_forecast(msg):
        if not msg.dates:
            rospy.logwarn("Boş tahmin geldi, atlanıyor")
            return
        s["forecast"] = msg
        compute_and_publish()

    def valve_state_callback(pid):
        def cb(msg):
            if pid not in last_delivered:        # ilk mesaj: sadece başlangıç noktası
                last_delivered[pid] = msg.delivered_liters
                return
            added = delivered_increase(last_delivered[pid], msg.delivered_liters)
            last_delivered[pid] = msg.delivered_liters
            if added > 0:
                irrigated_mm[pid] += liters_to_mm(added, area[pid])
                s["dirty"] = True
        return cb

    def on_timer(_event):
        if s["forecast"] is not None and (s["dirty"] or forecast_too_old()):
            s["dirty"] = False
            compute_and_publish()

    rospy.Subscriber("/weather/forecast", WeatherForecast, on_forecast, queue_size=1)
    for p in parcels:
        rospy.Subscriber("/%s/valve/state" % p["id"], ValveState, valve_state_callback(p["id"]), queue_size=10)
    rospy.Timer(rospy.Duration(5.0), on_timer)
    rospy.spin()


if __name__ == "__main__":
    main()
