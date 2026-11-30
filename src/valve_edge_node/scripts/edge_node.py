#!/usr/bin/env python3
"""Parsel uç düğümü. Kendi namespace'inde çalışır (ör. /parcel_1). Sorumlu: Kişi C.

Girdi : valve/command (irrigation_msgs/ValveCommand, derece)
Çıktı : valve_position_controller/command (std_msgs/Float64, radyan) -> Gazebo / gerçek motor

- Açı doğrulaması: yalnızca 0/30/60/90°; geçersiz komut loglanır, vana önceki hedefte kalır
- Süreli komut: duration_s > 0 ise süre dolunca vana 0°'ye kapanır
- Hedef, kontrolcüye 10 Hz ile tekrar yayınlanır: kontrolcü düğümü sonradan başlasa da
  (ör. Gazebo yavaş açılırsa) son hedefi alır
- ValveState yayını Hafta 3, heartbeat fail-safe Hafta 4 (D)
"""
import rospy
from std_msgs.msg import Float64
from irrigation_msgs.msg import Heartbeat, ValveCommand, ValveState

from valve_edge_node.valve_logic import ValveTarget, deg_to_rad


class EdgeNode:
    def __init__(self):
        self.parcel_id = rospy.get_param("~parcel_id", rospy.get_namespace().strip("/") or "parcel_1")
        self.target = ValveTarget()
        self.ctrl_pub = rospy.Publisher("valve_position_controller/command", Float64, queue_size=1)
        self.state_pub = rospy.Publisher("valve/state", ValveState, queue_size=1)  # Hafta 3

        rospy.Subscriber("valve/command", ValveCommand, self.on_command, queue_size=5)
        rospy.Subscriber("/irrigation/heartbeat", Heartbeat, self.on_heartbeat, queue_size=1)
        rospy.Timer(rospy.Duration(1.0 / rospy.get_param("~publish_rate_hz", 10.0)), self.on_timer)
        rospy.loginfo("[%s] uç düğüm hazır, vana kapalı (0°)", self.parcel_id)

    def on_command(self, cmd):
        if cmd.parcel_id and cmd.parcel_id != self.parcel_id:
            rospy.logwarn("[%s] başka parsele ait komut yok sayıldı: %s", self.parcel_id, cmd.parcel_id)
            return
        now = rospy.get_time()
        try:
            angle = self.target.apply(cmd.angle_deg, cmd.duration_s, now)
        except ValueError as err:
            rospy.logwarn("[%s] komut reddedildi: %s — vana %.0f°'de kalıyor",
                          self.parcel_id, err, self.target.angle_deg)
            return
        remaining = self.target.remaining_s(now)
        if remaining is None:
            rospy.loginfo("[%s] vana -> %.0f°", self.parcel_id, angle)
        else:
            rospy.loginfo("[%s] vana -> %.0f° (%.0f s sonra kapanacak)", self.parcel_id, angle, remaining)
        self.publish_target()

    def on_timer(self, _event):
        if self.target.update(rospy.get_time()):
            rospy.loginfo("[%s] süre doldu, vana kapatıldı (0°)", self.parcel_id)
        self.publish_target()

    def publish_target(self):
        self.ctrl_pub.publish(Float64(deg_to_rad(self.target.angle_deg)))

    def on_heartbeat(self, _hb):
        pass  # TODO(Hafta 4 - D): son heartbeat zamanını sakla, on_timer'da should_failsafe kontrolü


def main():
    rospy.init_node("valve_edge_node")
    EdgeNode()
    rospy.spin()


if __name__ == "__main__":
    main()
