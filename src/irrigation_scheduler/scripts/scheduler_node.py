#!/usr/bin/env python3
"""/irrigation/demand -> sulama planı -> /irrigation/plan. Sorumlu: Kişi B.

Ayrıca /irrigation/heartbeat yayınlar (uç düğümlerin fail-safe sinyali).
Planın zamanı gelince vanalara komut gönderme: Hafta 3.
"""
import datetime

import rospy
from irrigation_msgs.msg import Heartbeat, IrrigationPlan, IrrigationSlot, WaterDemandArray

from irrigation_scheduler.planner import make_plan


def hhmm_to_min(text):
    """'05:00' -> 300"""
    h, m = text.split(":")
    return int(h) * 60 + int(m)


def min_to_hhmm(minutes):
    """300 -> '05:00'"""
    minutes = int(round(minutes))
    return "%02d:%02d" % (minutes // 60, minutes % 60)


def main():
    rospy.init_node("scheduler_node")
    parcels = rospy.get_param("/irrigation/parcels", [])
    pump = rospy.get_param("/irrigation/pump_capacity_lpm", 120.0)
    window = rospy.get_param("/irrigation/irrigation_window", {"start": "05:00", "end": "09:00"})
    w_start, w_end = hhmm_to_min(window["start"]), hhmm_to_min(window["end"])

    plan_pub = rospy.Publisher("/irrigation/plan", IrrigationPlan, queue_size=1, latch=True)
    hb_pub = rospy.Publisher("/irrigation/heartbeat", Heartbeat, queue_size=1)
    seq = [0]

    def on_demand(msg):
        demands = [{"parcel_id": d.parcel_id, "volume_liters": d.volume_liters,
                    "priority": d.priority, "postponed": d.postponed} for d in msg.demands]
        slots = make_plan(demands, parcels, pump, w_start, w_end)

        midnight = datetime.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
        plan = IrrigationPlan()
        plan.header.stamp = rospy.Time.now()
        plan.pump_capacity_lpm = pump
        rospy.loginfo("Sulama planı (pompa %.0f L/dk, pencere %s-%s):", pump, window["start"], window["end"])
        for s in slots:
            slot = IrrigationSlot()
            slot.parcel_id = s["parcel_id"]
            slot.angle_deg = s["angle_deg"]
            slot.start = rospy.Time.from_sec(midnight + s["start_min"] * 60)
            slot.duration = rospy.Duration.from_sec(s["duration_min"] * 60)
            slot.flow_lpm = s["flow_lpm"]
            slot.planned_volume_liters = s["planned_volume_liters"]
            plan.slots.append(slot)
            rospy.loginfo("  %s-%s  %s  %.0f°  %.1f L/dk  %.0f L",
                          min_to_hhmm(s["start_min"]), min_to_hhmm(s["start_min"] + s["duration_min"]),
                          s["parcel_id"], s["angle_deg"], s["flow_lpm"], s["planned_volume_liters"])

        planned = {s["parcel_id"] for s in slots}
        for d in demands:
            if d["postponed"]:
                rospy.loginfo("  %s: ertelendi (yağmur bekleniyor)", d["parcel_id"])
            elif d["volume_liters"] > 0 and d["parcel_id"] not in planned:
                rospy.logwarn("  %s: %.0f L pencereye sığmadı (Hafta 3'te karar verilecek)",
                              d["parcel_id"], d["volume_liters"])
        plan_pub.publish(plan)

    def heartbeat(_event):
        hb = Heartbeat(source="scheduler_node", seq=seq[0])
        hb.header.stamp = rospy.Time.now()
        hb_pub.publish(hb)
        seq[0] += 1

    rospy.Subscriber("/irrigation/demand", WaterDemandArray, on_demand, queue_size=1)
    rospy.Timer(rospy.Duration(0.5), heartbeat)
    rospy.spin()


if __name__ == "__main__":
    main()
