"""Verilen suyun açıktan düşülmesi testleri (Hafta 3 - A)."""
import pytest

from irrigation_decision.water_balance import compute_demand, delivered_increase, liters_to_mm

PARCEL = {"id": "parcel_1", "crop": "domates", "area_m2": 400, "kc": 1.15,
          "taw_mm": 60, "mad": 0.40, "max_flow_lpm": 60}
DRY = {"dates": ["2026-12-14", "2026-12-15", "2026-12-16"],
       "precipitation_mm": [0.0, 0.0, 0.0], "et0_mm": [2.0, 2.0, 2.0]}


def test_liters_to_mm():
    assert liters_to_mm(400, 400) == pytest.approx(1.0)
    assert liters_to_mm(6000, 300) == pytest.approx(20.0)
    assert liters_to_mm(100, 0) == 0.0


@pytest.mark.parametrize("prev,cur,expected", [
    (10.0, 15.0, 5.0),    # sulama sürüyor
    (15.0, 15.0, 0.0),    # değişiklik yok
    (50.0, 3.0, 3.0),     # sayaç sıfırlandı: yeni sulama
])
def test_delivered_increase(prev, cur, expected):
    assert delivered_increase(prev, cur) == pytest.approx(expected)


def test_irrigation_reduces_deficit():
    # 22 + 1.15*2 - 10 = 14.3 mm < RAW 24 -> artık sulama gerekmez
    d = compute_demand(PARCEL, DRY, {"deficit_mm": 22.0, "irrigation_mm": 10.0})
    assert d["deficit_mm"] == pytest.approx(14.3)
    assert d["volume_liters"] == pytest.approx(0.0)


def test_without_irrigation_key_behaves_as_week2():
    d = compute_demand(PARCEL, DRY, {"deficit_mm": 22.0})
    assert d["deficit_mm"] == pytest.approx(24.3)


def test_over_irrigation_does_not_go_negative():
    d = compute_demand(PARCEL, DRY, {"deficit_mm": 5.0, "irrigation_mm": 50.0})
    assert d["deficit_mm"] == pytest.approx(0.0)
