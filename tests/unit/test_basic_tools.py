import pytest

from app.tools.basic import calculate, convert_units, local_time


def test_calculate_basic_expression():
    assert calculate("(25 + 5) * 3") == "90"


def test_calculate_rejects_code_execution():
    with pytest.raises(ValueError):
        calculate("__import__('os').system('echo unsafe')")


def test_calculate_rejects_division_by_zero():
    with pytest.raises(ValueError):
        calculate("10 / 0")


def test_convert_length():
    assert convert_units(12, "km", "m") == "12 km = 12000 m"


def test_convert_temperature():
    assert convert_units(0, "c", "f") == "0 °C = 32 °F"


def test_convert_rejects_incompatible_units():
    with pytest.raises(ValueError):
        convert_units(1, "km", "kg")


def test_local_time_uses_valid_timezone():
    assert "Europe/Berlin" not in local_time("Europe/Berlin")
