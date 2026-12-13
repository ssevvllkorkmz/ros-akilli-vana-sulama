# Deney ölçümleri

Kaynak: `deney_kaydet.sh` ile kaydedilen rosbag; `grafik_ciz.py` ile hesaplandı.
Hızlandırma katsayısı: x60

## Pompa

| Ölçüm | Değer |
|---|---|
| En yüksek toplam debi | 117.9 L/dk |
| Pompa kapasitesi | 120 L/dk |
| Kapasite aşıldı mı? | Hayır |

## Vana adım yanıtı (Gazebo)

| Parsel | Hedef | Gecikme (komut → hareket) | Yükselme (%10–90) | Aşım | Oturma (±2°) |
|---|---|---|---|---|---|
| parcel_1 (domates) | 90° | 0.09 s | 1.45 s | 0.0 % | 2.25 s |
| parcel_2 (mısır) | 90° | 0.06 s | 1.50 s | 0.0 % | 2.25 s |
| parcel_3 (biber) | 30° | 0.07 s | 0.90 s | 0.0 % | 1.15 s |
| parcel_4 (şeker pancarı) | 30° | 0.30 s | 0.90 s | 0.0 % | 1.15 s |

## Fail-safe

| Deneme | Kesinti | Kapanma süresi | Toparlanma süresi | FAILSAFE olan vana |
|---|---|---|---|---|
| 1 | 6.5 s | 3.20 s | 0.71 s | 4 |
| 2 | 6.5 s | 3.01 s | 1.15 s | 4 |
| 3 | 6.5 s | 3.05 s | 1.17 s | 4 |
| 4 | 6.4 s | 3.07 s | 0.62 s | 4 |
| 5 | 6.5 s | 3.12 s | 0.63 s | 4 |

- Kapanma süresi (ortalama): 3.09 ± 0.07 s (n=5)
- Toparlanma süresi (ortalama): 0.86 ± 0.28 s (n=5)
