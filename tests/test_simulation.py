
import pytest


from batterylab.analysis import (
    calculate_power_series,
    calculate_energy_series,
    analyze_simulation,
    validate_dst_voltage_model
)

from batterylab.export import (
    simulation_to_csv,
    simulation_to_json
)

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

    assert result["summary"]["total_discharged_capacity_ah"] == pytest.approx(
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

def test_calculate_power_series():

    result = calculate_power_series(
        voltage_v=[4.0, 3.9],
        current_a=[1.0, 2.0]
    )

    assert result == [4.0, 7.8]


def test_calculate_energy_series():

    result = calculate_energy_series(
        time_s=[0, 10, 20],
        power_w=[10, 20, 0]
    )

    expected = [
        0,
        100 / 3600,
        300 / 3600
    ]

    assert result == pytest.approx(expected)


def test_analyze_simulation():

    simulation = {
        "time_s": [0, 10, 20],
        "current_a": [1.0, 1.0, 1.0],
        "soc_fraction": [1.0, 0.99, 0.98],
        "terminal_voltage_v": [4.0, 3.9, 3.8],
        "discharged_capacity_ah": [
            0.0,
            10 / 3600,
            20 / 3600
        ],
        "stop_reason": "duration_reached"
    }

    result = analyze_simulation(simulation, capacity_ah=2.0)

    assert result["power_w"] == pytest.approx([4.0, 3.9, 3.8])

    assert result["summary"]["final_soc_percent"] == pytest.approx(98.0)

    assert result["summary"]["remaining_capacity_ah"] == pytest.approx(1.96)

    assert result["summary"]["energy_delivered_wh"] == pytest.approx(
        79 / 3600
    )

    assert result["summary"]["ideal_remaining_runtime_to_zero_soc_h"] == pytest.approx(
        1.96
    )


def test_runtime_not_estimated_for_variable_current():

    simulation = {
        "time_s": [0, 10, 20],
        "current_a": [1.0, 2.0, 2.0],
        "soc_fraction": [1.0, 0.99, 0.98],
        "terminal_voltage_v": [4.0, 3.8, 3.7],
        "discharged_capacity_ah": [0.0, 0.002, 0.008],
        "stop_reason": "duration_reached"
    }

    result = analyze_simulation(simulation, capacity_ah=2.0)

    assert result["summary"]["ideal_remaining_runtime_to_zero_soc_h"] is None


def test_simulation_csv_export():

    import csv
    import io

    simulation = {
        "time_s": [0, 1],
        "current_a": [1.0, 1.0],
        "soc_fraction": [1.0, 0.99],
        "terminal_voltage_v": [4.0, 3.9],
        "discharged_capacity_ah": [0.0, 1 / 3600],
        "power_w": [4.0, 3.9],
        "energy_wh": [0.0, 4 / 3600],
        "summary": {"stop_reason": "duration_reached"}
    }

    output = simulation_to_csv(simulation)

    rows = list(csv.reader(io.StringIO(output)))

    assert rows[0][0] == "time_s"
    assert rows[0][3] == "soc_percent"
    assert len(rows) == 3


def test_simulation_json_export():

    import json

    simulation = {
        "time_s": [0, 1],
        "current_a": [1.0, 1.0],
        "soc_fraction": [1.0, 0.99],
        "terminal_voltage_v": [4.0, 3.9],
        "discharged_capacity_ah": [0.0, 1 / 3600],
        "power_w": [4.0, 3.9],
        "energy_wh": [0.0, 4 / 3600],
        "summary": {"stop_reason": "duration_reached"}
    }

    output = simulation_to_json(simulation)

    data = json.loads(output)

    assert data["summary"]["stop_reason"] == "duration_reached"
    assert data["time_s"] == [0, 1]


def test_validate_dst_voltage_model(tmp_path):

    data_file = tmp_path / "test_dst.csv"

    data_file.write_text(
        "test_name,test_time_s,step_index,current_a,voltage_v,"
        "charge_capacity_ah,discharge_capacity_ah\n"
        "TEST_50SOC,0,6,0,3.75,0,0.5\n"
        "TEST_50SOC,300,6,0,3.75,0,0.5\n"
        "TEST_50SOC,301,7,0,3.75,0,0.5\n"
        "TEST_50SOC,302,7,-1,3.649875,0,0.5002777777777778\n",
        encoding="utf-8"
    )

    ocv_points = [
        {"soc_fraction": 0.0, "ocv_mean_v": 3.3},
        {"soc_fraction": 1.0, "ocv_mean_v": 4.2}
    ]

    result = validate_dst_voltage_model(
        data_file=data_file,
        capacity_ah=2.0,
        ocv_points=ocv_points,
        effective_resistance_ohm=0.1
    )

    summary = result["summary"]

    assert summary["test_name"] == "TEST_50SOC"
    assert summary["initial_soc_fraction"] == pytest.approx(0.5)
    assert summary["samples_compared"] == 1
    assert summary["mean_absolute_error_v"] < 0.001

