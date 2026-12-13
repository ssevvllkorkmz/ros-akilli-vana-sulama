# Rapor için deney özeti (13 Aralık 2026 kaydı, x60 hızlandırılmış demo, Gazebo)

- **Fail-safe:** Beş denemede iletişim kesintisinden sonra dört vananın tamamı ortalama 3,09 ± 0,07 s içinde kapandı (tasarım sınırı 3,2 s = 3 s zaman aşımı + 0,2 s kontrol aralığı). Bağlantı geri geldiğinde vanalar ortalama 0,86 ± 0,28 s içinde yeniden açıldı.
- **Pompa:** En yüksek toplam debi 117,9 L/dk; 120 L/dk kapasite hiç aşılmadı.
- **Vana (PID p=30, d=10):** 90° için yükselme 1,45–1,50 s, oturma 2,25 s; 30° için yükselme 0,90 s, oturma 1,15 s; aşım %0.
- **Deneyle bulunan hata:** Açılışta vana komutu Gazebo kontrolcüsü hazır olmadan gönderiliyordu, vana açılmıyordu. Komut latched yapılarak çözüldü; düzeltmeden sonra komut → hareket gecikmesi 0,06–0,30 s.
- **Açgözlü plan:** Pompa doluyken önceliği yüksek domates beklerken, pompaya sığan biber önce sulandı (boş kapasite dolduruldu).
- **Kısmi sulama:** Mısırın ihtiyacı tek pencereye sığmadı; planlanan 19 200 L verildi, kalan açık ertesi güne kaldı.
- **Gerçek hava verisi:** İlk kayıtta tahmindeki yağış (~12 mm) nedeniyle dört parselden üçünün açığı eşiğin altında kaldı ve sulanmadı (tahmin tabanlı su tasarrufu örneği).

Grafikler: g1_su_acigi.png, g2_pompa_debisi.png, g3_vana_acisi.png, g4_failsafe.png, g5_plan.png
Ölçüm tablosu: metrikler.md (grafik_ciz.py yeniden çalıştırılınca güncellenir)
Kayıt: tools/deney/deney_kaydet.sh, demo: roslaunch irrigation_bringup demo.launch gazebo:=true demo:=true demo_deficit:=1.6
