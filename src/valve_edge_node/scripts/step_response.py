#!/usr/bin/env python3
"""Vana PID ayarı için adım yanıtı testi. Sorumlu: Kişi C.

Kullanım (Gazebo açıkken, UÇ DÜĞÜM OLMADAN: roslaunch irrigation_gazebo field.launch
 — edge_node hedefi 10 Hz yayınladığı için valve_sim.launch ile ölçüm bozulur):
    rosrun valve_edge_node step_response.py _parcel:=parcel_1 _from_deg:=0 _to_deg:=90

1. Vanayı from_deg'e getirir ve oturmasını bekler
2. to_deg komutunu verir, joint_states'i kaydeder
3. Yükselme süresi, aşım ve oturma süresini yazdırır; ~/vana_adim_yaniti.csv dosyasına kaydeder
Hedef (docs/vana_modeli.md §2): aşım < %5, oturma (%2 bandı) < 3 s
"""
import csv
import os

import rospy
from sensor_msgs.msg import JointState
from std_msgs.msg import Float64

from valve_edge_node.valve_logic import analyze_step, deg_to_rad, rad_to_deg


def main():
    rospy.init_node("valve_step_response")
    parcel = rospy.get_param("~parcel", "parcel_1")
    a0 = deg_to_rad(rospy.get_param("~from_deg", 0.0))
    a1 = deg_to_rad(rospy.get_param("~to_deg", 90.0))
    record_s = rospy.get_param("~record_s", 6.0)
    joint = "%s_valve_joint" % parcel

    samples = []
    recording = [False]
    t_cmd = [None]
    latest = [None]

    def on_js(msg):
        if joint not in msg.name:
            return
        pos = msg.position[msg.name.index(joint)]
        latest[0] = pos
        if recording[0]:
            samples.append((rospy.get_time() - t_cmd[0], pos))

    rospy.Subscriber("/%s/joint_states" % parcel, JointState, on_js)
    pub = rospy.Publisher("/%s/valve_position_controller/command" % parcel, Float64, queue_size=1)

    rospy.loginfo("joint_states bekleniyor (%s)...", joint)
    while latest[0] is None and not rospy.is_shutdown():
        rospy.sleep(0.1)

    rospy.loginfo("Başlangıç konumuna gidiliyor: %.0f°", rad_to_deg(a0))
    for _ in range(40):                      # ~4 s
        pub.publish(Float64(a0))
        rospy.sleep(0.1)

    rospy.loginfo("Adım: %.0f° -> %.0f°", rad_to_deg(a0), rad_to_deg(a1))
    t_cmd[0] = rospy.get_time()
    recording[0] = True
    end = t_cmd[0] + record_s
    while rospy.get_time() < end and not rospy.is_shutdown():
        pub.publish(Float64(a1))
        rospy.sleep(0.05)
    recording[0] = False

    if len(samples) < 5:
        rospy.logerr("Yeterli örnek yok (%d). Kontrolcü çalışıyor mu?", len(samples))
        return
    ts, ps = zip(*samples)
    r = analyze_step(list(ts), list(ps), target=a1, start=a0)

    def fmt(v, unit):
        return "ulaşılamadı" if v is None else "%.2f %s" % (v, unit)

    print("\n===== Adım yanıtı: %s %.0f° -> %.0f° =====" % (parcel, rad_to_deg(a0), rad_to_deg(a1)))
    print("Yükselme süresi (%%10-%%90): %s" % fmt(r["rise_time_s"], "s"))
    print("Aşım                     : %.1f %%" % r["overshoot_pct"])
    print("Oturma süresi (%%2)       : %s" % fmt(r["settling_time_s"], "s"))
    print("Kalıcı hata              : %.2f°" % rad_to_deg(r["steady_state_error"]))
    ok = r["overshoot_pct"] < 5.0 and r["settling_time_s"] is not None and r["settling_time_s"] < 3.0
    print("Hedef (aşım<%%5, oturma<3 s): %s\n" % ("✅ SAĞLANDI" if ok else "❌ SAĞLANMADI"))

    path = os.path.expanduser("~/vana_adim_yaniti.csv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t_s", "konum_derece"])
        for t, p in samples:
            w.writerow(["%.3f" % t, "%.2f" % rad_to_deg(p)])
    print("Ham veri: %s" % path)


if __name__ == "__main__":
    main()
