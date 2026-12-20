"""RViz sahnesi testleri. Sorumlu: Kişi D."""
import pytest

from irrigation_viz.scene import (PEN, PIPE_IDLE, WATER, field_bounds, house_center, pipe_color,
                                  roof_triangles, scene_items)

PARCELS = [{"id": "parcel_%d" % (i + 1), "position": {"x": x, "y": y}}
           for i, (x, y) in enumerate([(0.0, 0.0), (2.0, 0.0), (0.0, 2.0), (2.0, 2.0)])]


def test_tarla_sinirlari():
    assert field_bounds(PARCELS) == pytest.approx((-0.9, 2.9, -0.9, 2.9))


def test_boru_rengi():
    assert pipe_color(45.0) == WATER
    assert pipe_color(0.0) == PIPE_IDLE


def test_cati_alti_ucgen():
    assert len(roof_triangles(1.8, 1.4, 0.6)) == 18


def test_kol_borulari_debiye_gore_renkleniyor():
    items = scene_items(PARCELS, {"parcel_3": 45.0})
    kollar = {tuple(b["points"][1][:2]): b["color"] for b in items if b["ns"] == "scene_pipe_branch"}
    assert len(kollar) == 4
    assert kollar[(0.0, 2.0)] == WATER        # parcel_3 akıyor
    assert kollar[(2.0, 0.0)] == PIPE_IDLE    # parcel_2 kapalı


def test_ana_boru_su_akinca_mavi():
    ana = lambda flows: [i for i in scene_items(PARCELS, flows) if i["ns"] == "scene_pipe_main"][0]
    assert ana({"parcel_1": 60.0})["color"] == WATER
    assert ana({})["color"] == PIPE_IDLE


def test_cim_parsellerin_altinda():
    cim = scene_items(PARCELS, {})[0]
    assert cim["ns"] == "scene_grass"
    assert cim["pos"][2] + cim["scale"][2] / 2 < -0.02   # parseller z=-0.02..0 arasında


def test_ev_tarlaya_yakin_ama_ustunde_degil():
    x0, _, _, y1 = field_bounds(PARCELS)
    hx, hy = house_center(PARCELS)
    assert hx + 0.8 < x0                  # ev (1.6 m genişlik) tarlanın solunda
    assert x0 - (hx + 0.8) < 1.5          # ama yakın


def test_cim_ve_cicekler_tarlaya_dusmuyor():
    x0, x1, y0, y1 = field_bounds(PARCELS)
    for item in scene_items(PARCELS, {}):
        if item["ns"] in ("scene_tufts", "scene_flowers"):
            for x, y, _ in item["points"]:
                assert not (x0 <= x <= x1 and y0 <= y <= y1)


def test_sahne_her_seferinde_ayni():
    assert scene_items(PARCELS, {}) == scene_items(PARCELS, {})


def test_her_parselde_bir_vana_kolu_durumu_gosteriyor():
    items = scene_items(PARCELS, {"parcel_1": 60.0})
    kollar = [i for i in items if i["ns"] == "scene_valve_handle"]
    assert len(kollar) == 4
    assert sorted(k["color"] == WATER for k in kollar) == [False, False, False, True]


def test_pompa_ve_depo_etiketli():
    yazilar = {i["text"] for i in scene_items(PARCELS, {}) if i["type"] == "text"}
    assert yazilar == {"SU DEPOSU", "POMPASIZ: CAZIBE ILE AKAR"}


def test_hizlandirma_yazisi_sadece_demoda():
    yazilar = lambda ts: [i["text"] for i in scene_items(PARCELS, {}, ts) if i["type"] == "text"]
    assert not any("HIZLANDIRILMIS" in t for t in yazilar(1.0))
    assert "HIZLANDIRILMIS DEMO x60" in yazilar(60.0)


def test_kopek_tarlaya_yakin_ama_tarlada_degil():
    x0, x1, y0, y1 = field_bounds(PARCELS)
    govde = [i for i in scene_items(PARCELS, {}) if i["ns"] == "scene_dog" and i["type"] == "sphere"][0]
    x, y, _ = govde["pos"]
    assert not (x0 <= x <= x1 and y0 <= y <= y1)
    assert abs(x - x1) < 1.5 and abs(y - y1) < 1.5


def test_inekler_agilin_icinde():
    x0, x1, y0, y1 = PEN
    govdeler = [i for i in scene_items(PARCELS, {}) if i["ns"] == "scene_cow" and i["type"] == "sphere"]
    assert len(govdeler) == 3
    for g in govdeler:
        x, y, _ = g["pos"]
        assert x0 < x < x1 and y0 < y < y1
