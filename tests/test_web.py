
from batterylab.web import create_app


def test_homepage_loads():

    app = create_app()
    app.testing = True

    with app.test_client() as client:
        response = client.get("/")

    assert response.status_code == 200
    assert b"BatteryLab" in response.data


def test_defaults_endpoint():

    app = create_app()
    app.testing = True

    with app.test_client() as client:
        response = client.get("/api/defaults")

    assert response.status_code == 200

    data = response.get_json()

    assert data["capacity_ah"] > 0
    assert data["effective_resistance_ohm"] > 0
    assert data["battery"]["model"] == "INR18650-20R"


def test_simulation_endpoint():

    app = create_app()
    app.testing = True

    payload = {
        "capacity_ah": 2.0,
        "initial_soc_percent": 100,
        "current_a": 0.4,
        "duration_s": 60,
        "time_step_s": 1,
        "cutoff_voltage_v": 2.5
    }

    with app.test_client() as client:
        response = client.post(
            "/api/simulate",
            json=payload
        )

    assert response.status_code == 200

    data = response.get_json()

    assert len(data["time_s"]) > 1
    assert len(data["power_w"]) == len(data["time_s"])

    assert data["summary"]["final_soc_percent"] < 100

    assert data["summary"]["energy_delivered_wh"] > 0

    assert "model_info" in data


def test_simulation_rejects_invalid_current():

    app = create_app()
    app.testing = True

    payload = {
        "capacity_ah": 2.0,
        "initial_soc_percent": 100,
        "current_a": 25,
        "duration_s": 60,
        "time_step_s": 1,
        "cutoff_voltage_v": 2.5
    }

    with app.test_client() as client:
        response = client.post(
            "/api/simulate",
            json=payload
        )

    assert response.status_code == 400
    assert "error" in response.get_json()


def test_validation_endpoint():

    app = create_app()
    app.testing = True

    with app.test_client() as client:
        response = client.get("/api/validation")

    assert response.status_code == 200

    data = response.get_json()

    assert data["model_source"] == "CALCE SP20-3"
    assert data["validation_source"] == "CALCE SP20-2"

    assert len(data["validation"]) == 2

    for report in data["validation"]:
        assert report["samples_compared"] > 0
        assert report["mean_absolute_error_v"] >= 0


def test_export_endpoints():

    app = create_app()
    app.testing = True

    payload = {
        "capacity_ah": 2.0,
        "initial_soc_percent": 100,
        "current_a": 0.4,
        "duration_s": 60,
        "time_step_s": 1,
        "cutoff_voltage_v": 2.5
    }

    with app.test_client() as client:

        simulation_response = client.post(
            "/api/simulate",
            json=payload
        )

        assert simulation_response.status_code == 200

        simulation = simulation_response.get_json()

        csv_response = client.post(
            "/api/export/csv",
            json=simulation
        )

        json_response = client.post(
            "/api/export/json",
            json=simulation
        )

    assert csv_response.status_code == 200
    assert json_response.status_code == 200

    assert "text/csv" in csv_response.content_type
    assert "application/json" in json_response.content_type

    assert b"time_s" in csv_response.data
    assert b"summary" in json_response.data
