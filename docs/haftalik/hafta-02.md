# Hafta 2 Raporu (5 – 11 Aralık 2026)

**Tema:** Bileşenler çalışıyor, uçtan uca ilk veri akışı · **Tag:** `v0.2-hafta2`

## Yapılanlar

| Kişi | İş | PR | Durum |
|---|---|---|---|
| Kübra (A) | Su bütçesi: etkili yağış, açık güncellemesi, sulama kararı ve 48 saat yağış ertelemesi; `decision_node` → `/irrigation/demand` | [PR](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pulls?q=head%3Afeature%2Fa-hafta2-karar) | ✅ |
| Dilan (B) | Sulama planı: öncelik sıralı açgözlü algoritma, pompa kapasitesi kısıtı; `scheduler_node` → `/irrigation/plan` | [PR](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pulls?q=head%3Afeature%2Fb-hafta2-planlama) | ✅ |
| Şevval (C) | Açı doğrulama (yalnızca 0/30/60/90°); uç düğüm geçersiz komutu reddediyor; Gazebo'da test | [PR](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pulls?q=head%3Afeature%2Fc-hafta2) | ✅ |
| Elif (D) | Ubuntu 20.04 + ROS Noetic kurulumu; RViz dijital ikiz (parsel renkleri, açık/eşik/litre, vana açısı); `demo.launch` ile uçtan uca sistem | [PR](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pulls?q=head%3Afeature%2Fd-hafta2-dijital-ikiz) | ✅ |

Hafta 1'de "Hafta 2'de uygulanacak" olarak önceden yazılan testlerin tamamı artık geçiyor.

## Veri akışı (hafta sonu)
cat >> docs/haftalik/hafta-02.md <<'EOF'

## Görseller

**Kübra: Karar düğümü 4 parselin su ihtiyacını hesaplıyor**
![Karar log](img/a_h2_karar_log.png)
![Demand topic](img/a_h2_demand_topic.png)

**Dilan: Sulama planı (pompa 120 L/dk, pencere 05:00–09:00)**
![Plan](img/b_h2_plan.png)

**Şevval: Geçersiz açı (45°) reddediliyor**
![45 reddedildi](img/c_h2_reddedildi_45.png)

**Şevval: Açı doğrulama kodu**

| validate_angle | Uç düğüm |
|---|---|
| ![](img/c_h2_kod_validate.png) | ![](img/c_h2_kod.png) |

**Elif: RViz dijital ikiz**
![Dijital ikiz](img/d_h2_dijital_ikiz.png)
![Vana açısı](img/d_h2_vana_acisi.png)

## Karşılaşılan sorunlar ve çözümleri

| Sorun | Çözüm |
|---|---|
| Domates, mısır ve şeker pancarının ihtiyacı 4 saatlik sulama penceresine sığmıyor | Algoritma uyarı veriyor; karar Hafta 3'e bırakıldı (aşağıya bakın) |
| Elif'in bilgisayarında ROS yoktu (Ubuntu 22.04) | WSL'e Ubuntu 20.04 + ROS Noetic kuruldu |
| Aynı anda iki `demo.launch` çalışınca aynı isimli düğümler birbirini kapattı | Tek launch çalıştırma kuralı; komutlar ayrı terminalden gönderiliyor |
| Terminalde şifre ekranına yapıştırılan token bozuluyordu | Token önce `read T` ile alınıp push adresine veriliyor |
| nano'da Ctrl + Z dosyayı dondurdu | `kill` ile kapatıldı; nano kısayolları not edildi |

## Açık soru (Hafta 3)
Pencereye sığmayan parseller için seçenekler: kısmi sulama, ertesi güne aktarma ya da pencereyi
genişletmek. Ekip kararı bekleniyor.

## Hafta 3 planı
- **Kübra (A):** Verilen suyu açıktan düşmek; yağış ertelemesi senaryoları
- **Dilan (B):** Planın saati gelince vanalara komut göndermek; pencere kararını uygulamak
- **Şevval (C):** Debi modeli, `ValveState` yayını, 4 vana Gazebo'da, PID ayarı
- **Elif (D):** RViz'de plan ve gerçekleşen karşılaştırması; tek launch ile tüm sistem

## Not
Kodun bir kısmı yapay zekâ asistanı (Claude) yardımıyla yazıldı. Kurulumlar, testler,
ROS/Gazebo/RViz doğrulamaları ve ekran görüntüleri ekip üyeleri tarafından yapıldı.
