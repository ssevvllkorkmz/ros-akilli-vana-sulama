#!/usr/bin/env python3
"""Dijital ikiz: parseller su durumuna göre renklenir, üstlerinde açık/eşik/hacim ve vana açısı yazar.

Girdi : /irrigation/parcels (parametre), /irrigation/demand, /parcel_N/valve/command
Çıktı : /irrigation/markers (RViz MarkerArray)
Renk/yazı kuralları: irrigation_viz/colors.py. Sorumlu: Kişi D.
"""
import rospy
from visualization_msgs.msg import Marker, MarkerArray
from irrigation_msgs.msg import ValveCommand, WaterDemandArray

from irrigation_viz.colors import COLORS, label, status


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


def main():
    rospy.init_node("valve_viz_node")
    parcels = rospy.get_param("/irrigation/parcels", [])
    if not parcels:
        rospy.logwarn("Parsel listesi boş: /irrigation/parcels yüklenmemiş")

    demands = {}   # parsel -> son su ihtiyacı
    angles = {}    # parsel -> son vana komutu (derece)

    def on_demand(msg):
        for d in msg.demands:
            demands[d.parcel_id] = {"deficit_mm": d.deficit_mm, "raw_mm": d.raw_mm,
                                    "volume_liters": d.volume_liters, "postponed": d.postponed}

    def angle_callback(parcel_id):
        def cb(msg):
            angles[parcel_id] = msg.angle_deg
        return cb

    rospy.Subscriber("/irrigation/demand", WaterDemandArray, on_demand, queue_size=1)
    for p in parcels:
        rospy.Subscriber("/%s/valve/command" % p["id"], ValveCommand, angle_callback(p["id"]), queue_size=1)
    pub = rospy.Publisher("/irrigation/markers", MarkerArray, queue_size=1)

    rate = rospy.Rate(2)
    while not rospy.is_shutdown():
        arr = MarkerArray()
        for i, p in enumerate(parcels):
            x, y = p["position"]["x"], p["position"]["y"]
            d = demands.get(p["id"])

            box = new_marker("parcels", i, Marker.CUBE)
            box.pose.position.x, box.pose.position.y, box.pose.position.z = x, y, -0.01
            box.scale.x = box.scale.y = 1.8
            box.scale.z = 0.02
            box.color.r, box.color.g, box.color.b = COLORS[status(d)]
            box.color.a = 0.85

            text = new_marker("labels", i, Marker.TEXT_VIEW_FACING)
            text.pose.position.x, text.pose.position.y, text.pose.position.z = x, y, 0.6
            text.scale.z = 0.15
            text.color.r = text.color.g = text.color.b = text.color.a = 1.0
            text.text = label(p, d, angles.get(p["id"]))

            arr.markers.extend([box, text])
        pub.publish(arr)
        rate.sleep()


if __name__ == "__main__":
    main()
