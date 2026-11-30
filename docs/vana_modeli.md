# Akıllı Vana Modeli

Sorumlu: Kişi C · Paketler: `irrigation_description`, `irrigation_gazebo`, `valve_edge_node`

## 1. Mekanik model
Motorlu **kelebek vana**: boru içindeki disk, dikey eksen etrafında döner.
Tek serbestlik dereceli (1-DOF) bir robot kolu gibi modellenmiştir.

| Link | Açıklama |
|---|---|
| `<prefix>valve_body` | Sabit gövde: boru (Ø100 mm, 400 mm), vana gövdesi, motor kutusu |
| `<prefix>valve_disc` | Hareketli disk + motorun üstündeki kırmızı açı göstergesi |

| Eklem | Tip | Eksen | Limit | Effort | Hız |
|---|---|---|---|---|---|
| `<prefix>valve_joint` | revolute | z | 0 – π/2 rad (0–90°) | 20 N·m | 0.8 rad/s |

- **0° = kapalı**, **90° = tam açık**
- 0°'den 90°'ye dönüş ≈ 1.6 s (PD ayarıyla; bkz. §2); gerçek vana motorlarına yakın
- Disk ataleti, dişli kutusundan yansıyan motor ataleti dahil eşdeğer **0.05 kg·m²**,
  eklem sönümü **2.0 N·m·s/rad** (Hafta 2'de 1e-4 / 0.5'ten güncellendi, bkz. §2)
- `prefix` parametresi sayesinde 4 parsel aynı RViz/TF ağacında çakışmadan gösterilir
  (`parcel_1_valve_joint`, `parcel_2_valve_joint`, ...)

## 2. Kontrol
- `transmission_interface/SimpleTransmission` + `EffortJointInterface`
- Gazebo'da `gazebo_ros_control` eklentisi, her parsel kendi namespace'inde (`/parcel_N`)
- Kontrolcü: `effort_controllers/JointPositionController`, **PD: `p=30, i=0, d=10`**

### PID ayarı (Hafta 2)
Hedef: **aşım < %5, oturma süresi (%2 bandı) < 3 s**.

| Ayar | Sonuç |
|---|---|
| Hafta 1: I = 1e-4, b = 0.5, `p=40 i=0.5 d=2` | **Kararsız**: (d+b)/I·Δt = 25 ≫ 1; 1 ms adımda türev terimi sayısal olarak patlıyor |
| I = 0.05, b = 2, `p=20 i=1 d=8` | Kararlı, ama integral birikimi 30°/60°'de ~1° kalıcı hata |
| I = 0.05, b = 2, `p=20 i=5..10 d=8` | Integral birikimi → %8–13 aşım, oturma 5.6 s ❌ |
| **I = 0.05, b = 2, `p=30 i=0 d=10`** | **Aşım %0, oturma 1.6–1.7 s, kalıcı hata < 0.2°** ✅ |

Değerler, sürtünmeli tek eklem modelinin 1 ms adımla sayısal benzetiminden alındı
(0→30°, 0→60°, 0→90°, 90→0°, 60→30° geçişleri). Gazebo'daki gerçek ölçüm:
```bash
roslaunch irrigation_gazebo field.launch      # uç düğüm OLMADAN: edge_node hedefi 10 Hz yayınlayıp ölçümü bozar
rosrun valve_edge_node step_response.py _parcel:=parcel_1 _from_deg:=0 _to_deg:=90
```
Betik yükselme süresi, aşım ve oturma süresini yazdırır, ham veriyi `~/vana_adim_yaniti.csv`
dosyasına kaydeder.

| Gazebo ölçümü | Yükselme | Aşım | Oturma | Kalıcı hata |
|---|---|---|---|---|
| 0° → 90° | … s | … % | … s | … ° |
| 0° → 30° | … s | … % | … s | … ° |

**Neden integral yok?** Vana ekseni düşey olduğu için yerçekimi momenti yok; kalıcı hatayı
yalnızca küçük sürtünme (0.1 N·m) oluşturuyor: hata ≈ 0.1 / 30 rad ≈ 0.2°. Bu, debi açısından
önemsiz. Integral ise hareket sırasında birikip aşıma yol açıyor.

Komut zinciri:
```
/parcel_N/valve/command (ValveCommand, derece)
   └─ valve_edge_node: açıyı doğrula, dereceyi radyana çevir
        └─ /parcel_N/valve_position_controller/command (Float64, rad) ─► Gazebo eklemi
```

`valve_edge_node` (Hafta 2):
- Komutu `valve_logic.ValveTarget` ile doğrular; geçersiz açı/süre **reddedilir**, vana önceki
  hedefte kalır ve `WARN` loglanır
- Başka parsele ait komutu (`parcel_id` farklı) yok sayar
- **Süreli komut:** `duration_s > 0` ise süre dolunca vana kendiliğinden 0°'ye kapanır.
  Merkezle bağlantı koparsa bile planlanan sulama bitince vana kapanır (fail-safe'e ek bir katman)
- Hedefi kontrolcüye **10 Hz** ile tekrar yayınlar: Gazebo/kontrolcü sonradan açılsa da son
  hedefi alır

## 3. İzinli açılar
Sistem yalnızca **0°, 30°, 60°, 90°** kabul eder (`valve_logic.validate_angle`).
Karar: izinli olmayan açı **reddedilir** (ValueError), en yakına yuvarlanmaz. Neden: yanlış
komut sessizce düzeltilirse scheduler'ın planladığı debi ile gerçekleşen debi farklı olur ve
hata gözden kaçar. Reddedilen komut loglanır, vana önceki konumunda kalır.

## 4. Debi modeli (Hafta 3)
İlk sürüm doğrusal: `Q = Q_max × açı / 90` (Kişi B'nin `flow_for_angle` ile aynı).

Gerçek kelebek vanalarda karakteristik doğrusal değildir: küçük açılarda debi azdır, 60°'den
sonra hızla artar. Hafta 3'te istenirse eşit yüzdeli yaklaşık bir model denenebilir; değişiklik
tek fonksiyonda olduğu için scheduler ile birlikte güncellenir.

## 5. Doğrulama
```bash
python3 -m pytest src/valve_edge_node -v                     # 31 birim testi
bash src/irrigation_description/scripts/check_valve.sh       # xacro -> URDF -> check_urdf
roslaunch irrigation_description view_valve.launch           # slider ile 0/30/60/90°
```

**Hafta 2 kabul testi** (uç düğüm + Gazebo):
```bash
roslaunch irrigation_gazebo valve_sim.launch
# ikinci terminal:
rostopic pub -1 /parcel_1/valve/command irrigation_msgs/ValveCommand \
  "{parcel_id: parcel_1, angle_deg: 60, duration_s: 10}"     # 60°'ye açılır, 10 s sonra kapanır
rostopic pub -1 /parcel_1/valve/command irrigation_msgs/ValveCommand \
  "{parcel_id: parcel_1, angle_deg: 45, duration_s: 0}"      # reddedilir (WARN), vana yerinde kalır
rostopic echo /parcel_1/joint_states/position                # anlık eklem açısı [rad]
```

## 6. Yol haritası
| Hafta | C işi | Durum |
|---|---|---|
| 1 | URDF, RViz/Gazebo doğrulama | ✅ |
| 2 | Açı doğrulama, süreli komut, uç düğüm → kontrolcü, PID ayarı | ✅ |
| 3 | Debi modeli, `ValveState` yayını (5 Hz), 4 parsel namespace'te | ⏳ |
| 4 | Bir uç düğümü ayrı Docker konteynerinde (dağıtıklık) | ⏳ |
