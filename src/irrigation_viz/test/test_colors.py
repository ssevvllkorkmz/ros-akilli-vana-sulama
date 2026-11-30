"""Dijital ikiz renk/yazı kuralları testleri."""
import pytest

from irrigation_viz.colors import COLORS, LABELS, label, status

PARCEL = {"id": "parcel_1", "crop": "domates"}


def demand(deficit, raw=40.0, volume=0.0, postponed=False):
    return {"deficit_mm": deficit, "raw_mm": raw, "volume_liters": volume, "postponed": postponed}


@pytest.mark.parametrize("deficit,expected", [
    (0.0, "yeterli"),
    (31.9, "yeterli"),      # oran 0.7975
    (32.0, "yaklasiyor"),   # oran 0.8
    (39.9, "yaklasiyor"),
    (40.0, "sulanacak"),    # oran 1.0
    (55.0, "sulanacak"),
])
def test_status_by_ratio(deficit, expected):
    assert status(demand(deficit)) == expected


def test_postponed_overrides_ratio():
    assert status(demand(55.0, postponed=True)) == "ertelendi"


def test_no_data():
    assert status(None) == "veri_yok"
    assert status(demand(10.0, raw=0.0)) == "veri_yok"


def test_every_status_has_color_and_label():
    for s in ("veri_yok", "yeterli", "yaklasiyor", "sulanacak", "ertelendi"):
        assert len(COLORS[s]) == 3 and all(0.0 <= c <= 1.0 for c in COLORS[s])
        assert LABELS[s]


def test_label_contents():
    text = label(PARCEL, demand(40.2, raw=39.2, volume=16085), valve_angle=60)
    assert "parcel_1 (domates)" in text
    assert "SULANACAK" in text
    assert "acik 40.2 / esik 39.2 mm" in text
    assert "16085 L" in text
    assert "vana 60 derece" in text


def test_label_without_data_or_volume():
    assert label(PARCEL, None) == "parcel_1 (domates)\nVERI YOK"
    assert "L" not in label(PARCEL, demand(10.0)).split("\n")[-1]


def test_label_is_ascii():
    # RViz Türkçe karakter gösteremiyor
    text = label(PARCEL, demand(40.0, volume=100, postponed=True), valve_angle=30)
    assert text.isascii()
