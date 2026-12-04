
import pytest

from batterylab.characterization import (
    integrate_discharge_capacity_ah
)


def test_integrate_constant_current():
    result = integrate_discharge_capacity_ah(
        time_s=[1, 2, 3],
        current_a=[-1, -1, -1]
    )

    assert result == pytest.approx(3 / 3600)


def test_integrate_variable_current():
    result = integrate_discharge_capacity_ah(
        time_s=[0, 1, 2],
        current_a=[-1, -2, -3]
    )

    assert result == pytest.approx(4 / 3600)


def test_reject_invalid_time():
    with pytest.raises(ValueError):
        integrate_discharge_capacity_ah(
            time_s=[0, 2, 1],
            current_a=[-1, -1, -1]
        )


def test_reject_mismatched_data():
    with pytest.raises(ValueError):
        integrate_discharge_capacity_ah(
            time_s=[0, 1],
            current_a=[-1]
        )


from batterylab.characterization import interpolate_ocv


SAMPLE_OCV_POINTS = [
    {"soc_fraction": 0.0, "ocv_mean_v": 3.30},
    {"soc_fraction": 0.5, "ocv_mean_v": 3.70},
    {"soc_fraction": 1.0, "ocv_mean_v": 4.20}
]


def test_interpolate_ocv_midpoint():
    result = interpolate_ocv(0.75, SAMPLE_OCV_POINTS)

    assert result == pytest.approx(3.95)


def test_interpolate_ocv_exact_point():
    result = interpolate_ocv(0.5, SAMPLE_OCV_POINTS)

    assert result == pytest.approx(3.70)


def test_interpolate_ocv_rejects_out_of_range():
    with pytest.raises(ValueError):
        interpolate_ocv(1.2, SAMPLE_OCV_POINTS)
