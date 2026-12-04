import pytest

from project import (
    validate_inputs,
    calculate_discharged_capacity_ah,
    calculate_soc_after_interval
)


def test_validate_inputs():

    payload = {
        "capacity_ah": 2.0,
        "initial_soc": 1.0,
        "current_a": 0.4,
        "duration_s": 3600,
        "time_step_s": 1
    }

    result = validate_inputs(payload)

    assert result["capacity_ah"] == 2.0
    assert result["current_a"] == 0.4


def test_validate_inputs_rejects_negative_current():

    payload = {
        "capacity_ah": 2.0,
        "initial_soc": 1.0,
        "current_a": -0.5,
        "duration_s": 3600,
        "time_step_s": 1
    }

    with pytest.raises(ValueError):
        validate_inputs(payload)


def test_calculate_discharged_capacity_ah():

    result = calculate_discharged_capacity_ah(
        current_a=0.4,
        duration_s=3600
    )

    assert result == pytest.approx(0.4)


def test_calculate_soc_after_interval():

    result = calculate_soc_after_interval(
        initial_soc=1.0,
        current_a=0.4,
        capacity_ah=2.0,
        duration_s=3600
    )

    assert result == pytest.approx(0.8)


def test_calculate_soc_never_negative():

    result = calculate_soc_after_interval(
        initial_soc=1.0,
        current_a=2.0,
        capacity_ah=2.0,
        duration_s=3600
    )

    assert result == 0.0