#!/usr/bin/env python3
"""Dijital ikiz: parsel durumu + sulama planı + vananın gerçek durumu. Sorumlu: Kişi D.

Girdi : /irrigation/parcels (parametre), /irrigation/demand, /irrigation/plan,
        /parcel_N/valve/command, /parcel_N/valve/state
Çıktı : /irrigation/markers (RViz MarkerArray)
"""
import datetime

import rospy
from geometry_msgs.msg import Point
from visualization_msgs.msg import Marker, MarkerArray
from irrigation_msgs.msg import IrrigationPlan, ValveCommand, ValveState, WaterDemandArray

from irrigation_viz.colors import COLORS, LABELS, actual_line, label, plan_line, progress, status
from irrigation_viz.scene import scene_items


def new_marker(ns, idx, mtype):
    m = Marker()
    m.header.frame_id = "world"
    m.header.stamp = rospy.Time.now()
    m.ns = ns
    m.id = idx
    m.type = mtype
    m.action = Marker.ADD
    m.pose.orientation.w = 1.0
    return m


def hhmm(ros_time):
    return datetime.datetime.fromtimestamp(ros_time.to_sec()).strftime("%H:%M")


SCENE_TYPES = {"cube": Marker.CUBE, "cylinder": Marker.CYLINDER, "sphere": Marker.SPHERE,
               "triangles": Marker.TRIANGLE_LIST, "lines": Marker.LINE_STRIP, "spheres": Marker.SPHERE_LIST,
               "text": Marker.TEXT_VIEW_FACING}


def spec_to_marker(spec, idx):
    """scene.py'deki bir sahne öğesini RViz Marker'ına çevirir."""
    m = new_marker(spec["ns"], idx, SCENE_TYPES[spec["type"]])
    m.pose.position.x, m.pose.position.y, m.pose.position.z = spec["pos"]
    m.pose.orientation.w = 1.0
    m.scale.x, m.scale.y, m.scale.z = spec["scale"]
    m.color.r, m.color.g, m.color.b = spec["color"]
    m.color.a = 1.0
    m.points = [Point(*pt) for pt in spec["points"]]
    m.text = spec.get("text", "")
    return m


def main():
    rospy.init_node("valve_viz_node")
    parcels = rospy.get_param("/irrigation/parcels", [])
    if not parcels:
        rospy.logwarn("Parsel listesi bos: /irrigation/parcels yuklenmemis")
    demands = {}
    plans = {}
    angles = {}
    states = {}

    def on_demand(msg):
        for d in msg.demands:
            demands[d.parcel_id] = {"deficit_mm": d.deficit_mm, "raw_mm": d.raw_mm,
                                    "volume_liters": d.volume_liters, "postponed": d.postponed}

    def on_plan(msg):
        plans.clear()
        for s in msg.slots:
            plans[s.parcel_id] = {"start": hhmm(s.start), "end": hhmm(s.start + s.duration),
                                  "angle": s.angle_deg, "volume": s.planned_volume_liters}

    def angle_callback(pid):
        def cb(msg):
            angles[pid] = msg.angle_deg
        return cb

    def state_callback(pid):
        def cb(msg):
            states[pid] = {"angle": msg.current_angle_deg, "flow": msg.flow_lpm,
                           "delivered": msg.delivered_liters,
                           "failsafe": msg.mode == ValveState.MODE_FAILSAFE}
        return cb

    rospy.Subscriber("/irrigation/demand", WaterDemandArray, on_demand, queue_size=1)
    rospy.Subscriber("/irrigation/plan", IrrigationPlan, on_plan, queue_size=1)
    for p in parcels:
        rospy.Subscriber("/%s/valve/command" % p["id"], ValveCommand, angle_callback(p["id"]), queue_size=1)
        rospy.Subscriber("/%s/valve/state" % p["id"], ValveState, state_callback(p["id"]), queue_size=1)
    pub = rospy.Publisher("/irrigation/markers", MarkerArray, queue_size=1)
    rate = rospy.Rate(2)
    while not rospy.is_shutdown():
        arr = MarkerArray()
        for i, p in enumerate(parcels):
            pid = p["id"]
            x, y = p["position"]["x"], p["position"]["y"]
            d, plan, st = demands.get(pid), plans.get(pid), states.get(pid)
            box = new_marker("parcels", i, Marker.CUBE)
            box.pose.position.x, box.pose.position.y, box.pose.position.z = x, y, -0.01
            box.scale.x = box.scale.y = 1.8
            box.scale.z = 0.02
            fs = states.get(pid, {}).get("failsafe", False)
            box.color.r, box.color.g, box.color.b = COLORS["failsafe" if fs else status(d)]
            box.color.a = 0.85
            arr.markers.append(box)
            text = label(p, d, None if st else angles.get(pid))
            if fs:
                text = LABELS["failsafe"] + "\n" + text
            if plan:
                text += "\n" + plan_line(plan["start"], plan["end"], plan["angle"], plan["volume"])
            if st:
                text += "\n" + actual_line(st["angle"], st["flow"], st["delivered"],
                                           plan["volume"] if plan else None)
            txt = new_marker("labels", i, Marker.TEXT_VIEW_FACING)
            txt.pose.position.x, txt.pose.position.y, txt.pose.position.z = x, y, 0.8
            txt.scale.z = 0.13
            txt.color.r = txt.color.g = txt.color.b = txt.color.a = 1.0
            txt.text = text
            arr.markers.append(txt)
            ratio = progress(st["delivered"] if st else 0.0, plan["volume"] if plan else 0.0)
            for ns, r, rgb in (("bar_bg", 1.0, (0.3, 0.3, 0.3)), ("bar", ratio, (0.2, 0.5, 1.0))):
                bar = new_marker(ns, i, Marker.CUBE)
                if not plan:
                    bar.action = Marker.DELETE
                length = max(1.6 * r, 0.001)
                bar.pose.position.x = x - 0.8 + length / 2.0
                bar.pose.position.y, bar.pose.position.z = y - 0.75, 0.03
                bar.scale.x, bar.scale.y = length, 0.12
                bar.scale.z = 0.04 if ns == "bar" else 0.03
                bar.color.r, bar.color.g, bar.color.b = rgb
                bar.color.a = 1.0
                arr.markers.append(bar)
        flows = {pid: s.get("flow", 0.0) for pid, s in states.items()}
        for k, spec in enumerate(scene_items(parcels, flows, float(rospy.get_param("/irrigation/time_scale", 1.0)))):
            arr.markers.append(spec_to_marker(spec, k))
        pub.publish(arr)
        rate.sleep()


if __name__ == "__main__":
    main()
