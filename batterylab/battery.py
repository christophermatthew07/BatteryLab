import json
from pathlib import Path


def load_battery_config(file_path):
    """
    Load battery configuration from a JSON file.
    """

    path = Path(file_path)

    try:
        with path.open("r", encoding="utf-8") as file:
            config = json.load(file)

    except json.JSONDecodeError as error:
        raise ValueError("Invalid JSON configuration.") from error

    if not isinstance(config, dict):
        raise ValueError("Configuration must be a JSON object.")

    required_sections = [
        "battery",
        "model_parameters",
        "simulation_defaults"
    ]

    for section in required_sections:
        if section not in config:
            raise ValueError(f"Missing configuration section: {section}")

    return config