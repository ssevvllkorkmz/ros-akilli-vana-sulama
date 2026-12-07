"""dispatch.step testleri."""
from irrigation_scheduler.dispatch import step

SLOT = {"parcel_id": "parcel_3", "angle_deg": 90.0, "start_s": 1000.0, "end_s": 1600.0}


def test_nothing_before_start():
    assert step([SLOT], 999.0, {}) == []


def test_opens_at_start():
    active = {}
    assert step([SLOT], 1000.0, active) == [("parcel_3", 90.0, 600.0)]
    assert active == {"parcel_3": 90.0}


def test_no_repeat_while_open():
    active = {"parcel_3": 90.0}
    assert step([SLOT], 1200.0, active) == []


def test_closes_at_end():
    active = {"parcel_3": 90.0}
    assert step([SLOT], 1600.0, active) == [("parcel_3", 0.0, 0.0)]
    assert active == {}


def test_closes_if_removed_from_plan():
    active = {"parcel_3": 90.0}
    assert step([], 1200.0, active) == [("parcel_3", 0.0, 0.0)]


from irrigation_scheduler.dispatch import reconcile


def test_reconcile_failsafe_sonrasi_yeniden_gonderir():
    active = {"parcel_3": 90.0}
    assert reconcile(active, "parcel_3", 0.0, True) is True
    assert step([SLOT], 1200.0, active) == [("parcel_3", 90.0, 400.0)]


def test_reconcile_failsafe_surerken_bekler():
    active = {"parcel_3": 90.0}
    assert reconcile(active, "parcel_3", 0.0, False) is False
    assert active == {"parcel_3": 90.0}


def test_reconcile_ayni_aciysa_dokunmaz():
    active = {"parcel_3": 90.0}
    assert reconcile(active, "parcel_3", 90.0, True) is False
