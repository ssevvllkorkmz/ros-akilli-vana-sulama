"""Senaryo testleri: kuru hafta, yağışlı gün, kapasite aşımı. Hafta 4."""
from irrigation_scheduler.dispatch import step
from irrigation_scheduler.planner import make_plan, usage_at

PARCELS = [
    {"id": "parcel_1", "max_flow_lpm": 60},
    {"id": "parcel_2", "max_flow_lpm": 80},
    {"id": "parcel_3", "max_flow_lpm": 45},
    {"id": "parcel_4", "max_flow_lpm": 70},
]
START, END = 5 * 60, 9 * 60


def demand(pid, volume, priority, postponed=False):
    return {"parcel_id": pid, "volume_liters": volume, "priority": priority, "postponed": postponed}


def peak(slots):
    """Planın herhangi bir anındaki en yüksek toplam debi."""
    return max((usage_at(slots, s["start_min"]) for s in slots), default=0.0)




# --- Senaryo 1: Kuru hafta (yağış yok, tüm parsellerin açığı büyük) ---
KURU = [
    demand("parcel_1", 30000, 2.0),
    demand("parcel_2", 80000, 1.8),
    demand("parcel_3", 13000, 2.1),
    demand("parcel_4", 49000, 1.8),
]


def test_kuru_hafta_pompa_asilmiyor():
    slots = make_plan(KURU, PARCELS, 120.0, START, END)
    assert slots
    assert peak(slots) <= 120.0 + 1e-6


def test_kuru_hafta_pencere_disina_tasmiyor():
    for s in make_plan(KURU, PARCELS, 120.0, START, END):
        assert START <= s["start_min"]
        assert s["start_min"] + s["duration_min"] <= END + 1e-6


def test_kuru_hafta_en_acil_parsel_once():
    slots = {s["parcel_id"]: s for s in make_plan(KURU, PARCELS, 120.0, START, END)}
    assert slots["parcel_3"]["start_min"] == START
    assert slots["parcel_3"]["angle_deg"] == 90.0


def test_kuru_hafta_kismi_sulama():
    slots = {s["parcel_id"]: s for s in make_plan(KURU, PARCELS, 120.0, START, END)}
    assert slots["parcel_3"]["planned_volume_liters"] < 13000
    assert "parcel_2" not in slots



# --- Senaryo 2: Yağışlı gün (tüm parseller ertelendi) ---
def test_yagisli_gun_plan_bos():
    yagis = [demand(p["id"], 5000, 1.5, postponed=True) for p in PARCELS]
    assert make_plan(yagis, PARCELS, 120.0, START, END) == []


def test_yagisli_gun_acik_vana_kapaniyor():
    active = {"parcel_1": 90.0}
    assert step([], 1000.0, active) == [("parcel_1", 0.0, 0.0)]
    assert active == {}


# --- Senaryo 3: Kapasite aşımı (pompa küçük) ---
def test_kucuk_pompa_aci_dusuruluyor():
    talep = [demand("parcel_1", 3600, 2.0), demand("parcel_3", 2700, 1.5)]
    slots = {s["parcel_id"]: s for s in make_plan(talep, PARCELS, 50.0, START, END)}
    assert peak(list(slots.values())) <= 50.0 + 1e-6
    assert slots["parcel_1"]["angle_deg"] == 60.0
    assert slots["parcel_3"]["start_min"] > START


def test_cok_kucuk_pompa_sigmayan_parsel_planlanmiyor():
    talep = [demand("parcel_1", 3600, 2.0), demand("parcel_3", 2700, 1.5)]
    slots = {s["parcel_id"]: s for s in make_plan(talep, PARCELS, 15.0, START, END)}
    assert "parcel_1" not in slots
    assert slots["parcel_3"]["angle_deg"] == 30.0
