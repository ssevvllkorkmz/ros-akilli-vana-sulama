#!/usr/bin/env python3
import datetime

import rospkg
import rospy
import yaml
from irrigation_msgs.msg import Heartbeat, IrrigationPlan, IrrigationSlot, WaterDemandArray

from irrigation_scheduler.planner import make_plan


def load_config():
    path = rospkg.RosPack().get_path("irrigation_bringup") + "/config/parcels.yaml"
    with open(path) as f:
        return yaml.safe_load(f)


def hhmm_to_min(text):
    h, m = text.split(":")
    return int(h) * 60 + int(m)


def plan_day(end_min):
    now = datetime.datetime.now()
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    if now >= midnight + datetime.timedelta(minutes=end_min):
        midnight += datetime.timedelta(days=1)
    return midnight


def main():
    rospy.init_node("scheduler_node")
    cfg = load_config()
    pump = float(cfg["pump_capacity_lpm"])
    start_min = hhmm_to_min(cfg["irrigation_window"]["start"])
    end_min = hhmm_to_min(cfg["irrigation_window"]["end"])
    parcels = cfg["parcels"]

    plan_pub = rospy.Publisher("/irrigation/plan", IrrigationPlan, queue_size=1, latch=True)
    hb_pub = rospy.Publisher("/irrigation/heartbeat", Heartbeat, queue_size=1)
    seq = [0]
    last_log = [None]


    def on_demand(msg):
        demands = [{"parcel_id": d.parcel_id, "volume_liters": d.volume_liters,
                    "priority": d.priority, "postponed": d.postponed} for d in msg.demands]
        slots = make_plan(demands, parcels, pump, start_min, end_min)
        day = plan_day(end_min)

        plan = IrrigationPlan(pump_capacity_lpm=pump)
        plan.header.stamp = rospy.Time.now()
        lines = []
        for s in slots:
            t = day + datetime.timedelta(minutes=s["start_min"])
            plan.slots.append(IrrigationSlot(
                parcel_id=s["parcel_id"], angle_deg=s["angle_deg"],
                start=rospy.Time.from_sec(t.timestamp()),
                duration=rospy.Duration.from_sec(s["duration_min"] * 60.0),
                flow_lpm=s["flow_lpm"], planned_volume_liters=s["planned_volume_liters"]))
            end = t + datetime.timedelta(minutes=s["duration_min"])
            lines.append("%s-%s %s %.0f derece %.1f L/dk %.0f L" % (
                t.strftime("%H:%M"), end.strftime("%H:%M"), s["parcel_id"],
                s["angle_deg"], s["flow_lpm"], s["planned_volume_liters"]))
        plan_pub.publish(plan)

        if lines != last_log[0]:
            rospy.loginfo("Plan (%d dilim): %s", len(lines), " | ".join(lines) or "bos")
            last_log[0] = lines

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
