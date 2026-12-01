# Hafta 1 Raporu (28 Kasım – 4 Aralık 2026)

**Tema:** Altyapı, mesaj sözleşmesi, proje iskeleti · **Tag:** `v0.1-hafta1`

## Ekip

| Rol | Kişi | GitHub | Sorumluluk |
|---|---|---|---|
| A | Kübra Aydın | `kubraAydin-6` | Meteorolojik kestirim ve sulama kararı |
| B | Dilan Carboğa | `Justdylan7` | Hidrolik çizelgeleme |
| C | Şevval Korkmaz | `ssevvllkorkmz` | Uç düğüm ve vana robotiği |
| D | Elif Sena | `elifsenaakrt` | Dijital ikiz, fail-safe, altyapı |

## Kapsam değişikliği
Toprak nemi sensörü/simülasyonu kapsamdan çıkarıldı. Sulama kararı yalnızca Open-Meteo yağış ve
ET₀ tahminine ve hava verisinden hesaplanan sanal su bütçesine (FAO-56) dayanıyor.

## Yapılanlar

| Kişi | İş | PR | Durum |
|---|---|---|---|
| Şevval | Proje iskeleti: 9 ROS paketi, mesaj tanımları, Docker, CI | [#1](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pull/1) | ✅ |
| Şevval (C) | Vana URDF doğrulaması, RViz'de 0/30/60/90°, Gazebo'da 60° | [#2](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pull/2) | ✅ |
| Dilan (B) | Çizelgeleme tasarım dokümanı, 7 test senaryosu, heartbeat doğrulaması | [#3](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pull/3) | ✅ |
| Kübra (A) | Open-Meteo canlı veri doğrulaması, hava tahmini dokümanı, su bütçesi testleri | [#4](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pull/4) | ✅ |
| Elif (D) | FAO-56 parsel parametreleri (domates Kc 1.15 düzeltmesi), GitHub ayar rehberi | [#5](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pull/5) | ✅ |

**Test durumu:** 14 test geçiyor, 29 test hafta 2 için önceden yazıldı (`xfail`).

## Görseller

**Kübra: Open-Meteo canlı tahmin**
![Hava tahmini](img/a_weather.png)

**Dilan: Heartbeat ~2 Hz**
![Heartbeat](img/b_heartbeat.png)

**Şevval: Vana modeli RViz'de 0° / 30° / 90°**

| 0° | 30° | 90° |
|---|---|---|
| ![](img/c_vana_0.png) | ![](img/c_vana_30.png) | ![](img/c_vana_90.png) |

**Şevval: Gazebo'da 0° → 60°**

| Önce | Sonra |
|---|---|
| ![](img/c_gazebo_0.png) | ![](img/c_gazebo_60.png) |

## Karşılaşılan sorunlar ve çözümleri

| Sorun | Çözüm |
|---|---|
| Uç düğüm betiğinin adı paket adıyla aynıydı | Betik `edge_node.py` olarak yeniden adlandırıldı |
| `check_urdf` aracı ROS ile gelmiyor | `liburdfdom-tools` kuruldu |
| Token'da `workflow` yetkisi yoktu, CI dosyası gönderilemedi | CI dosyası GitHub web arayüzünden eklendi |
| Elif'te Ubuntu 22.04 vardı, ROS Noetic sadece 20.04'te çalışıyor | Hafta 2'de Ubuntu 20.04 + ROS Noetic kuruldu |

## Eksik kalanlar (Hafta 2'ye aktarıldı)
- GitHub Issue ve Milestone'ları açılmadı
- `main` için branch protection ayarı yapılmadı

## Hafta 2 planı
- **Kübra (A):** Su bütçesi ve `decision_node`
- **Dilan (B):** Sulama planı ve `scheduler_node`
- **Şevval (C):** Açı doğrulama, uç düğüm → Gazebo
- **Elif (D):** RViz dijital ikiz, `demo.launch`

## Not
Proje iskeleti ve kodun bir kısmı yapay zekâ asistanı (Claude) yardımıyla hazırlandı. Kurulumlar,
testler, ROS/Gazebo/RViz doğrulamaları ve ekran görüntüleri ekip üyeleri tarafından yapıldı.
