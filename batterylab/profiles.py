
import math


def validate_load_profile(profile, duration_s):
    """Validate a piecewise-constant discharge current profile."""

    if not isinstance(profile, list) or not profile:
        raise ValueError("Load profile must be a non-empty list.")

    normalized = []

    for segment in profile:
        if not isinstance(segment, dict):
            raise TypeError("Each segment must be a dictionary.")

        try:
            start = segment["start_s"]
            end = segment["end_s"]
            current = segment["current_a"]
        except KeyError as error:
            raise ValueError(f"Missing profile field: {error}") from error

        values = (start, end, current)

        if any(
            isinstance(v, bool) or not isinstance(v, (int, float))
            for v in values
        ):
            raise TypeError("Profile values must be numeric.")

        if not all(math.isfinite(v) for v in values):
            raise ValueError("Profile values must be finite.")

        if start < 0 or end <= start or current < 0:
            raise ValueError("Invalid profile values.")

        normalized.append({
            "start_s": float(start),
            "end_s": float(end),
            "current_a": float(current)
        })

    if not math.isclose(normalized[0]["start_s"], 0.0):
        raise ValueError("Profile must start at zero.")

    for previous, current in zip(normalized, normalized[1:]):
        if not math.isclose(previous["end_s"], current["start_s"]):
            raise ValueError("Profile segments must be continuous.")

    if not math.isclose(normalized[-1]["end_s"], duration_s):
        raise ValueError("Profile must cover the entire simulation.")

    return normalized


def get_current_at_time(time_s, profile):
    """Return the discharge current at a specific time."""

    for index, segment in enumerate(profile):
        if segment["start_s"] <= time_s < segment["end_s"]:
            return segment["current_a"]

        if (
            index == len(profile) - 1
            and math.isclose(time_s, segment["end_s"])
        ):
            return segment["current_a"]

    raise ValueError("No current defined for this time.")


def get_next_profile_boundary(time_s, profile):
    """Return the next current-profile transition."""

    for segment in profile:
        if segment["start_s"] <= time_s < segment["end_s"]:
            return segment["end_s"]

    raise ValueError("No next profile boundary found.")
