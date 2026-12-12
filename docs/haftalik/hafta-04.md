# Hafta 4 Raporu: Fail-Safe ve MVP

Etiket: `v0.4-mvp`

## Yapılanlar

| Kişi | İş | PR | Durum |
|---|---|---|---|
| Kübra (A) | Çevrimdışında son geçerli tahmin (48 saat yaş sınırı, geçmiş günler atılıyor, güvenli mod); karar düğümünde eski tahminde güvenli mod, sade loglar | [çevrimdışı](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pulls?q=head%3Afeature%2Fa-hafta4-cevrimdisi), [#28](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pull/28) | ✅ |
| Dilan (B) | Senaryo testleri (kuru hafta, yağışlı gün, kapasite aşımı); ayarlar parametre sunucusundan; fail-safe sonrası komutun yeniden gönderilmesi | [senaryolar](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pulls?q=head%3Afeature%2Fb-hafta4-senaryolar), [kurtarma](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pulls?q=head%3Afeature%2Fb-param-ve-kurtarma) | ✅ |
| Şevval (C) | Uç düğüm ayrı Docker konteynerinde (dağıtıklık kanıtı); uç düğümde fail-safe entegrasyonu; `demo:=true` ile tek komutla demo | [#19](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pull/19), [fail-safe](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pulls?q=head%3Afeature%2Fc-hafta4-failsafe-entegrasyon), [demo](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pulls?q=head%3Afeature%2Fc-demo-tek-komut) | ✅ |
| Elif (D) | Fail-safe kararı `should_failsafe` ve testleri (lider); RViz'de fail-safe gösterimi | [karar](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pulls?q=head%3Afeature%2Fd-hafta4-failsafe), [RViz](https://github.com/ssevvllkorkmz/ros-akilli-vana-sulama/pulls?q=head%3Afeature%2Fd-rviz-failsafe) | ✅ |

## MVP durumu
Tüm sistem tek komutla çalışıyor:

```bash
roslaunch irrigation_bringup demo.launch gazebo:=true demo:=true
```

- Merkez (heartbeat) kesilirse uç düğümler 3 s içinde vanayı 0°'ye kapatıyor, `mode=FAILSAFE`; RViz'de parsel turuncu
- Merkez geri gelince komutlar yeniden gönderiliyor, sulama kaldığı yerden sürüyor
- İnternet yokken son geçerli tahmin kullanılıyor; tahmin çok eskiyse sulama planlanmıyor
- `pytest src`: 103 test geçiyor

## Görseller

**Kübra: Çevrimdışı önbellek, çok eski önbellekte güvenli mod, eski tahminde sulamanın durması**
![Çevrimdışı](img/a_h4_cevrimdisi.png)
![Güvenli mod](img/a_h4_guvenli_mod.png)
![Eski tahmin](img/a_h4_eski_tahmin.png)

**Dilan: Bağlantı dönünce merkez komutu yeniden gönderiyor**
![Kurtarma](img/b_h4_kurtarma.png)

**Şevval: parcel_4 uç düğümü Docker konteynerinde; merkez kapanınca fail-safe ve geri dönüş**
![Docker](img/c_h4_docker_edge.png)
![Fail-safe](img/c_h4_failsafe.png)
![Geri dönüş](img/c_h4_failsafe_geri.png)

**Elif: RViz'de fail-safe (turuncu parsel, "FAIL-SAFE: VANA KAPALI")**
![RViz fail-safe](img/d_h4_rviz_failsafe.png)

## Karşılaşılan sorunlar ve çözümleri

| Sorun | Çözüm |
|---|---|
| Önbellekten okunan tahminin yaşı bilinmiyordu, dünden kalan veride "bugün" yanlış gündü | Önbelleğe alınma zamanı yazılıyor, 48 saatten eskisi kullanılmıyor, geçmiş günler atılıyor |
| Fail-safe sonrası merkez vananın hâlâ açık olduğunu sanıyordu | Merkez `valve/state` dinliyor, farkı görünce komutu yeniden gönderiyor |
| Güvenli modda gelen boş ihtiyaç listesi, dondurulmuş plan yüzünden yok sayılıyordu | Boş liste gelince plan iptal ediliyor, vanalar kapanıyor |
| Demo için elle `rosparam set` komutları gerekiyordu | `demo:=true` launch argümanı |
| Karar düğümü her 5 s'de 4 satır log yazıyordu | Log sadece değer değişince yazılıyor |
| WSL'de Docker servisi `systemctl` ile başlamadı | `sudo dockerd` ile elle başlatıldı (`docs/dagitik.md`) |

## Bilinen sınırlar
- Docker'daki uç düğüm aynı bilgisayarda denendi; iki ayrı makinede `ROS_IP` ayarı gerekiyor, henüz test edilmedi.
- Fail-safe tepki süresi `heartbeat_timeout_s` (3 s) kadardır.

## Sonraki adımlar
- README'nin temiz Ubuntu 20.04 kurulumunda sıfırdan test edilmesi
- Nicel ölçümler ve grafikler; final raporu ve sunum

## Not
Kodun bir kısmı yapay zekâ asistanı (Claude) yardımıyla yazıldı. Kurulumlar, testler,
ROS/Gazebo/RViz doğrulamaları ve ekran görüntüleri ekip üyeleri tarafından yapıldı.
