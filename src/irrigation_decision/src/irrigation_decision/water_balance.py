"""Hava tahminine dayalı sanal su bütçesi (FAO-56 'checkbook'). Sorumlu: Kişi A — Hafta 2.

Formüller (docs/yol_haritasi.md):
    ETc = Kc * ET0
    Pe  = factor * P   (P >= min_mm ise, aksi halde 0)
    D_t = clip(D_{t-1} + ETc - Pe - I_{t-1}, 0, TAW)
    sulama gerekli  <=>  D_t >= RAW = mad * TAW
    hacim [L] = D [mm] * alan [m2]
"""


def effective_rain(precip_mm, factor=0.8, min_mm=5.0):
    if precip_mm >= min_mm:
        return factor * precip_mm
    return 0.0


def update_deficit(prev_deficit_mm, kc, et0_mm, effective_rain_mm, irrigation_mm, taw_mm):
    deficit = prev_deficit_mm + kc * et0_mm - effective_rain_mm - irrigation_mm
    if deficit < 0:
        deficit = 0.0
    if deficit > taw_mm:
        deficit = taw_mm
    return deficit


def compute_demand(parcel, forecast, state):
    """parcel: parcels.yaml'daki tek kayıt, forecast: WeatherForecast alanları,
    state: parsel başına önceki açık. Dönüş: WaterDemand alanlarını içeren dict.
    48 saat içinde açığın >= %70'ini karşılayacak etkili yağış varsa postponed=True."""
    et0 = forecast["et0_mm"][0]
    rain_today = effective_rain(forecast["precipitation_mm"][0])
    deficit = update_deficit(state["deficit_mm"], parcel["kc"], et0, rain_today, state.get("irrigation_mm", 0.0), parcel["taw_mm"])
    raw = parcel["mad"] * parcel["taw_mm"]

    rain_48h = 0.0
    for p in forecast["precipitation_mm"][1:3]:
        rain_48h = rain_48h + effective_rain(p)

    needs_water = deficit >= raw
    postponed = needs_water and rain_48h >= 0.7 * deficit

    if needs_water and not postponed:
        volume = deficit * parcel["area_m2"]
        reason = "Su acigi esigi asti, sulama gerekli"
    elif postponed:
        volume = 0.0
        reason = "48 saat icinde yeterli yagis bekleniyor, sulama ertelendi"
    else:
        volume = 0.0
        reason = "Su acigi esigin altinda"

    return {
        "parcel_id": parcel["id"],
        "etc_mm": parcel["kc"] * et0,
        "effective_rain_mm": rain_today,
        "deficit_mm": deficit,
        "raw_mm": raw,
        "volume_liters": volume,
        "priority": deficit / raw,
        "postponed": postponed,
        "reason": reason,
    }


def liters_to_mm(liters, area_m2):
    """Verilen suyu parsel genelinde mm'ye çevirir: 1 L / 1 m2 = 1 mm."""
    if area_m2 <= 0:
        return 0.0
    return liters / area_m2


def delivered_increase(previous_liters, current_liters):
    """Son okumadan bu yana verilen su [L].

    ValveState.delivered_liters her yeni sulamada sıfırlanır; sayaç geriye düştüyse
    yeni bir sulama başlamıştır ve şimdiki değerin tamamı yeni sudur.
    """
    if current_liters >= previous_liters:
        return current_liters - previous_liters
    return current_liters
