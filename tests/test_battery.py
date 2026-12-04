from pathlib import Path

from batterylab.battery import load_battery_config


def test_load_default_battery():

    root = Path(__file__).resolve().parents[1]

    config_path = root / "examples" / "default_battery.json"

    config = load_battery_config(config_path)

    assert config["battery"]["manufacturer"] == "Samsung SDI"
    assert config["battery"]["model"] == "INR18650-20R"

    assert config["model_parameters"]["capacity_ah"] == 2.0

    assert config["model_parameters"]["dc_internal_resistance_ohm"] is None


import pytest

from pathlib import Path

from batterylab.battery import (
    load_ocv_curve,
    load_effective_resistance,
    calculate_terminal_voltage
)


ROOT = Path(__file__).resolve().parents[1]


def test_load_real_ocv_curve():

    path = ROOT / "data/processed/ocv_soc_25c.csv"

    points = load_ocv_curve(path)

    assert len(points) == 11
    assert points[0]["soc_fraction"] == 1.0
    assert points[-1]["soc_fraction"] == 0.0


def test_load_real_effective_resistance():

    path = ROOT / "data/processed/effective_step_resistance_25c.csv"

    resistance = load_effective_resistance(path)

    assert resistance == pytest.approx(0.104202, abs=0.00001)


def test_calculate_terminal_voltage():

    path = ROOT / "data/processed/ocv_soc_25c.csv"

    points = load_ocv_curve(path)

    voltage = calculate_terminal_voltage(
        soc_fraction=0.8,
        current_a=1.0,
        ocv_points=points,
        effective_resistance_ohm=0.104202
    )

    assert voltage == pytest.approx(3.84380256, abs=0.000001)
