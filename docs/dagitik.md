# Dağıtık Çalışma: Uç Düğüm Docker Konteynerinde (Hafta 4 - C)

Amaç: uç düğümlerin merkezden ayrı bir ortamda çalışabildiğini göstermek.
`parcel_4` uç düğümü ayrı bir Docker konteynerinde çalışır ve `ROS_MASTER_URI`
ile merkezdeki `roscore`'a ağ üzerinden bağlanır.

## Çalıştırma (aynı bilgisayarda)

```bash
roscore                                                      # terminal 1
roslaunch irrigation_bringup demo.launch edge4_docker:=true  # terminal 2
./docker/run_edge.sh                                         # terminal 3
```

`edge4_docker:=true` merkezde parcel_4 uç düğümünü başlatmaz; onun yerine
konteynerdeki düğüm bağlanır. WSL'de Docker servisi kendiliğinden açılmaz:
`sudo dockerd > /tmp/dockerd.log 2>&1 &`

Başka bir bilgisayar için: `./docker/run_edge.sh parcel_4 http://<merkez_IP>:11311`
(iki makinede de `ROS_IP` ayarı gerekir; bu senaryo henüz denenmedi).

## Sonuç

- `docker ps`: `edge-parcel_4` konteyneri çalışıyor
- `rosnode list`: `/parcel_4/valve_edge_node` merkezde görünüyor
- Merkezden gönderilen 90° komutu konteynere ulaştı; RViz'de parcel_4 90°, 70 L/dk, verilen su artıyor

![Docker uç düğüm](haftalik/img/c_h4_docker_edge.png)
