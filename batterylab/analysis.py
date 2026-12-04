import csv
import math

from pathlib import Path
from statistics import fmean, median

from batterylab.characterization import interpolate_ocv


def calculate_power_series(voltage_v, current_a):
    """Calculate electrical power at each simulation point."""

    if len(voltage_v) != len(current_a):
        raise ValueError("Voltage and current lengths must match.")

    if not voltage_v:
        raise ValueError("Simulation data cannot be empty.")

    power = []

    for voltage, current in zip(voltage_v, current_a):

        if isinstance(voltage, bool) or isinstance(current, bool):
            raise TypeError("Measurements must be numeric.")

        if not isinstance(voltage, (int, float)):
            raise TypeError("Voltage must be numeric.")

        if not isinstance(current, (int, float)):
            raise TypeError("Current must be numeric.")

        if not math.isfinite(voltage) or not math.isfinite(current):
            raise ValueError("Measurements must be finite.")

        if current < 0:
            raise ValueError("Discharge current cannot be negative.")

        power.append(voltage * current)

    return power


def calculate_energy_series(time_s, power_w):
    """Calculate cumulative energy using left-step integration."""

    if len(time_s) != len(power_w) or len(time_s) < 2:
        raise ValueError("At least two matching data points are required.")

    if not all(math.isfinite(value) for value in time_s + power_w):
        raise ValueError("Measurements must be finite.")

    energy = [0.0]

    for index in range(len(time_s) - 1):

        dt = time_s[index + 1] - time_s[index]

        if dt <= 0:
            raise ValueError("Time must be strictly increasing.")

        # Current is piecewise constant within each load interval.
        energy_increment = power_w[index] * dt / 3600

        energy.append(energy[-1] + energy_increment)

    return energy


def analyze_simulation(results, capacity_ah):
    """Generate engineering metrics from simulation results."""

    if isinstance(capacity_ah, bool) or not isinstance(capacity_ah, (int, float)):
        raise TypeError("Capacity must be numeric.")

    if not math.isfinite(capacity_ah) or capacity_ah <= 0:
        raise ValueError("Capacity must be positive and finite.")

    time_s = results["time_s"]
    current_a = results["current_a"]
    soc = results["soc_fraction"]
    voltage = results["terminal_voltage_v"]
    discharged = results["discharged_capacity_ah"]

    arrays = [time_s, current_a, soc, voltage, discharged]

    if any(len(array) != len(time_s) for array in arrays):
        raise ValueError("Simulation output arrays must have equal lengths.")

    if len(time_s) < 2:
        raise ValueError("Insufficient simulation results.")

    power = calculate_power_series(voltage, current_a)

    energy = calculate_energy_series(time_s, power)

    duration = time_s[-1] - time_s[0]

    total_energy = energy[-1]
    total_discharged = discharged[-1]
    remaining_capacity = soc[-1] * capacity_ah

    average_power = (
        total_energy / (duration / 3600)
        if duration > 0
        else 0.0
    )

    # Runtime estimate is only meaningful for constant current.
    constant_current = all(
        math.isclose(value, current_a[0], rel_tol=1e-9, abs_tol=1e-12)
        for value in current_a
    )

    if constant_current and current_a[0] > 0:
        remaining_runtime = remaining_capacity / current_a[0]
    else:
        remaining_runtime = None

    summary = {
        "final_soc_percent": soc[-1] * 100,
        "final_soc": soc[-1],
        "final_voltage_v": voltage[-1],
        "minimum_voltage_v": min(voltage),
        "maximum_voltage_v": max(voltage),
        "discharged_capacity_ah": total_discharged,
        "total_discharged_capacity_ah": total_discharged,
        "remaining_capacity_ah": remaining_capacity,
        "energy_delivered_wh": total_energy,
        "average_power_w": average_power,
        "maximum_power_w": max(power),
        "simulation_duration_s": duration,
        "ideal_remaining_runtime_to_zero_soc_h": remaining_runtime,
        "stop_reason": results.get(
            "stop_reason",
            results.get("summary", {}).get("stop_reason", "unknown")
        )
    }

    analyzed = dict(results)
    analyzed["power_w"] = power
    analyzed["energy_wh"] = energy
    analyzed["summary"] = summary

    return analyzed


def interpolate_soc_from_ocv(voltage_v, ocv_points):
    """Estimate SoC from a measured open-circuit voltage."""

    if isinstance(voltage_v, bool) or not isinstance(voltage_v, (int, float)):
        raise TypeError("Voltage must be numeric.")

    if not math.isfinite(voltage_v):
        raise ValueError("Voltage must be finite.")

    if len(ocv_points) < 2:
        raise ValueError("At least two OCV points are required.")

    points = []

    for row in ocv_points:
        soc = float(row["soc_fraction"])
        ocv = float(row["ocv_mean_v"])

        if not math.isfinite(soc) or not math.isfinite(ocv):
            raise ValueError("OCV data must be finite.")

        points.append((ocv, soc))

    points.sort(key=lambda point: point[0])

    for index in range(1, len(points)):
        if points[index][0] <= points[index - 1][0]:
            raise ValueError("OCV values must be unique.")

    if voltage_v < points[0][0] or voltage_v > points[-1][0]:
        raise ValueError("Voltage is outside the measured OCV range.")

    for index in range(len(points) - 1):

        voltage_low, soc_low = points[index]
        voltage_high, soc_high = points[index + 1]

        if voltage_low <= voltage_v <= voltage_high:

            ratio = (
                (voltage_v - voltage_low)
                / (voltage_high - voltage_low)
            )

            return soc_low + ratio * (soc_high - soc_low)

    raise ValueError("Unable to interpolate SoC from OCV.")


def calculate_percentile(values, fraction):
    """Calculate a percentile using linear interpolation."""

    ordered = sorted(values)

    position = (len(ordered) - 1) * fraction

    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)

    return (
        ordered[lower]
        + (ordered[upper] - ordered[lower])
        * (position - lower)
    )


def validate_dst_voltage_model(
    data_file,
    capacity_ah,
    ocv_points,
    effective_resistance_ohm
):
    """Validate the voltage model against CALCE DST measurements."""

    parameters = (capacity_ah, effective_resistance_ohm)

    if any(
        isinstance(value, bool) or not isinstance(value, (int, float))
        for value in parameters
    ):
        raise TypeError("Model parameters must be numeric.")

    if not all(math.isfinite(value) and value > 0 for value in parameters):
        raise ValueError("Model parameters must be positive and finite.")

    required_fields = {
        "test_name",
        "test_time_s",
        "step_index",
        "current_a",
        "voltage_v",
        "charge_capacity_ah",
        "discharge_capacity_ah"
    }

    with Path(data_file).open(
        "r",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        reader = csv.DictReader(file)

        if not reader.fieldnames or not required_fields.issubset(reader.fieldnames):
            raise ValueError("Invalid DST dataset columns.")

        rows = list(reader)

    if not rows:
        raise ValueError("DST dataset is empty.")

    rest_rows = []
    dst_rows = []
    test_names = set()

    numeric_fields = (
        "test_time_s",
        "current_a",
        "voltage_v",
        "charge_capacity_ah",
        "discharge_capacity_ah"
    )

    for row in rows:

        test_names.add(row["test_name"])

        step_index = int(row["step_index"])

        if step_index not in (6, 7):
            continue

        measurement = {
            "test_name": row["test_name"],
            "step_index": step_index
        }

        for field in numeric_fields:

            value = float(row[field])

            if not math.isfinite(value):
                raise ValueError(f"Invalid DST measurement: {field}")

            measurement[field] = value

        if step_index == 6:
            rest_rows.append(measurement)

        else:
            dst_rows.append(measurement)

    if len(test_names) != 1:
        raise ValueError("Each validation file must contain one DST test.")

    if not rest_rows or not dst_rows:
        raise ValueError("DST data must contain step 6 and step 7.")

    rest_rows.sort(key=lambda row: row["test_time_s"])
    dst_rows.sort(key=lambda row: row["test_time_s"])

    rest_end = rest_rows[-1]["test_time_s"]

    # Use the final 300 seconds of the resting period.
    rest_tail = [
        row for row in rest_rows
        if row["test_time_s"] >= rest_end - 300
    ]

    initial_rest_ocv = fmean(
        row["voltage_v"] for row in rest_tail
    )

    # Estimate starting SoC from the measured resting voltage.
    initial_soc = interpolate_soc_from_ocv(
        initial_rest_ocv,
        ocv_points
    )

    # Dataset convention:
    # Negative current = discharge.
    # Positive current = charge.
    initial_net_capacity = (
        dst_rows[0]["discharge_capacity_ah"]
        - dst_rows[0]["charge_capacity_ah"]
    )

    errors = []
    validation_points = []
    excluded_samples = 0

    for row in dst_rows:

        current_measured = row["current_a"]

        # Model validation is limited to discharge samples.
        # Charging and resting samples are not voltage comparisons.
        if current_measured >= -0.05:
            continue

        net_capacity = (
            row["discharge_capacity_ah"]
            - row["charge_capacity_ah"]
        )

        net_discharged_ah = (
            net_capacity - initial_net_capacity
        )

        soc = initial_soc - net_discharged_ah / capacity_ah

        if not 0 <= soc <= 1:
            excluded_samples += 1
            continue

        discharge_current = -current_measured

        predicted_ocv = interpolate_ocv(
            soc,
            ocv_points
        )

        predicted_voltage = (
            predicted_ocv
            - discharge_current * effective_resistance_ohm
        )

        measured_voltage = row["voltage_v"]

        error = predicted_voltage - measured_voltage

        errors.append(error)

        validation_points.append({
            "time_s": row["test_time_s"],
            "current_a": discharge_current,
            "soc_fraction": soc,
            "measured_voltage_v": measured_voltage,
            "predicted_voltage_v": predicted_voltage,
            "voltage_error_v": error
        })

    if not errors:
        raise ValueError("No valid discharge measurements for validation.")

    absolute_errors = [abs(error) for error in errors]

    summary = {
        "test_name": next(iter(test_names)),
        "initial_rest_ocv_v": initial_rest_ocv,
        "initial_soc_fraction": initial_soc,
        "samples_compared": len(errors),
        "samples_excluded_soc_out_of_range": excluded_samples,
        "mean_absolute_error_v": fmean(absolute_errors),
        "root_mean_square_error_v": math.sqrt(
            fmean(error ** 2 for error in errors)
        ),
        "mean_error_v": fmean(errors),
        "median_absolute_error_v": median(absolute_errors),
        "p95_absolute_error_v": calculate_percentile(
            absolute_errors,
            0.95
        ),
        "maximum_absolute_error_v": max(absolute_errors)
    }

    return {
        "summary": summary,
        "points": validation_points
    }

