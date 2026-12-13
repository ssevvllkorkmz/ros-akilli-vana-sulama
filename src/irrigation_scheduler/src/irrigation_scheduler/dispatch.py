"""Plan dilimlerini zamanında vana komutlarına çevirir """


def step(slots, now, active):
    """Bu anda gönderilmesi gereken vana komutları.

    slots:  [{"parcel_id", "angle_deg", "start_s", "end_s"}, ...]  zamanlar saniye
    now:    şu anki zaman [s]
    active: {parcel_id: angle_deg}  açık vanalar; fonksiyon bunu günceller
    Dönüş:  [(parcel_id, angle_deg, duration_s), ...]  açı 0 = kapat
    """
    current = {}
    for s in slots:
        if s["start_s"] <= now < s["end_s"]:
            current[s["parcel_id"]] = s

    commands = []
    for pid in list(active):
        if pid not in current:
            commands.append((pid, 0.0, 0.0))
            del active[pid]

    for pid, s in current.items():
        if active.get(pid) != s["angle_deg"]:
            commands.append((pid, s["angle_deg"], s["end_s"] - now))
            active[pid] = s["angle_deg"]
    return commands


def reconcile(active, pid, reported_angle, normal_mode):
    """Uç düğümün bildirdiği hedef açı merkezin bildiğinden farklıysa (ör. fail-safe sonrası 0°)
    vanayı active'ten çıkarır; step() bir sonraki adımda komutu yeniden gönderir.
    Fail-safe sürerken (normal_mode=False) hiçbir şey yapmaz. Dönüş: çıkarıldıysa True."""
    if normal_mode and pid in active and abs(active[pid] - reported_angle) > 0.5:
        del active[pid]
        return True
    return False


def volume_reached(delivered_liters, planned_liters, tol=1.0):
    """Uç düğümün bildirdiği verilen su, planlanan miktara ulaştı mı?"""
    return planned_liters > 0 and delivered_liters >= planned_liters - tol
