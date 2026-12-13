#!/usr/bin/env python3
"""Rapor grafikleri: deney_kaydet.sh ile kaydedilen rosbag dosyasından GERÇEK verilerle grafik ve ölçüm tablosu üretir.

Kullanım (repo kökünden):
    python3 tools/deney/grafik_ciz.py ~/deney_kayit.bag docs/deney

Üretilenler: g1_su_acigi.png, g2_pompa_debisi.png, g3_vana_acisi.png, g4_failsafe.png, g5_plan.png, metrikler.md
Zaman ekseni kaydın başından itibaren gerçek saniyedir; hızlandırılmış demoda (x60) 1 s, 1 dk simülasyona karşılık gelir.
"""
import math
import os
import statistics
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PARCELS = ["parcel_1", "parcel_2", "parcel_3", "parcel_4"]
NAMES = {"parcel_1": "parcel_1 (domates)", "parcel_2": "parcel_2 (mısır)",
         "parcel_3": "parcel_3 (biber)", "parcel_4": "parcel_4 (şeker pancarı)"}
COLORS = {"parcel_1": "#d62728", "parcel_2": "#ff7f0e", "parcel_3": "#2ca02c", "parcel_4": "#1f77b4"}
PUMP_LPM = 120.0
HB_GAP_S = 1.0          # heartbeat 2 Hz; 1 s'den uzun boşluk = kesinti
FLOW_ON = 0.5


# ---------------------------------------------------------------- veri okuma
def load_bag(path):
    """rosbag'ı düz Python verisine çevirir (grafik fonksiyonları ROS'a bağlı değil)."""
    import rosbag
    d = {"demand": [], "plan": None, "hb": [], "state": {p: [] for p in PARCELS},
         "cmd": {p: [] for p in PARCELS}, "joint": {p: [] for p in PARCELS}}
    t0 = None
    with rosbag.Bag(path) as bag:
        for topic, msg, t in bag.read_messages():
            ts = t.to_sec()
            t0 = ts if t0 is None else t0
            ts -= t0
            if topic == "/irrigation/demand":
                d["demand"].append((ts, {x.parcel_id: (x.deficit_mm, x.raw_mm) for x in msg.demands}))
            elif topic == "/irrigation/plan" and msg.slots and d["plan"] is None:
                d["plan"] = [(s.parcel_id, s.start.to_sec(), s.duration.to_sec(), s.angle_deg, s.flow_lpm,
                              s.planned_volume_liters) for s in msg.slots]
            elif topic == "/irrigation/heartbeat":
                d["hb"].append(ts)
            else:
                pid = topic.split("/")[1]
                if pid not in PARCELS:
                    continue
                if topic.endswith("valve/state"):
                    d["state"][pid].append((ts, msg.current_angle_deg, msg.flow_lpm,
                                            msg.mode == msg.MODE_FAILSAFE, msg.target_angle_deg))
                elif topic.endswith("valve/command"):
                    d["cmd"][pid].append((ts, msg.angle_deg))
                elif topic.endswith("joint_states") and msg.position:
                    d["joint"][pid].append((ts, math.degrees(msg.position[0])))
    return d


# ---------------------------------------------------------------- ölçümler
def outages(hb):
    """Heartbeat boşlukları: [(kesinti_baslangici, kesinti_sonu)]."""
    return [(a, b) for a, b in zip(hb, hb[1:]) if b - a > HB_GAP_S]


def failsafe_times(d):
    """Her kesinti için: tüm vanaların FAILSAFE'e geçme süresi ve açık vanaların yeniden açılma süresi."""
    rows = []
    for a, b in outages(d["hb"]):
        resp, rec = [], []
        for pid in PARCELS:
            st = d["state"][pid]
            fs = next((t for t, _, _, f, _ in st if t > a and f), None)
            if fs is not None and fs < b + 1.0:
                resp.append(fs - a)
            was_open = any(fl > FLOW_ON for t, _, fl, _, _ in st if a - 2.0 < t <= a)
            if was_open:
                re = next((t for t, _, fl, f, _ in st if t > b and not f and fl > FLOW_ON), None)
                if re is not None:
                    rec.append(re - b)
        rows.append({"start": a, "gap": b - a,
                     "response": max(resp) if resp else None,
                     "recovery": max(rec) if rec else None, "n_valves": len(resp)})
    return rows


def step_metrics(series, t_cmd, target, window=6.0):
    """Vana açısı adım yanıtı. Ölçüm, vananın komuttan sonra gerçekten hareket etmeye başladığı andan başlar.
    Dönüş: gecikme (komut -> hareket), yükselme (%10-%90), aşım, oturma (±2°) süreleri."""
    after = [(t, a) for t, a in series if t >= t_cmd]
    if len(after) < 5 or target <= 0:
        return None
    a0 = after[0][1]
    span = target - a0
    if span <= 1.0:
        return None
    t_move = next((t for t, a in after if a > a0 + 1.0), None)
    if t_move is None:
        return None
    pts = [(t - t_move, a) for t, a in after if t_move - 0.5 <= t <= t_move + window]
    t10 = next((t for t, a in pts if a >= a0 + 0.1 * span), None)
    t90 = next((t for t, a in pts if a >= a0 + 0.9 * span), None)
    peak = max(a for _, a in pts)
    settle = None
    for i, (t, a) in enumerate(pts):
        if all(abs(x - target) <= 2.0 for _, x in pts[i:]):
            settle = t
            break
    return {"delay": t_move - t_cmd,
            "rise": (t90 - t10) if (t10 is not None and t90 is not None) else None,
            "overshoot": max(0.0, (peak - target) / span * 100.0),
            "settle": settle, "pts": pts, "target": target}


def first_steps(d):
    """Her parsel için vananın gerçekten hareket ettiği ilk açma komutu ve Gazebo eklem açısından adım yanıtı."""
    out = {}
    for pid in PARCELS:
        if not d["joint"][pid]:
            continue
        for t_cmd, angle in d["cmd"][pid]:
            if angle <= 0:
                continue
            m = step_metrics(d["joint"][pid], t_cmd, angle)
            if m:
                out[pid] = m
                break
    return out


def pump_series(d, step=0.5):
    """Toplam pompa debisi: her parselin son bildirdiği debinin toplamı (step s aralıkla)."""
    end = max([st[-1][0] for st in d["state"].values() if st] or [0.0])
    times, totals, per = [], [], {p: [] for p in PARCELS}
    idx = {p: 0 for p in PARCELS}
    last = {p: 0.0 for p in PARCELS}
    t = 0.0
    while t <= end:
        for p in PARCELS:
            st = d["state"][p]
            while idx[p] < len(st) and st[idx[p]][0] <= t:
                last[p] = st[idx[p]][2]
                idx[p] += 1
            per[p].append(last[p])
        times.append(t)
        totals.append(sum(last.values()))
        t += step
    return times, totals, per


# ---------------------------------------------------------------- grafikler
def _style(ax, title, xlabel, ylabel):
    ax.set_title(title, fontsize=12, fontweight="bold")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(alpha=0.3)


def plot_deficit(d, out, hiz):
    fig, ax = plt.subplots(figsize=(9, 5))
    for pid in PARCELS:
        pts = [(t, v[pid][0]) for t, v in d["demand"] if pid in v]
        if not pts:
            continue
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=COLORS[pid], lw=2, label=NAMES[pid])
        raw = next(v[pid][1] for _, v in d["demand"] if pid in v)
        ax.axhline(raw, color=COLORS[pid], ls="--", lw=1, alpha=0.7)
    for a, b in outages(d["hb"]):
        ax.axvspan(a, b, color="orange", alpha=0.15)
    _style(ax, "Su açığının zamanla değişimi (kesikli çizgi: sulama eşiği RAW)",
           "Süre [s]" + (" (x%g: 1 s = %g dk simülasyon)" % (hiz, hiz / 60.0) if hiz > 1 else ""),
           "Su açığı D [mm]")
    ax.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "g1_su_acigi.png"), dpi=150)
    plt.close(fig)


def plot_pump(d, out):
    times, totals, per = pump_series(d)
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.stackplot(times, [per[p] for p in PARCELS], colors=[COLORS[p] for p in PARCELS],
                 labels=[NAMES[p] for p in PARCELS], alpha=0.8)
    ax.axhline(PUMP_LPM, color="black", ls="--", lw=1.5, label="Pompa kapasitesi (120 L/dk)")
    for a, b in outages(d["hb"]):
        ax.axvspan(a, b, color="orange", alpha=0.15)
    _style(ax, "Toplam debi ve pompa kapasitesi (turuncu: iletişim kesintisi)", "Süre [s]", "Debi [L/dk]")
    ax.set_ylim(0, PUMP_LPM * 1.25)
    ax.legend(fontsize=8, loc="upper right")
    fig.tight_layout()
    fig.savefig(os.path.join(out, "g2_pompa_debisi.png"), dpi=150)
    plt.close(fig)
    return max(totals) if totals else 0.0


def plot_steps(steps, out):
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for pid, m in steps.items():
        ax.plot([p[0] for p in m["pts"]], [p[1] for p in m["pts"]], color=COLORS[pid], lw=2, label=NAMES[pid])
        ax.axhline(m["target"], color=COLORS[pid], ls=":", lw=1)
    _style(ax, "Vana açısı adım yanıtı (Gazebo, PID: p=30, d=10)", "Vananın hareketinden itibaren süre [s]",
           "Vana açısı [°]")
    ax.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "g3_vana_acisi.png"), dpi=150)
    plt.close(fig)


def plot_failsafe(rows, out):
    rows = [r for r in rows if r["response"] is not None]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    x = list(range(1, len(rows) + 1))
    ax.bar([i - 0.2 for i in x], [r["response"] for r in rows], width=0.4, color="#ff7f0e",
           label="Kapanma süresi (kesinti → tüm vanalar FAILSAFE)")
    ax.bar([i + 0.2 for i in x], [r["recovery"] or 0 for r in rows], width=0.4, color="#1f77b4",
           label="Toparlanma süresi (bağlantı → vana yeniden açık)")
    ax.axhline(3.0, color="black", ls="--", lw=1, label="heartbeat_timeout_s = 3 s")
    _style(ax, "Fail-safe denemeleri", "Deneme", "Süre [s]")
    ax.set_xticks(x)
    ax.set_ylim(0, max([r["response"] for r in rows] + [3.0]) * 1.6)
    ax.legend(fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(os.path.join(out, "g4_failsafe.png"), dpi=150)
    plt.close(fig)


def plot_plan(d, out):
    if not d["plan"]:
        return
    t0 = min(s[1] for s in d["plan"])
    fig, ax = plt.subplots(figsize=(9, 3.5))
    for i, pid in enumerate(PARCELS):
        for p, start, dur, angle, flow, vol in d["plan"]:
            if p != pid:
                continue
            ax.barh(i, dur / 60.0, left=(start - t0) / 60.0, color=COLORS[pid], alpha=0.85)
            ax.text((start - t0 + dur / 2) / 60.0, i, "%.0f° | %.0f L/dk | %.0f L" % (angle, flow, vol),
                    ha="center", va="center", fontsize=8, color="white", fontweight="bold")
    ax.set_yticks(range(len(PARCELS)))
    ax.set_yticklabels([NAMES[p] for p in PARCELS])
    _style(ax, "Sulama planı (pencere 05:00–09:00, pompa ≤ 120 L/dk)", "Pencere başından itibaren [dk]", "")
    fig.tight_layout()
    fig.savefig(os.path.join(out, "g5_plan.png"), dpi=150)
    plt.close(fig)


def fmt(x, unit="", nd=2):
    return "-" if x is None else ("%." + str(nd) + "f%s") % (x, unit)


def mean_std(vals):
    vals = [v for v in vals if v is not None]
    if not vals:
        return "-"
    if len(vals) == 1:
        return "%.2f s (n=1)" % vals[0]
    return "%.2f ± %.2f s (n=%d)" % (statistics.mean(vals), statistics.stdev(vals), len(vals))


def write_metrics(d, out, hiz, peak, steps, rows):
    lines = ["# Deney ölçümleri", "",
             "Kaynak: `deney_kaydet.sh` ile kaydedilen rosbag; `grafik_ciz.py` ile hesaplandı.",
             "Hızlandırma katsayısı: x%g" % hiz, "",
             "## Pompa", "",
             "| Ölçüm | Değer |", "|---|---|",
             "| En yüksek toplam debi | %.1f L/dk |" % peak,
             "| Pompa kapasitesi | %.0f L/dk |" % PUMP_LPM,
             "| Kapasite aşıldı mı? | %s |" % ("Evet" if peak > PUMP_LPM + 0.5 else "Hayır"), "",
             "## Vana adım yanıtı (Gazebo)", "",
             "| Parsel | Hedef | Gecikme (komut → hareket) | Yükselme (%10–90) | Aşım | Oturma (±2°) |",
             "|---|---|---|---|---|---|"]
    for pid, m in steps.items():
        lines.append("| %s | %.0f° | %s | %s | %s | %s |" % (NAMES[pid], m["target"], fmt(m["delay"], " s"),
                                                            fmt(m["rise"], " s"), fmt(m["overshoot"], " %", 1),
                                                            fmt(m["settle"], " s")))
    if not steps:
        lines.append("| (Gazebo eklem hareketi yok: demo gazebo:=true ile çalıştırılmalı) | | | | | |")
    lines += ["", "## Fail-safe", "",
              "| Deneme | Kesinti | Kapanma süresi | Toparlanma süresi | FAILSAFE olan vana |",
              "|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        lines.append("| %d | %.1f s | %s | %s | %d |" % (i, r["gap"], fmt(r["response"], " s"),
                                                         fmt(r["recovery"], " s"), r["n_valves"]))
    lines += ["", "- Kapanma süresi (ortalama): " + mean_std([r["response"] for r in rows]),
              "- Toparlanma süresi (ortalama): " + mean_std([r["recovery"] for r in rows]), ""]
    with open(os.path.join(out, "metrikler.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def make_all(d, out, hiz=1.0):
    os.makedirs(out, exist_ok=True)
    plot_deficit(d, out, hiz)
    peak = plot_pump(d, out)
    steps = first_steps(d)
    plot_steps(steps, out)
    rows = failsafe_times(d)
    plot_failsafe(rows, out)
    plot_plan(d, out)
    write_metrics(d, out, hiz, peak, steps, rows)
    return peak, steps, rows


def main():
    if len(sys.argv) < 3:
        sys.exit("Kullanım: python3 tools/deney/grafik_ciz.py ~/deney_kayit.bag docs/deney")
    bag, out = os.path.expanduser(sys.argv[1]), sys.argv[2]
    hiz_dosya = os.path.expanduser("~/deney_kayit_hiz.txt")
    hiz = float(open(hiz_dosya).read().strip()) if os.path.exists(hiz_dosya) else 1.0
    d = load_bag(bag)
    peak, steps, rows = make_all(d, out, hiz)
    print("Grafikler ve metrikler.md: %s" % out)
    print("En yüksek debi: %.1f L/dk, adım yanıtı ölçülen vana: %d, fail-safe denemesi: %d"
          % (peak, len(steps), len(rows)))


if __name__ == "__main__":
    main()
