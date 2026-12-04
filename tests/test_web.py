from batterylab.web import create_app


def test_homepage_loads():
    app = create_app()
    app.testing = True

    with app.test_client() as client:
        response = client.get("/")

    assert response.status_code == 200
    assert b"BatteryLab" in response.data