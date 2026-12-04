
import csv
import matplotlib.pyplot as plt
from collections import defaultdict
from pathlib import Path
from statistics import fmean, pstdev

from batterylab.characterization import (
    integrate_discharge_capacity_ah
)


ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "data" / "raw" / "calce"
OUTPUT_DIR = ROOT / "data" / "processed"

DISCHARGE_FILE = DATA_DIR / "ocv_discharge_pulses_raw_25c.csv"
REST_FILE = DATA_DIR / "ocv_rest_raw_25c.csv"

REST_WINDOW_SECONDS = 300


def read_csv_rows(file_path):
    """Read CSV measurements."""

    with file_path.open("r", newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))



def group_discharge_pulses(rows):
    """Group discharge measurements by cycle and remove duplicate records."""

    groups = defaultdict(list)
    seen_data_points = set()
    duplicates_removed = 0

    for row in rows:

        # Each Data Point identifies an original measurement.
        key = (
            row["source_workbook"],
            row["data_point"]
        )

        # Skip records already imported from another sheet.
        if key in seen_data_points:
            duplicates_removed += 1
            continue

        seen_data_points.add(key)

        cycle = int(row["cycle_index"])
        groups[cycle].append(row)

    # Sort measurements chronologically within each pulse.
    for pulse in groups.values():
        pulse.sort(
            key=lambda row: float(row["step_time_s"])
        )

    print(f"Duplicate records removed: {duplicates_removed}")

    return groups



def calculate_pulse_capacities(rows):
    """Calculate discharged capacity for each pulse."""

    groups = group_discharge_pulses(rows)

    results = []
    cumulative_capacity = 0.0
    previous_reference = 0.0

    for cycle in sorted(groups):

        pulse = sorted(
            groups[cycle],
            key=lambda row: float(row["step_time_s"])
        )

        time_s = [
            float(row["step_time_s"])
            for row in pulse
        ]

        current_a = [
            float(row["current_a"])
            for row in pulse
        ]

        # Our calculation from measured current and time.
        capacity_ah = integrate_discharge_capacity_ah(
            time_s,
            current_a
        )

        cumulative_capacity += capacity_ah

        # CALCE reference, used only for comparison.
        reference_cumulative = float(
            pulse[-1]["discharge_capacity_ah"]
        )

        reference_increment = (
            reference_cumulative - previous_reference
        )

        previous_reference = reference_cumulative

        results.append({
            "cycle_index": cycle,
            "sample_count": len(pulse),
            "pulse_duration_s": time_s[-1],
            "mean_discharge_current_a": fmean(
                abs(value) for value in current_a
            ),
            "integrated_capacity_ah": capacity_ah,
            "cumulative_capacity_ah": cumulative_capacity,
            "calce_reference_increment_ah": reference_increment,
            "difference_ah": capacity_ah - reference_increment
        })

    return results


def calculate_ocv_soc_points(rest_rows, pulse_results):
    """Calculate average OCV and corresponding SoC."""

    groups = defaultdict(list)

    for row in rest_rows:
        key = (
            int(row["cycle_index"]),
            int(row["step_index"])
        )
        groups[key].append(row)

    # Arrange resting periods chronologically.
    rest_groups = sorted(
        groups.items(),
        key=lambda item: min(
            float(row["test_time_s"])
            for row in item[1]
        )
    )

    if len(rest_groups) != len(pulse_results) + 1:
        raise ValueError(
            "Expected one initial rest period and "
            "one resting period after each discharge pulse."
        )

    total_capacity = pulse_results[-1]["cumulative_capacity_ah"]

    results = []

    for index, (key, rows) in enumerate(rest_groups):

        rows = sorted(
            rows,
            key=lambda row: float(row["step_time_s"])
        )

        end_time = max(
            float(row["step_time_s"])
            for row in rows
        )

        # Select the final 300 seconds of the rest period.
        selected = [
            row for row in rows
            if float(row["step_time_s"])
            >= end_time - REST_WINDOW_SECONDS
        ]

        if not selected:
            raise ValueError(f"No rest measurements for group {key}.")

        voltages = [
            float(row["voltage_v"])
            for row in selected
        ]

        # Initial rest = fully charged state.
        if index == 0:
            cumulative_capacity = 0.0
        else:
            cumulative_capacity = (
                pulse_results[index - 1]["cumulative_capacity_ah"]
            )

        soc = 1.0 - cumulative_capacity / total_capacity
        soc = max(0.0, min(1.0, soc))

        results.append({
            "point_index": index + 1,
            "cycle_index": key[0],
            "step_index": key[1],
            "discharge_pulses_completed": index,
            "cumulative_discharged_capacity_ah": cumulative_capacity,
            "characterized_capacity_ah": total_capacity,
            "soc_fraction": soc,
            "soc_percent": soc * 100,
            "ocv_mean_v": fmean(voltages),
            "ocv_std_v": pstdev(voltages),
            "samples_used": len(selected),
            "source_workbook": selected[0]["source_workbook"],
            "source_sheet": selected[0]["source_sheet"]
        })

    return results


def calculate_effective_step_resistance(discharge_rows, rest_rows):
    """Estimate effective resistance from discharge pulse measurements."""

    rest_groups = defaultdict(list)

    for row in rest_rows:
        key = (
            int(row["cycle_index"]),
            int(row["step_index"])
        )
        rest_groups[key].append(row)

    results = []

    for cycle in range(1, 11):

        pulse = [
            row for row in discharge_rows
            if int(row["cycle_index"]) == cycle
        ]

        if cycle == 1:
            previous_rest_key = (1, 4)
        else:
            previous_rest_key = (cycle - 1, 6)

        previous_rest = rest_groups.get(previous_rest_key)

        if not pulse or not previous_rest:
            raise ValueError(f"Missing measurements for cycle {cycle}.")

        pulse.sort(key=lambda row: float(row["step_time_s"]))
        previous_rest.sort(
            key=lambda row: float(row["step_time_s"])
        )

        # Use the final 300 seconds of the resting period.
        rest_end = max(
            float(row["step_time_s"])
            for row in previous_rest
        )

        rest_tail = [
            row for row in previous_rest
            if float(row["step_time_s"]) >= rest_end - 300
        ]

        rest_voltage = sum(
            float(row["voltage_v"]) for row in rest_tail
        ) / len(rest_tail)

        rest_current = sum(
            float(row["current_a"]) for row in rest_tail
        ) / len(rest_tail)

        first_pulse = pulse[0]

        pulse_voltage = float(first_pulse["voltage_v"])
        pulse_current = float(first_pulse["current_a"])

        delta_voltage = abs(rest_voltage - pulse_voltage)
        delta_current = abs(pulse_current - rest_current)

        if delta_current <= 0:
            raise ValueError("Invalid current step.")

        resistance = delta_voltage / delta_current

        results.append({
            "cycle_index": cycle,
            "rest_voltage_v": rest_voltage,
            "pulse_voltage_v": pulse_voltage,
            "delta_current_a": delta_current,
            "delta_voltage_v": delta_voltage,
            "sample_time_s": float(first_pulse["step_time_s"]),
            "effective_resistance_ohm": resistance
        })

    return results



def save_csv(file_path, rows):
    """Save processed measurements to CSV."""

    if not rows:
        raise ValueError("No data to export.")

    file_path.parent.mkdir(parents=True, exist_ok=True)

    with file_path.open("w", newline="", encoding="utf-8") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=rows[0].keys()
        )

        writer.writeheader()
        writer.writerows(rows)

def plot_ocv_soc(rows):
    """Plot the measured OCV against calculated SoC."""

    if not rows:
        raise ValueError("No OCV-SOC data available.")

    rows = sorted(
        rows,
        key=lambda row: float(row["soc_percent"])
    )

    soc = [
        float(row["soc_percent"])
        for row in rows
    ]

    ocv = [
        float(row["ocv_mean_v"])
        for row in rows
    ]

    fig, ax = plt.subplots(figsize=(9, 5))

    ax.plot(
        soc,
        ocv,
        marker="o",
        linewidth=2,
        label="Discharge OCV"
    )

    ax.set_title(
        "Samsung INR18650-20R — OCV vs SoC (25°C)"
    )

    ax.set_xlabel("State of Charge (%)")
    ax.set_ylabel("Open Circuit Voltage (V)")

    ax.set_xlim(0, 100)
    ax.grid(True, alpha=0.3)
    ax.legend()

    fig.tight_layout()

    output_dir = ROOT / "data" / "plots"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "ocv_soc_25c.png"

    fig.savefig(output_file, dpi=300)
    plt.show()
    plt.close(fig)

    print(f"OCV-SOC graph saved: {output_file}")

    return output_file


def main():

    discharge_rows = read_csv_rows(DISCHARGE_FILE)
    rest_rows = read_csv_rows(REST_FILE)

    pulse_results = calculate_pulse_capacities(
        discharge_rows
    )

    ocv_results = calculate_ocv_soc_points(
        rest_rows,
        pulse_results
    )

    pulse_output = (
        OUTPUT_DIR / "discharge_capacity_by_pulse_25c.csv"
    )

    ocv_output = (
        OUTPUT_DIR / "ocv_soc_25c.csv"
    )

    save_csv(pulse_output, pulse_results)
    save_csv(ocv_output, ocv_results)
    plot_ocv_soc(ocv_results)

    total_capacity = pulse_results[-1]["cumulative_capacity_ah"]

    reference_capacity = sum(
        row["calce_reference_increment_ah"]
        for row in pulse_results
    )
    resistance_results = calculate_effective_step_resistance(
        discharge_rows,
        rest_rows
    )

    resistance_output = (
        OUTPUT_DIR / "effective_step_resistance_25c.csv"
    )

    save_csv(resistance_output, resistance_results)

    resistance_values = sorted(
        row["effective_resistance_ohm"]
        for row in resistance_results
    )

    middle = len(resistance_values) // 2

    effective_resistance = (
        resistance_values[middle]
        if len(resistance_values) % 2
        else (
            resistance_values[middle - 1]
            + resistance_values[middle]
        ) / 2  
    )

    print(f"Effective resistance: {effective_resistance:.6f} Ohm")

    difference = total_capacity - reference_capacity

    print("\nBATTERYLAB — CALCE PROCESSING")
    print("--------------------------------")
    print(f"Discharge pulses: {len(pulse_results)}")
    print(f"OCV points: {len(ocv_results)}")

    print(f"\nCalculated capacity: {total_capacity:.8f} Ah")
    print(f"CALCE reference:     {reference_capacity:.8f} Ah")
    print(f"Difference:          {difference:.8f} Ah")

    print("\nGenerated files:")
    print(pulse_output)
    print(ocv_output)


if __name__ == "__main__":
    main()
