
import math


def integrate_discharge_capacity_ah(time_s, current_a):
    """
    Calculate discharged capacity using trapezoidal integration.
    """

    if len(time_s) != len(current_a):
        raise ValueError("Time and current lengths must match.")

    if len(time_s) < 2:
        raise ValueError("At least two measurements are required.")

    for value in time_s + current_a:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError("All measurements must be numeric.")

        if not math.isfinite(value):
            raise ValueError("Measurements must be finite.")

    if time_s[0] < 0:
        raise ValueError("Time cannot be negative.")

    for i in range(1, len(time_s)):
        if time_s[i] <= time_s[i - 1]:
            raise ValueError("Time must be strictly increasing.")

    # Account for the initial interval before the first measurement.
    total_as = abs(current_a[0]) * time_s[0]

    # Trapezoidal integration.
    for i in range(1, len(time_s)):
        dt = time_s[i] - time_s[i - 1]

        average_current = (
            abs(current_a[i]) + abs(current_a[i - 1])
        ) / 2

        total_as += average_current * dt

    return total_as / 3600


def interpolate_ocv(soc_fraction, ocv_points):
    """
    Estimate OCV using linear interpolation
    between measured SoC-OCV points.
    """

    import math

    if (
        isinstance(soc_fraction, bool)
        or not isinstance(soc_fraction, (int, float))
    ):
        raise TypeError("SoC must be numeric.")

    if not math.isfinite(soc_fraction):
        raise ValueError("SoC must be finite.")

    if not 0 <= soc_fraction <= 1:
        raise ValueError("SoC must be between 0 and 1.")

    if len(ocv_points) < 2:
        raise ValueError("At least two OCV points are required.")

    points = []

    for row in ocv_points:
        soc = float(row["soc_fraction"])
        voltage = float(row["ocv_mean_v"])

        if not math.isfinite(soc) or not math.isfinite(voltage):
            raise ValueError("OCV data must be finite.")

        points.append((soc, voltage))

    points.sort(key=lambda point: point[0])

    for index in range(1, len(points)):
        if points[index][0] <= points[index - 1][0]:
            raise ValueError("SoC points must be unique.")

    if soc_fraction < points[0][0] or soc_fraction > points[-1][0]:
        raise ValueError("SoC is outside the measured OCV range.")

    for index in range(len(points) - 1):

        soc_low, voltage_low = points[index]
        soc_high, voltage_high = points[index + 1]

        if soc_low <= soc_fraction <= soc_high:

            ratio = (
                (soc_fraction - soc_low)
                / (soc_high - soc_low)
            )

            return voltage_low + ratio * (
                voltage_high - voltage_low
            )

    raise ValueError("Unable to interpolate OCV.")

