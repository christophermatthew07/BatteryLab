
import math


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
