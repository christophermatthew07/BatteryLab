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