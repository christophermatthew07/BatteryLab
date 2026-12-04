
import csv
import io
import json
import math


NUMERIC_FIELDS = (
    "time_s",
    "current_a",
    "soc_fraction",
    "terminal_voltage_v",
    "discharged_capacity_ah",
    "power_w",
    "energy_wh"
)


def validate_export_results(results):
    """Validate simulation results before exporting."""

    if not isinstance(results, dict):
        raise TypeError("Simulation results must be a dictionary.")

    arrays = {}

    for field in NUMERIC_FIELDS:

        if field not in results:
            raise ValueError(f"Missing simulation field: {field}")

        values = results[field]

        if not isinstance(values, (list, tuple)):
            raise TypeError(f"{field} must be a list.")

        if len(values) < 2:
            raise ValueError("At least two simulation points are required.")

        for value in values:

            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError(f"{field} must contain numeric values.")

            if not math.isfinite(value):
                raise ValueError(f"{field} must contain finite values.")

        arrays[field] = values

    lengths = {len(values) for values in arrays.values()}

    if len(lengths) != 1:
        raise ValueError("Simulation arrays must have equal lengths.")

    if not isinstance(results.get("summary"), dict):
        raise ValueError("Simulation summary is missing.")

    return arrays


def simulation_to_csv(results):
    """Convert simulation time-series results into CSV text."""

    arrays = validate_export_results(results)

    output = io.StringIO(newline="")

    writer = csv.writer(output)

    writer.writerow([
        "time_s",
        "current_a",
        "soc_fraction",
        "soc_percent",
        "terminal_voltage_v",
        "power_w",
        "cumulative_energy_wh",
        "discharged_capacity_ah"
    ])

    for index in range(len(arrays["time_s"])):

        soc = arrays["soc_fraction"][index]

        writer.writerow([
            arrays["time_s"][index],
            arrays["current_a"][index],
            soc,
            soc * 100,
            arrays["terminal_voltage_v"][index],
            arrays["power_w"][index],
            arrays["energy_wh"][index],
            arrays["discharged_capacity_ah"][index]
        ])

    return output.getvalue()


def simulation_to_json(results):
    """Convert simulation results and summary into JSON text."""

    validate_export_results(results)

    return json.dumps(
        results,
        indent=4,
        allow_nan=False
    )
