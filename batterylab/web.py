
import math
from pathlib import Path


from batterylab.battery import (
    load_battery_config,
    load_ocv_curve,
    load_effective_resistance,
    calculate_terminal_voltage
)
from batterylab.simulation import simulate_discharge

from flask import (
    Flask,
    Response,
    jsonify,
    render_template,
    request
)

from batterylab.analysis import validate_dst_voltage_model

from batterylab.export import (
    simulation_to_csv,
    simulation_to_json
)


ROOT_DIR = Path(__file__).resolve().parent.parent

CONFIG_PATH = ROOT_DIR / "examples" / "default_battery.json"
OCV_PATH = ROOT_DIR / "data" / "processed" / "ocv_soc_25c.csv"
RESISTANCE_PATH = (
    ROOT_DIR / "data" / "processed"
    / "effective_step_resistance_25c.csv"
)
DST_50_PATH = (
    ROOT_DIR / "data" / "raw" / "calce"
    / "dst_sp20_2_50soc_validation_raw.csv"
)

DST_80_PATH = (
    ROOT_DIR / "data" / "raw" / "calce"
    / "dst_sp20_2_80soc_validation_raw.csv"
)

MAX_SIMULATION_STEPS = 1_000_000


def get_finite_number(payload, field):
    """Read and validate a numeric JSON input."""

    if field not in payload:
        raise ValueError(f"Missing input: {field}")

    value = payload[field]

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{field} must be numeric.")

    if not math.isfinite(value):
        raise ValueError(f"{field} must be finite.")

    return float(value)


def create_app():

    app = Flask(
        __name__,
        template_folder=str(ROOT_DIR / "templates"),
        static_folder=str(ROOT_DIR / "static")
    )

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/defaults")
    def get_defaults():

        try:
            config = load_battery_config(CONFIG_PATH)
            resistance = load_effective_resistance(RESISTANCE_PATH)

            battery = config["battery"]
            model = config["model_parameters"]
            defaults = config["simulation_defaults"]

            return jsonify({
                "battery": battery,
                "capacity_ah": model["capacity_ah"],
                "initial_soc_percent": model["initial_soc"] * 100,
                "current_a": defaults["current_a"],
                "duration_s": defaults["duration_s"],
                "time_step_s": defaults["time_step_s"],
                "cutoff_voltage_v": (
                    battery["discharge_cutoff_voltage_v"]
                ),
                "effective_resistance_ohm": resistance
            })

        except (OSError, ValueError, KeyError) as error:
            return jsonify({"error": str(error)}), 500

    @app.post("/api/simulate")
    def run_simulation():

        payload = request.get_json(silent=True)

        if not isinstance(payload, dict):
            return jsonify({
                "error": "A valid JSON object is required."
            }), 400

        try:
            capacity = get_finite_number(payload, "capacity_ah")

            initial_soc_percent = get_finite_number(
                payload,
                "initial_soc_percent"
            )

            current = get_finite_number(payload, "current_a")
            duration = get_finite_number(payload, "duration_s")
            time_step = get_finite_number(payload, "time_step_s")
            cutoff_voltage = get_finite_number(
                payload,
                "cutoff_voltage_v"
            )

            config = load_battery_config(CONFIG_PATH)
            battery = config["battery"]

            max_current = battery[
                "max_continuous_discharge_current_a"
            ]

            max_charge_voltage = battery["charge_voltage_limit_v"]

            if capacity <= 0:
                raise ValueError("Capacity must be positive.")

            if not 0 < initial_soc_percent <= 100:
                raise ValueError("Initial SoC must be above 0 and at most 100.")

            if current < 0 or current > max_current:
                raise ValueError(
                    f"Current must be between 0 and {max_current} A."
                )

            if duration <= 0:
                raise ValueError("Duration must be positive.")

            if time_step <= 0 or time_step > duration:
                raise ValueError("Invalid simulation time step.")

            if math.ceil(duration / time_step) > MAX_SIMULATION_STEPS:
                raise ValueError("Simulation contains too many steps.")

            if cutoff_voltage <= 0 or cutoff_voltage >= max_charge_voltage:
                raise ValueError("Invalid cutoff voltage.")

            ocv_points = load_ocv_curve(OCV_PATH)

            resistance = load_effective_resistance(
                RESISTANCE_PATH
            )

            initial_soc = initial_soc_percent / 100

            initial_voltage = calculate_terminal_voltage(
                soc_fraction=initial_soc,
                current_a=current,
                ocv_points=ocv_points,
                effective_resistance_ohm=resistance
            )

            if initial_voltage <= cutoff_voltage:
                raise ValueError(
                    "Terminal voltage is already below the cutoff "
                    "at the start. Reduce current or change initial SoC."
                )

            load_profile = [
                {
                    "start_s": 0,
                    "end_s": duration,
                    "current_a": current
                }
            ]

            results = simulate_discharge(
                capacity_ah=capacity,
                initial_soc=initial_soc,
                duration_s=duration,
                time_step_s=time_step,
                load_profile=load_profile,
                ocv_points=ocv_points,
                effective_resistance_ohm=resistance,
                cutoff_voltage_v=cutoff_voltage
            )

            results["model_info"] = {
                "effective_resistance_ohm": resistance,
                "resistance_note": (
                    "CALCE-derived effective step resistance (R_eff), "
                    "not pure instantaneous DC R0."
                ),
                "ocv_source": "CALCE OCV characterization at 25 C"
            }

            return jsonify(results)

        except (TypeError, ValueError, KeyError) as error:
            return jsonify({"error": str(error)}), 400

        except OSError as error:
            return jsonify({
                "error": f"Required model data could not be loaded: {error}"
            }), 500

    @app.get("/api/validation")
    def get_validation():

        try:
            config = load_battery_config(CONFIG_PATH)

            capacity = config["model_parameters"]["capacity_ah"]

            ocv_points = load_ocv_curve(OCV_PATH)

            resistance = load_effective_resistance(
                RESISTANCE_PATH
            )

            reports = []

            for data_file in (DST_50_PATH, DST_80_PATH):

                result = validate_dst_voltage_model(
                    data_file=data_file,
                    capacity_ah=capacity,
                    ocv_points=ocv_points,
                    effective_resistance_ohm=resistance
                )

                reports.append(result["summary"])

            return jsonify({
                "model_source": "CALCE SP20-3",
                "validation_source": "CALCE SP20-2",
                "temperature_c": 25,
                "validation": reports
            })

        except (OSError, ValueError, TypeError, KeyError) as error:
            return jsonify({"error": str(error)}), 500


    @app.post("/api/export/csv")
    def export_csv():

        payload = request.get_json(silent=True)

        try:
            content = simulation_to_csv(payload)

            return Response(
                content,
                mimetype="text/csv",
                headers={
                    "Content-Disposition":
                    'attachment; filename="BatteryLab_simulation.csv"'
                }
            )

        except (TypeError, ValueError, KeyError) as error:
            return jsonify({"error": str(error)}), 400


    @app.post("/api/export/json")
    def export_json():

        payload = request.get_json(silent=True)

        try:
            content = simulation_to_json(payload)

            return Response(
                content,
                mimetype="application/json",
                headers={
                    "Content-Disposition":
                    'attachment; filename="BatteryLab_simulation.json"'
                }
            )

        except (TypeError, ValueError, KeyError) as error:
            return jsonify({"error": str(error)}), 400

    return app
