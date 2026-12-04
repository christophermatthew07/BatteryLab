
import math

from batterylab.battery import calculate_terminal_voltage
from batterylab.profiles import (
    validate_load_profile,
    get_current_at_time,
    get_next_profile_boundary
)


def simulate_discharge(
    capacity_ah,
    initial_soc,
    duration_s,
    time_step_s,
    load_profile,
    ocv_points,
    effective_resistance_ohm,
    cutoff_voltage_v
):
    """Simulate battery discharge over time."""

    parameters = (
        capacity_ah,
        initial_soc,
        duration_s,
        time_step_s,
        effective_resistance_ohm,
        cutoff_voltage_v
    )

    if any(
        isinstance(value, bool) or not isinstance(value, (int, float))
        for value in parameters
    ):
        raise TypeError("Simulation parameters must be numeric.")

    if not all(math.isfinite(value) for value in parameters):
        raise ValueError("Simulation parameters must be finite.")

    if capacity_ah <= 0:
        raise ValueError("Capacity must be positive.")

    if not 0 <= initial_soc <= 1:
        raise ValueError("Initial SoC must be between 0 and 1.")

    if duration_s <= 0 or time_step_s <= 0:
        raise ValueError("Invalid simulation duration or time step.")

    if effective_resistance_ohm <= 0 or cutoff_voltage_v <= 0:
        raise ValueError("Invalid resistance or cutoff voltage.")

    if math.ceil(duration_s / time_step_s) > 1_000_000:
        raise ValueError("Simulation contains too many steps.")

    profile = validate_load_profile(load_profile, duration_s)

    results = {
        "time_s": [],
        "current_a": [],
        "soc_fraction": [],
        "terminal_voltage_v": [],
        "discharged_capacity_ah": []
    }

    time_s = 0.0
    soc = float(initial_soc)
    discharged_capacity = 0.0
    stop_reason = "duration_reached"

    while True:

        current = get_current_at_time(time_s, profile)

        voltage = calculate_terminal_voltage(
            soc_fraction=soc,
            current_a=current,
            ocv_points=ocv_points,
            effective_resistance_ohm=effective_resistance_ohm
        )

        results["time_s"].append(time_s)
        results["current_a"].append(current)
        results["soc_fraction"].append(soc)
        results["terminal_voltage_v"].append(voltage)
        results["discharged_capacity_ah"].append(
            discharged_capacity
        )

        if voltage <= cutoff_voltage_v:
            stop_reason = "cutoff_voltage_reached"
            break

        if soc <= 0:
            stop_reason = "soc_depleted"
            break

        if time_s >= duration_s - 1e-9:
            break

        next_boundary = get_next_profile_boundary(
            time_s,
            profile
        )

        dt = min(
            time_step_s,
            duration_s - time_s,
            next_boundary - time_s
        )

        if dt <= 0:
            raise ValueError("Invalid simulation time step.")

        discharged_capacity += current * dt / 3600

        soc = max(
            0.0,
            soc - current * dt / (3600 * capacity_ah)
        )

        time_s += dt

        if math.isclose(time_s, duration_s, abs_tol=1e-9):
            time_s = float(duration_s)

    results["summary"] = {
        "final_soc": soc,
        "final_voltage_v": voltage,
        "discharged_capacity_ah": discharged_capacity,
        "simulation_duration_s": time_s,
        "stop_reason": stop_reason
    }

    return results
