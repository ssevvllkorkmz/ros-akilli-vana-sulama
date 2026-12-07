"""Fail-safe karar testleri. Sorumlu: Kişi D - Hafta 4."""
from valve_edge_node.valve_logic import should_failsafe


def test_yeni_heartbeat_normal():
    assert should_failsafe(10.0, 9.5, 3.0) is False


def test_tam_sinirda_normal():
    assert should_failsafe(13.0, 10.0, 3.0) is False


def test_zaman_asimi_kapat():
    assert should_failsafe(13.1, 10.0, 3.0) is True


def test_hic_heartbeat_yoksa_kapat():
    assert should_failsafe(10.0, None, 3.0) is True
