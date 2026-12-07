# Hafta 3 Raporu: Entegrasyon

Etiket: `v0.3-hafta3`

## Yapılanlar

| Kişi | İş | PR | Durum |
|---|---|---|---|
| Kübra (A) | Verilen suyun su açığından düşülmesi (`valve/state` → `decision_node`); yağış ertelemesi senaryoları | [#13](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pull/13) | ✅ |
| Dilan (B) | Çizelgeleyici yeniden yazıldı (kısmi sulama dahil); plan saatinde otomatik vana komutu, pencere kararı | [#17](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pull/17), [#18](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pull/18) | ✅ |
| Şevval (C) | Debi modeli, `ValveState` yayını, Gazebo'da 4 vana, PID ayarı | [#12](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pull/12) | ✅ |
| Elif (D) | RViz'de plan ve gerçekleşen karşılaştırması, ilerleme çubuğu; README'de tek komutla çalıştırma | [#15](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pull/15), [#16](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pull/16) | ✅ |

Sistem artık döngüyü kapatıyor: tahmin → su ihtiyacı → plan → vana komutu → verilen su → su açığı güncellemesi.

## Görseller

**Kübra: Verilen su açığı azaltıyor, yağış beklenen günde sulama erteleniyor**
![Verilen su](img/a_h3_verilen_su.png)
![Senaryo](img/a_h3_senaryo.png)

**Dilan: Plan ve elle komut olmadan açılan vanalar**
![Plan](img/b_h2_plan.png)
![Otomatik vana](img/b_h3_otomatik_vana.png)

**Şevval: Gazebo'da 4 vana**
![Gazebo 4 vana](img/c_h3_gazebo_4vana.png)

**Elif: RViz'de PLAN ve GERCEK satırları, ilerleme çubuğu**
![Plan gerçek](img/d_h3_plan_gercek.png)

## Karşılaşılan sorunlar ve çözümleri

| Sorun | Çözüm |
|---|---|
| Gazebo'da vana kararsızlaşıp binlerce derece döndü | Disk ataleti, sönüm ve PID kazançları yeniden ayarlandı |
| Hiçbir parselin ihtiyacı 4 saatlik pencereye sığmayınca plan boş çıktı | Sığmayan parsel pencere sonuna kadar kısmen sulanıyor |
| Sulama sürerken plan yeniden hesaplanınca vana erken kapanacaktı | Pencere başlayınca plan donduruluyor |
| Yağışlı günlerde ihtiyaç 0 olduğu için test yapılamadı | `initial_deficit_ratio` parametresiyle başlangıç açığı büyütülerek test edildi |
| Terminale uzun kod yapıştırırken satırlar kesilip tekrarlandı | Kod küçük parçalar halinde eklendi, `py_compile` ile kontrol edildi |

## Hafta 2'deki açık sorunun cevabı
Pencereye sığmayan parsel için **kısmi sulama** seçildi; kalan açık ertesi gün yeniden hesaplanıyor.

## Hafta 4 planı
- **Elif (D, lider) + Şevval (C):** Heartbeat kesilince vananın kapanması (fail-safe)
- **Kübra (A):** Open-Meteo hatasında son geçerli tahminle çalışma
- **Dilan (B):** Senaryo testleri (kuru hafta, yağışlı gün, kapasite aşımı)
- **Şevval (C):** Uç düğümü ayrı Docker konteynerinde çalıştırma
- **Ortak:** `v0.4-mvp` etiketi, ilk etap raporu

## Not
Kodun bir kısmı yapay zekâ asistanı (Claude) yardımıyla yazıldı. Kurulumlar, testler,
ROS/Gazebo/RViz doğrulamaları ve ekran görüntüleri ekip üyeleri tarafından yapıldı.
