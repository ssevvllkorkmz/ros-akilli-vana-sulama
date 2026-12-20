# Tarımsal Su Yönetimi İçin ROS Tabanlı Dağıtık ve Kestirimsel Akıllı Vana Kontrol Sistemi

BIL417 Robot Programlama dersi projesi. ROS Noetic + Gazebo tabanlı, meteorolojik kestirime dayalı
dağıtık hassas sulama sistemi. Merkezi düğüm Open-Meteo yağış ve ET₀ tahminlerinden FAO-56 sanal su
bütçesiyle parsel bazlı su ihtiyacını hesaplar, ana su hattının kapasitesine uygun sulama planı çıkarır;
parsellerdeki uç düğümler 1-DOF motorlu vanaları 30° / 60° / 90° açılara getirerek debiyi ayarlar. Durum
RViz'de dijital ikiz olarak izlenir; merkezle iletişim koparsa vanalar otomatik kapanır (fail-safe).
Su, yüksekteki depodan pompasız (cazibeyle) akar.

![RViz dijital ikiz: çiftlik sahnesi](docs/haftalik/img/rviz_sahne.png)

- Yol haritası: [`docs/yol_haritasi.md`](docs/yol_haritasi.md)
- Mimari ve topic sözleşmesi: [`docs/mimari.md`](docs/mimari.md)
- Dağıtık çalışma (Docker): [`docs/dagitik.md`](docs/dagitik.md)
- Deney ölçümleri ve grafikler: [`docs/deney/`](docs/deney/)
- Haftalık raporlar: [`docs/haftalik/`](docs/haftalik/)
- Katkı kuralları: [`CONTRIBUTING.md`](CONTRIBUTING.md)

---

## 1. Sistem Mimarisi

```
 Open-Meteo API
      │ (HTTP, yoksa önbellek)
      ▼
 weather_node ──/weather/forecast──► decision_node ──/irrigation/demand──► scheduler_node
                                        ▲  (FAO-56 su bütçesi)              │ (açgözlü plan, hat ≤ 120 L/dk)
                                        │                                   │ /irrigation/plan
                                        │ /parcel_N/valve/state             │ /parcel_N/valve/command
                                        │                                   │ /irrigation/heartbeat
                                        │                                   ▼
                                  valve_edge_node ×4  (/parcel_1 … /parcel_4, fail-safe)
                                        │ valve_position_controller/command (rad)
                                        ▼
                                  Gazebo: 4 vana (URDF, effort PID)  ──joint_states──► valve_edge_node

 valve_viz_node ──/irrigation/markers──► RViz (parsel durumu, plan, gerçekleşen, FAIL-SAFE, çiftlik sahnesi)
```

| Topic | Mesaj | Yayınlayan → Dinleyen |
|---|---|---|
| `/weather/forecast` | `WeatherForecast` (latched) | weather_node → decision_node |
| `/irrigation/demand` | `WaterDemandArray` (latched) | decision_node → scheduler_node, valve_viz_node |
| `/irrigation/plan` | `IrrigationPlan` (latched) | scheduler_node → valve_viz_node |
| `/irrigation/heartbeat` | `Heartbeat` (2 Hz) | scheduler_node → valve_edge_node ×4 |
| `/parcel_N/valve/command` | `ValveCommand` | scheduler_node → valve_edge_node |
| `/parcel_N/valve/state` | `ValveState` (5 Hz) | valve_edge_node → decision_node, scheduler_node, valve_viz_node |
| `/irrigation/markers` | `visualization_msgs/MarkerArray` | valve_viz_node → RViz |

Özel mesajlar `src/irrigation_msgs/msg/` altındadır.

## 2. Paketler ve Dizin Yapısı

```
catkin_ws/src/akilli_vana/
├── src/
│   ├── irrigation_msgs/         msg/                      Özel mesaj tanımları
│   ├── irrigation_weather/      scripts/ src/ launch/ config/ test/   Open-Meteo istemcisi, weather_node
│   ├── irrigation_decision/     scripts/ src/ test/       FAO-56 su bütçesi, decision_node
│   ├── irrigation_scheduler/    scripts/ src/ test/       Sulama planı + zamanında vana komutu, scheduler_node
│   ├── irrigation_description/  urdf/ launch/             Vana URDF/xacro modeli
│   ├── irrigation_gazebo/       worlds/ launch/ config/   Gazebo dünyası, 4 vana, PID kontrolcü ayarları
│   ├── valve_edge_node/         scripts/ src/ test/       Uç düğüm: açı doğrulama, debi, fail-safe
│   ├── irrigation_viz/          scripts/ src/ rviz/ test/ RViz dijital ikiz
│   └── irrigation_bringup/      launch/ config/           Launch dosyaları, parcels.yaml
├── docker/                      Dockerfile, Dockerfile.edge, run.sh, run_edge.sh
├── tools/deney/                 Deney kaydı (rosbag) ve grafik betikleri
└── docs/                        Mimari, yol haritası, haftalık raporlar
```

| Paket | Sorumlu | Açıklama |
|---|---|---|
| `irrigation_msgs` | Ortak | Özel mesaj tanımları |
| `irrigation_weather` | Kübra (A) | Open-Meteo istemcisi, önbellek ve güvenli mod |
| `irrigation_decision` | Kübra (A) | FAO-56 sanal su bütçesi, yağış ertelemesi |
| `irrigation_scheduler` | Dilan (B) | Öncelik sıralı açgözlü plan, zamanında vana komutu |
| `irrigation_description` | Şevval (C) | Vana URDF/xacro modeli |
| `irrigation_gazebo` | Şevval (C) | Gazebo dünyası, kontrolcüler |
| `valve_edge_node` | Şevval (C) / Elif (D) | Uç düğüm, fail-safe |
| `irrigation_viz` | Elif (D) | RViz dijital ikiz |
| `irrigation_bringup` | Elif (D) | Launch dosyaları, parsel yapılandırması |

## 3. Kurulum (temiz Ubuntu 20.04)

### 3.1 ROS Noetic (kurulu değilse)
```bash
sudo sh -c 'echo "deb http://packages.ros.org/ros/ubuntu $(lsb_release -sc) main" > /etc/apt/sources.list.d/ros-latest.list'
sudo apt install -y curl
curl -s https://raw.githubusercontent.com/ros/rosdistro/master/ros.asc | sudo apt-key add -
sudo apt update
sudo apt install -y ros-noetic-desktop-full
echo "source /opt/ros/noetic/setup.bash" >> ~/.bashrc && source ~/.bashrc
sudo apt install -y python3-rosdep build-essential
sudo rosdep init
rosdep update
```
Ayrıntı: <http://wiki.ros.org/noetic/Installation/Ubuntu>

### 3.2 Proje bağımlılıkları
```bash
sudo apt install -y git python3-pytest python3-yaml python3-matplotlib \
     ros-noetic-ros-control ros-noetic-ros-controllers \
     ros-noetic-gazebo-ros-control ros-noetic-joint-state-publisher-gui ros-noetic-xacro
```

### 3.3 Projeyi indirme ve derleme
```bash
mkdir -p ~/catkin_ws/src && cd ~/catkin_ws/src
git clone https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama.git akilli_vana
cd ~/catkin_ws
rosdep install --from-paths src --ignore-src -r -y
catkin_make
echo "source ~/catkin_ws/devel/setup.bash" >> ~/.bashrc && source ~/.bashrc
```

### 3.4 Kurulumu doğrulama
```bash
python3 -m pytest ~/catkin_ws/src/akilli_vana/src -q
```
Tüm birim testleri geçmelidir.

Alternatif: Docker ile aynı ortam → `./docker/run.sh` (GUI için Linux'ta `xhost +local:docker`).

## 4. Çalıştırma

### 4.1 Tek komutla tüm sistem
```bash
roslaunch irrigation_bringup demo.launch gazebo:=true demo:=true
```
Gazebo (4 vana), RViz dijital ikiz ve tüm düğümler açılır. Birkaç saniye içinde plan oluşur ve vanalar
Gazebo'da plandaki açıya döner; RViz'de her parselde PLAN ve GERCEK satırları ile ilerleme çubuğu görünür.
RViz sahnesinde borular ve vana kolları su akarken mavi, kapalıyken gri çizilir.

| Mod | Komut | Davranış |
|---|---|---|
| Hızlandırılmış demo | `roslaunch irrigation_bringup demo.launch demo:=true` | Zaman 60 kat hızlı (1 s = 1 dk). Birkaç dakikada parseller kırmızıdan sarı/yeşile döner, planlanan su verilince vana kapanır. Ekranda "HIZLANDIRILMIS DEMO x60" yazar |
| Gerçek hızda demo | `roslaunch irrigation_bringup demo.launch demo:=true demo_speed:=1` | Sulama hemen başlar ama su gerçek debiyle verilir |
| Gerçek çalışma | `roslaunch irrigation_bringup demo.launch` | Sulama her gün 05:00–09:00 penceresinde, gerçek tahmine göre |

Herhangi bir moda `gazebo:=true` eklenirse Gazebo da açılır. Aynı anda **yalnızca bir** `demo.launch` çalıştırın.

| Argüman | Varsayılan | Açıklama |
|---|---|---|
| `gazebo` | `false` | Gazebo'da 4 vanalı tarla. `false` ise vanalar hedef açıya hemen gelmiş sayılır |
| `rviz` | `true` | RViz dijital ikiz |
| `demo` | `false` | Sunum/test modu: başlangıç su açığı büyütülür ve sulama penceresi 05:00 yerine hemen başlar |
| `demo_speed` | `60` | `demo:=true` iken zaman hızlandırma katsayısı; `1` = gerçek hız |
| `demo_deficit` | `1.2` | `demo:=true` iken başlangıç su açığı = oran × sulama eşiği (RAW). Yağışlı günde tüm parsellerin sulanması için ör. `1.6` |
| `edge4_docker` | `false` | `parcel_4` uç düğümü merkezde başlatılmaz; Docker konteynerinden bağlanır ([`docs/dagitik.md`](docs/dagitik.md)) |

### 4.2 Diğer launch dosyaları
```bash
roslaunch irrigation_description view_valve.launch   # tek vana modeli, slider ile 0–90°
roslaunch irrigation_weather weather.launch          # yalnızca tahmin -> /weather/forecast
```

## 5. Senaryolar

Aşağıdakiler `demo.launch gazebo:=true demo:=true` çalışırken ikinci bir terminalden yapılır.

**Fail-safe (merkez kapanır):**
```bash
rosnode kill /scheduler_node
```
~3 s içinde uç düğümler `FAIL-SAFE` loglar, vanalar 0°'ye kapanır, RViz'de parseller turuncu olur ve
"FAIL-SAFE: VANA KAPALI" yazar. Merkezi geri başlatmak için:
```bash
rosrun irrigation_scheduler scheduler_node.py _start_now:=true
```

**Geçici bağlantı kopması (merkez çalışmaya devam eder):**
```bash
kill -STOP $(pgrep -f scheduler_node.py)   # heartbeat durur -> fail-safe
kill -CONT $(pgrep -f scheduler_node.py)   # merkez farkı görür, komutları yeniden gönderir
```

**Çevrimdışı hava tahmini:** İnternet kesikken `weather_node` son geçerli tahmini önbellekten kullanır
(`WARN Çevrimdışı ...`). Önbellek 48 saatten eskiyse yayın yapmaz (güvenli mod); karar düğümü de 48
saatten eski tahminle sulama planlamaz.

**Deney kaydı ve grafikler (rapor için gerçek ölçümler):** Demo bir terminalde çalışırken diğerinde:
```bash
./tools/deney/deney_kaydet.sh                                    # ~7 dk: sulama kaydı + 5 fail-safe denemesi -> ~/deney_kayit.bag
python3 tools/deney/grafik_ciz.py ~/deney_kayit.bag docs/deney   # grafikler ve metrikler.md
```
Örnek sonuçlar: [`docs/deney/metrikler.md`](docs/deney/metrikler.md), özet: [`docs/deney/rapor_notlari.md`](docs/deney/rapor_notlari.md).

**Elle vana komutu:**
```bash
rostopic pub -1 /parcel_3/valve/command irrigation_msgs/ValveCommand "{parcel_id: parcel_3, angle_deg: 90}"
```
Yalnızca 0/30/60/90° kabul edilir; diğer açılar uç düğümde reddedilir.

## 6. Yapılandırma

Tarla, parseller, su hattı kapasitesi ve sulama penceresi `src/irrigation_bringup/config/parcels.yaml` dosyasındadır ve
`central.launch` tarafından parametre sunucusuna (`/irrigation`) yüklenir.

| Düğüm | Parametre | Varsayılan | Açıklama |
|---|---|---|---|
| `weather_node` | `~latitude`, `~longitude` | 37.8746, 32.4932 | Tarla konumu |
| | `~forecast_days` | 7 | Tahmin gün sayısı |
| | `~update_period_s` | 3600 | Güncelleme aralığı |
| | `~max_cache_age_h` | 48 | Önbelleğin kullanılabileceği en fazla yaş |
| `decision_node` | `~initial_deficit_ratio` | (yaml) | Başlangıç su açığı oranı (`demo` modunda `demo_deficit`) |
| | `~max_forecast_age_h` | 48 | Bu yaştan eski tahminle sulama planlanmaz |
| `scheduler_node` | `~start_now` | false | Sulama penceresini hemen başlat (`demo` modunda true) |
| (global) | `/irrigation/time_scale` | 1 | Demo hızlandırma katsayısı (`demo_speed` ile ayarlanır) |
| `valve_edge_node` | `~parcel_id` | namespace | Parsel kimliği |
| | `~heartbeat_timeout_s` | 3.0 | Bu süre heartbeat gelmezse fail-safe |

Vana PID kazançları: `src/irrigation_gazebo/config/valve_controllers.yaml`.

## 7. Testler

```bash
python3 -m pytest ~/catkin_ws/src/akilli_vana/src -q
```
ROS'tan bağımsız mantık (su bütçesi, plan, vana komutu zamanlaması, fail-safe kararı, önbellek, RViz
yazıları ve sahne) 119 birim testiyle doğrulanır. Senaryo testleri: `src/irrigation_scheduler/test/test_senaryolar.py`
(kuru hafta, yağışlı gün, kapasite aşımı).

## 8. Sorun Giderme

| Belirti | Çözüm |
|---|---|
| Betik adı değişti/silindi, eski derleme hatası | `cd ~/catkin_ws && rm -rf build devel && catkin_make` |
| Plan boş, vanalar açılmıyor | Yağış bekleniyor ya da açık eşiğin altında olabilir; test için `demo:=true` |
| Parseller hep yeşil/sarı, sulama yok | Tahminde yağış var; demo için `demo_deficit:=1.6` deneyin |
| Ayarlar beklenenden farklı | Elle `rosparam set` yapıldıysa değerler `roscore`'da kalır; `roscore`'u yeniden başlatın |
| "new node registered with same name" ve düğümler kapanıyor | İki `demo.launch` aynı anda çalışıyor. Hepsini kapatın: `pkill -f roslaunch; pkill -f rosmaster` |
| İlk saniyede "Gazebo eklem bilgisi yok" | Gazebo henüz açılıyor; birkaç saniye sonra kendiliğinden düzelir |
| WSL'de Docker çalışmıyor | `sudo dockerd > /tmp/dockerd.log 2>&1 &` |

## 9. Ekip ve Çalışma Akışı

| Kişi | Rol |
|---|---|
| Kübra (A) | Hava tahmini, su bütçesi, karar düğümü |
| Dilan (B) | Sulama planı, zamanında vana komutu, senaryo testleri |
| Şevval (C) | Vana modeli, Gazebo, uç düğüm, Docker |
| Elif Sena (D) | RViz dijital ikiz, launch dosyaları, fail-safe |

Herkes kendi işini kendi dalında yapar ve Pull Request ile `main`'e ekler; her hafta sonunda etiket
atılır (`v0.1` … `v0.4-mvp`). Ayrıntılar: [`CONTRIBUTING.md`](CONTRIBUTING.md).
