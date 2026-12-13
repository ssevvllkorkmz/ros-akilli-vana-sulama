#!/usr/bin/env bash
# Rapor için deney verisi kaydı. Demo AYRI bir terminalde çalışıyor olmalı:
#   roslaunch irrigation_bringup demo.launch gazebo:=true demo:=true
# Kullanım: ./tools/deney/deney_kaydet.sh [sulama_suresi_s] [failsafe_deneme_sayisi]
# Çıktı: ~/deney_kayit.bag
set -e
SULAMA_S="${1:-300}"
DENEME="${2:-5}"
BAG="$HOME/deney_kayit"

TOPICS="/irrigation/demand /irrigation/plan /irrigation/heartbeat"
for p in 1 2 3 4; do
  TOPICS="$TOPICS /parcel_$p/valve/state /parcel_$p/valve/command /parcel_$p/joint_states"
done

if ! pgrep -f scheduler_node.py > /dev/null; then
  echo "HATA: scheduler_node çalışmıyor. Önce demoyu başlatın." >&2
  exit 1
fi

rosparam get /irrigation/time_scale > "$HOME/deney_kayit_hiz.txt" 2>/dev/null || echo 1 > "$HOME/deney_kayit_hiz.txt"
echo "Hızlandırma katsayısı: $(cat "$HOME/deney_kayit_hiz.txt")"

echo "Kayıt başladı: $BAG.bag"
rosbag record -O "$BAG" $TOPICS > /dev/null 2>&1 &
REC=$!
sleep 3

echo "1) Sulama kaydediliyor: $SULAMA_S s (bekleyin, RViz'den izleyebilirsiniz)"
sleep "$SULAMA_S"

echo "2) Fail-safe denemeleri: $DENEME kez merkez 6 s dondurulup çözülecek"
for i in $(seq 1 "$DENEME"); do
  echo "   deneme $i: merkez donduruldu"
  kill -STOP $(pgrep -f scheduler_node.py)
  sleep 6
  kill -CONT $(pgrep -f scheduler_node.py)
  echo "   deneme $i: merkez çözüldü"
  sleep 12
done

kill -INT $REC
wait $REC 2>/dev/null || true
sleep 1
echo "Bitti: $BAG.bag"
ls -lh "$BAG.bag"
