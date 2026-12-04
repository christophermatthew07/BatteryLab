import json
import csv
import math
from statistics import median

from batterylab.characterization import interpolate_ocv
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


def load_ocv_curve(file_path):
    """Load measured OCV-SOC data from a processed CSV."""

    points = []

    with open(file_path, "r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        for row in reader:
            points.append({
                "soc_fraction": float(row["soc_fraction"]),
                "ocv_mean_v": float(row["ocv_mean_v"])
            })

    if len(points) < 2:
        raise ValueError("At least two OCV points are required.")

    return points


def load_effective_resistance(file_path):
    """Load resistance estimates and return their median."""

    values = []

    with open(file_path, "r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        for row in reader:
            resistance = float(row["effective_resistance_ohm"])

            if not math.isfinite(resistance) or resistance <= 0:
                raise ValueError("Invalid resistance measurement.")

            values.append(resistance)

    if not values:
        raise ValueError("No resistance measurements found.")

    return median(values)


def calculate_terminal_voltage(
    soc_fraction,
    current_a,
    ocv_points,
    effective_resistance_ohm
):
    """Estimate battery terminal voltage during discharge."""

    if (
        isinstance(current_a, bool)
        or not isinstance(current_a, (int, float))
    ):
        raise TypeError("Current must be numeric.")

    if not math.isfinite(current_a) or current_a < 0:
        raise ValueError("Discharge current must be finite and non-negative.")

    if (
        isinstance(effective_resistance_ohm, bool)
        or not isinstance(effective_resistance_ohm, (int, float))
    ):
        raise TypeError("Resistance must be numeric.")

    if (
        not math.isfinite(effective_resistance_ohm)
        or effective_resistance_ohm <= 0
    ):
        raise ValueError("Resistance must be positive and finite.")

    ocv = interpolate_ocv(soc_fraction, ocv_points)

    voltage_drop = current_a * effective_resistance_ohm

    return ocv - voltage_drop
