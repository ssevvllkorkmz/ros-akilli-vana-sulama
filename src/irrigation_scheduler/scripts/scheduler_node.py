#!/usr/bin/env python3
import datetime
import rospy
from irrigation_msgs.msg import (Heartbeat, IrrigationPlan, IrrigationSlot, ValveCommand,
                                 ValveState, WaterDemandArray)

from irrigation_scheduler.dispatch import reconcile, step, volume_reached
from irrigation_scheduler.planner import make_plan


def load_config():
    """parcels.yaml, central.launch tarafından /irrigation altına yüklenir."""
    return rospy.get_param("/irrigation")

def hhmm_to_min(text):
    """'05:00' -> 300"""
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

    start_now = rospy.get_param("~start_now", False)
    anchor = datetime.datetime.now() - datetime.timedelta(minutes=start_min)

    def day():
        return anchor if start_now else plan_day(end_min)

    plan_pub = rospy.Publisher("/irrigation/plan", IrrigationPlan, queue_size=1, latch=True)
    hb_pub = rospy.Publisher("/irrigation/heartbeat", Heartbeat, queue_size=1)
    cmd_pubs = {p["id"]: rospy.Publisher("/%s/valve/command" % p["id"], ValveCommand,
                                         queue_size=1, latch=True)
                for p in parcels}
    seq = [0]
    last_log = [None]
    timed = []
    active = {}
    sent_at = {}    # son komutun zamanı {parcel_id: s}


    def on_demand(msg):
        d0 = day()
        now = datetime.datetime.now()
        win_start = d0 + datetime.timedelta(minutes=start_min)
        win_end = d0 + datetime.timedelta(minutes=end_min)
        if not msg.demands and timed:
            timed[:] = []
            plan_pub.publish(IrrigationPlan(pump_capacity_lpm=pump))
            rospy.logwarn("Bos ihtiyac listesi (guvenli mod): plan iptal edildi")
            return
        if win_start <= now < win_end and timed:
            return  # pencere başladı, plan donduruldu

        demands = [{"parcel_id": d.parcel_id, "volume_liters": d.volume_liters,
                    "priority": d.priority, "postponed": d.postponed} for d in msg.demands]
        slots = make_plan(demands, parcels, pump, start_min, end_min)

        plan = IrrigationPlan(pump_capacity_lpm=pump)
        plan.header.stamp = rospy.Time.now()
        lines = []
        new_timed = []
        for s in slots:
            t = d0 + datetime.timedelta(minutes=s["start_min"])
            end = t + datetime.timedelta(minutes=s["duration_min"])
            plan.slots.append(IrrigationSlot(
                parcel_id=s["parcel_id"], angle_deg=s["angle_deg"],
                start=rospy.Time.from_sec(t.timestamp()),
                duration=rospy.Duration.from_sec(s["duration_min"] * 60.0),
                flow_lpm=s["flow_lpm"], planned_volume_liters=s["planned_volume_liters"]))
            new_timed.append({"parcel_id": s["parcel_id"], "angle_deg": s["angle_deg"],
                              "start_s": t.timestamp(), "end_s": end.timestamp(),
                              "volume": s["planned_volume_liters"]})
            lines.append("%s-%s %s %.0f derece %.1f L/dk %.0f L" % (
                t.strftime("%H:%M"), end.strftime("%H:%M"), s["parcel_id"],
                s["angle_deg"], s["flow_lpm"], s["planned_volume_liters"]))
        plan_pub.publish(plan)
        timed[:] = new_timed

        if lines != last_log[0]:
            rospy.loginfo("Plan (%d dilim): %s", len(lines), " | ".join(lines) or "bos")
            last_log[0] = lines


    def dispatch(_event):
        now_s = datetime.datetime.now().timestamp()
        for pid, angle, dur in step(timed, now_s, active):
            cmd = ValveCommand(parcel_id=pid, angle_deg=angle, duration_s=dur)
            cmd.header.stamp = rospy.Time.now()
            cmd_pubs[pid].publish(cmd)
            sent_at[pid] = now_s
            rospy.loginfo("Vana komutu: %s -> %.0f derece (%.0f s)", pid, angle, dur)

    def on_state(msg):
        if datetime.datetime.now().timestamp() - sent_at.get(msg.parcel_id, 0.0) < 2.0:
            return  # komut yeni gönderildi, uç düğüm henüz güncellemedi
        slot = next((t for t in timed if t["parcel_id"] == msg.parcel_id), None)
        if msg.parcel_id in active and slot and volume_reached(msg.delivered_liters, slot["volume"]):
            timed[:] = [t for t in timed if t["parcel_id"] != msg.parcel_id]
            rospy.loginfo("%s: planlanan %.0f L verildi, vana kapatılacak", msg.parcel_id, slot["volume"])
            return
        normal = msg.mode == ValveState.MODE_NORMAL
        if reconcile(active, msg.parcel_id, msg.target_angle_deg, normal):
            rospy.logwarn("%s vanası %.0f° bildiriyor, komut yeniden gönderilecek",
                          msg.parcel_id, msg.target_angle_deg)

    def heartbeat(_event):
        hb = Heartbeat(source="scheduler_node", seq=seq[0])
        hb.header.stamp = rospy.Time.now()
        hb_pub.publish(hb)
        seq[0] += 1

    rospy.Subscriber("/irrigation/demand", WaterDemandArray, on_demand, queue_size=1)
    for p in parcels:
        rospy.Subscriber("/%s/valve/state" % p["id"], ValveState, on_state, queue_size=1)
    rospy.Timer(rospy.Duration(0.5), heartbeat)
    rospy.Timer(rospy.Duration(1.0), dispatch)
    rospy.spin()


if __name__ == "__main__":
    main()
