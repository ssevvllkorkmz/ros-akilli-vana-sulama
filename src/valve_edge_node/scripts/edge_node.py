#!/usr/bin/env python3
"""Parsel uç düğümü. Kendi namespace'inde çalışır (ör. /parcel_1). Sorumlu: Kişi C.

Girdi : valve/command (ValveCommand, derece), joint_states (Gazebo eklem açısı)
Çıktı : valve_position_controller/command (Float64, radyan)
        valve/state (ValveState, 5 Hz): hedef/anlık açı, anlık debi, bu sulamada verilen su
Gazebo yoksa (1 s joint_states gelmezse) vananın hedef açıya ulaştığı kabul edilir.
"""
import math

import rospy
from sensor_msgs.msg import JointState
from std_msgs.msg import Float64
from irrigation_msgs.msg import Heartbeat, ValveCommand, ValveState

from valve_edge_node.valve_logic import (add_delivered, deg_to_rad, flow_from_angle,
                                         should_failsafe, validate_angle)
STATE_RATE_HZ = 5.0
JOINT_TIMEOUT_S = 1.0


def find_max_flow(parcel_id):



    for p in rospy.get_param("/irrigation/parcels", []):
        if p["id"] == parcel_id:
            return float(p["max_flow_lpm"])
    rospy.logwarn("[%s] parcels.yaml'da bulunamadı, en yüksek debi 60 L/dk kabul edildi", parcel_id)
    return 60.0


def main():
    rospy.init_node("valve_edge_node")
    parcel_id = rospy.get_param("~parcel_id", rospy.get_namespace().strip("/") or "parcel_1")
    joint_name = "%s_valve_joint" % parcel_id
    max_flow = find_max_flow(parcel_id)
    hb_timeout = rospy.get_param("~heartbeat_timeout_s", 3.0)
    time_scale = float(rospy.get_param("/irrigation/time_scale", 1.0))  # demo hızlandırma

    ctrl_pub = rospy.Publisher("valve_position_controller/command", Float64, queue_size=1, latch=True)
    state_pub = rospy.Publisher("valve/state", ValveState, queue_size=1)

    s = {"target": 0.0, "current": 0.0, "joint_time": None,
         "delivered": 0.0, "last_time": rospy.get_time(), "sim_warned": False,
         "last_hb": rospy.get_time(), "failsafe": False}

    def on_command(cmd):
        if cmd.parcel_id and cmd.parcel_id != parcel_id:
            return







        if s["failsafe"]:
            rospy.logwarn("[%s] Fail-safe modunda, komut yok sayıldı", parcel_id)
            return
        rospy.loginfo("[%s] Vana komutu: %.0f°", parcel_id, cmd.angle_deg)
        try:
            angle = validate_angle(cmd.angle_deg)
        except ValueError as err:
            rospy.logwarn("[%s] Komut reddedildi: %s", parcel_id, err)
            return
        if angle > 0 and s["target"] == 0:
            s["delivered"] = 0.0          # yeni sulama başlıyor
        s["target"] = angle
        ctrl_pub.publish(Float64(deg_to_rad(angle)))

    def on_joint_states(msg):
        if joint_name in msg.name:
            s["current"] = math.degrees(msg.position[msg.name.index(joint_name)])
            s["joint_time"] = rospy.get_time()

    def on_timer(_event):
        now = rospy.get_time()
        dt = now - s["last_time"]
        s["last_time"] = now








        fs = should_failsafe(now, s["last_hb"], hb_timeout)
        if fs and not s["failsafe"]:
            rospy.logwarn("[%s] FAIL-SAFE: %.1f s heartbeat yok, vana kapatılıyor", parcel_id, hb_timeout)
            s["target"] = 0.0
            ctrl_pub.publish(Float64(0.0))
        elif not fs and s["failsafe"]:
            rospy.loginfo("[%s] Heartbeat geri geldi, normal mod (vana yeni komuta kadar kapalı)", parcel_id)
        s["failsafe"] = fs

        gazebo_ok = s["joint_time"] is not None and now - s["joint_time"] < JOINT_TIMEOUT_S
        if not gazebo_ok:
            s["current"] = s["target"]
            if not s["sim_warned"]:
                rospy.loginfo("[%s] Gazebo eklem bilgisi yok, vana hedef açıda kabul ediliyor", parcel_id)
                s["sim_warned"] = True

        flow = flow_from_angle(max_flow, s["current"])
        s["delivered"] = add_delivered(s["delivered"], flow, dt * time_scale)

        st = ValveState()
        st.header.stamp = rospy.Time.now()
        st.parcel_id = parcel_id
        st.target_angle_deg = s["target"]
        st.current_angle_deg = s["current"]
        st.flow_lpm = flow
        st.delivered_liters = s["delivered"]
        st.mode = ValveState.MODE_FAILSAFE if s["failsafe"] else ValveState.MODE_NORMAL
        state_pub.publish(st)

    def on_heartbeat(_hb):
        s["last_hb"] = rospy.get_time()
    rospy.Subscriber("valve/command", ValveCommand, on_command, queue_size=5)
    rospy.Subscriber("joint_states", JointState, on_joint_states, queue_size=1)
    rospy.Subscriber("/irrigation/heartbeat", Heartbeat, on_heartbeat, queue_size=1)
    rospy.Timer(rospy.Duration(1.0 / STATE_RATE_HZ), on_timer)
    rospy.loginfo("[%s] uç düğüm hazır (en yüksek debi %.0f L/dk)", parcel_id, max_flow)
    rospy.spin()


if __name__ == "__main__":
    main()
