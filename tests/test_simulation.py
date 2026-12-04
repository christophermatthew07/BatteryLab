
import pytest

from batterylab.simulation import simulate_discharge


TEST_OCV_POINTS = [
    {"soc_fraction": 0.0, "ocv_mean_v": 3.3},
    {"soc_fraction": 1.0, "ocv_mean_v": 4.2}
]


def test_constant_current_simulation():

    result = simulate_discharge(
        capacity_ah=2.0,
        initial_soc=1.0,
        duration_s=3600,
        time_step_s=60,
        load_profile=[
            {"start_s": 0, "end_s": 3600, "current_a": 0.5}
        ],
        ocv_points=TEST_OCV_POINTS,
        effective_resistance_ohm=0.1,
        cutoff_voltage_v=3.0
    )

    assert result["summary"]["final_soc"] == pytest.approx(0.75)

    assert result["summary"]["discharged_capacity_ah"] == pytest.approx(0.5)


def test_variable_current_simulation():

    result = simulate_discharge(
        capacity_ah=1.0,
        initial_soc=1.0,
        duration_s=20,
        time_step_s=10,
        load_profile=[
            {"start_s": 0, "end_s": 10, "current_a": 1.0},
            {"start_s": 10, "end_s": 20, "current_a": 2.0}
        ],
        ocv_points=TEST_OCV_POINTS,
        effective_resistance_ohm=0.1,
        cutoff_voltage_v=3.0
    )

    expected_capacity = 30 / 3600

    assert result["summary"]["discharged_capacity_ah"] == pytest.approx(
        expected_capacity
    )

    assert result["summary"]["final_soc"] == pytest.approx(
        1 - expected_capacity
    )


def test_invalid_load_profile():

    with pytest.raises(ValueError):

        simulate_discharge(
            capacity_ah=2.0,
            initial_soc=1.0,
            duration_s=20,
            time_step_s=10,
            load_profile=[
                {"start_s": 0, "end_s": 10, "current_a": 1.0},
                {"start_s": 15, "end_s": 20, "current_a": 1.0}
            ],
            ocv_points=TEST_OCV_POINTS,
            effective_resistance_ohm=0.1,
            cutoff_voltage_v=3.0
        )
