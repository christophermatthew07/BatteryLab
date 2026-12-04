import math

from batterylab.web import create_app


MAX_SIMULATION_STEPS = 1_000_000


def validate_inputs(payload):
    """
    Validate battery simulation inputs.
    """

    if not isinstance(payload, dict):
        raise TypeError("Input must be a dictionary.")

    required_fields = [
        "capacity_ah",
        "initial_soc",
        "current_a",
        "duration_s",
        "time_step_s"
    ]

    values = {}

    for field in required_fields:
        if field not in payload:
            raise ValueError(f"Missing input: {field}")

        value = payload[field]

        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError(f"{field} must be numeric.")

        if not math.isfinite(value):
            raise ValueError(f"{field} must be finite.")

        values[field] = float(value)

    capacity = values["capacity_ah"]
    soc = values["initial_soc"]
    current = values["current_a"]
    duration = values["duration_s"]
    time_step = values["time_step_s"]

    if capacity <= 0:
        raise ValueError("Capacity must be positive.")

    if not 0 <= soc <= 1:
        raise ValueError("SoC must be between 0 and 1.")

    if current < 0:
        raise ValueError("Discharge current cannot be negative.")

    if duration <= 0:
        raise ValueError("Duration must be positive.")

    if time_step <= 0 or time_step > duration:
        raise ValueError("Invalid time step.")

    if math.ceil(duration / time_step) > MAX_SIMULATION_STEPS:
        raise ValueError("Simulation contains too many steps.")

    max_current = payload.get("max_current_a")

    if max_current is not None:

        if (
            isinstance(max_current, bool)
            or not isinstance(max_current, (int, float))
            or not math.isfinite(max_current)
            or max_current <= 0
        ):
            raise ValueError("Invalid maximum discharge current.")

        if current > max_current:
            raise ValueError("Discharge current exceeds the battery limit.")

    return values


def calculate_discharged_capacity_ah(current_a, duration_s):
    """
    Calculate discharged capacity in Ah.
    """

    values = (current_a, duration_s)

    if any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in values):
        raise TypeError("Inputs must be numeric.")

    if not all(math.isfinite(v) for v in values):
        raise ValueError("Inputs must be finite.")

    if current_a < 0 or duration_s < 0:
        raise ValueError("Inputs cannot be negative.")

    return current_a * duration_s / 3600


def calculate_soc_after_interval(
    initial_soc,
    current_a,
    capacity_ah,
    duration_s
):
    """
    Calculate remaining SoC after constant-current discharge.
    """

    values = (initial_soc, current_a, capacity_ah, duration_s)

    if any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in values):
        raise TypeError("Inputs must be numeric.")

    if not all(math.isfinite(v) for v in values):
        raise ValueError("Inputs must be finite.")

    if not 0 <= initial_soc <= 1:
        raise ValueError("Initial SoC must be between 0 and 1.")

    if current_a < 0 or duration_s < 0 or capacity_ah <= 0:
        raise ValueError("Invalid discharge parameters.")

    discharged_ah = calculate_discharged_capacity_ah(
        current_a,
        duration_s
    )

    remaining_ah = max(
        initial_soc * capacity_ah - discharged_ah,
        0
    )

    return remaining_ah / capacity_ah


def main():
    app = create_app()
    app.run(debug=True)


if __name__ == "__main__":
    main()