"""Plan / gerçekleşen yazı ve ilerleme testleri (Hafta 3 - D)."""
import pytest

from irrigation_viz.colors import actual_line, plan_line, progress


def test_plan_line():
    assert plan_line("05:00", "07:25", 90.0, 6542.6) == "PLAN 05:00-07:25  90 derece  6543 L"


def test_actual_line_with_plan():
    assert actual_line(89.81, 44.9, 1250.4, 6543.0) == "GERCEK 89.8 derece  44.9 L/dk  1250 / 6543 L"


def test_actual_line_without_plan():
    assert actual_line(0.0, 0.0, 0.0) == "GERCEK 0.0 derece  0.0 L/dk  0 L"


def test_progress():
    assert progress(0, 1000) == 0.0
    assert progress(250, 1000) == pytest.approx(0.25)
    assert progress(1000, 1000) == 1.0
    assert progress(1200, 1000) == 1.0
    assert progress(100, 0) == 0.0
    assert progress(100, None) == 0.0


def test_lines_are_ascii():
    assert plan_line("05:00", "06:00", 60, 100).isascii()
    assert actual_line(30, 20, 10, 100).isascii()
