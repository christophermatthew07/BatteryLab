
"use strict";


const form = document.getElementById("simulation-form");
const runButton = document.getElementById("run-button");

const statusText = document.getElementById("status");
const statusIndicator = document.getElementById("status-indicator");

const charts = {};
let lastResults = null;


function setStatus(message, state = "ready") {

    statusText.textContent = message;

    statusIndicator.className = "indicator";

    if (state === "error") {
        statusIndicator.classList.add("error");
    }

    if (state === "loading") {
        statusIndicator.classList.add("loading");
    }
}


function formatNumber(value, digits = 3) {

    if (value === null || value === undefined || !Number.isFinite(value)) {
        return "—";
    }

    return value.toFixed(digits);
}


function updateChart(canvasId, label, time, values, unit, stepped = false) {

    const canvas = document.getElementById(canvasId);

    if (charts[canvasId]) {
        charts[canvasId].destroy();
    }

    const points = time.map((value, index) => ({
        x: value,
        y: values[index]
    }));

    charts[canvasId] = new Chart(canvas, {

        type: "line",

        data: {
            datasets: [{
                label: label,
                data: points,
                borderColor: "#2563eb",
                backgroundColor: "rgba(37, 99, 235, 0.08)",
                borderWidth: 2,
                pointRadius: 0,
                tension: 0.15,
                stepped: stepped,
                fill: false
            }]
        },

        options: {

            responsive: true,
            maintainAspectRatio: false,
            animation: false,

            interaction: {
                intersect: false,
                mode: "index"
            },

            plugins: {
                legend: {
                    display: false
                }
            },

            scales: {

                x: {
                    type: "linear",

                    title: {
                        display: true,
                        text: "Time (seconds)"
                    },

                    ticks: {
                        maxTicksLimit: 8
                    }
                },

                y: {
                    title: {
                        display: true,
                        text: unit
                    },

                    beginAtZero: false
                }

            }

        }

    });

}


function updateMetrics(summary) {

    document.getElementById("metric-soc").textContent =
        `${formatNumber(summary.final_soc_percent, 2)} %`;

    document.getElementById("metric-voltage").textContent =
        `${formatNumber(summary.final_voltage_v, 3)} V`;

    document.getElementById("metric-capacity").textContent =
        `${formatNumber(summary.total_discharged_capacity_ah, 4)} Ah`;

    document.getElementById("metric-energy").textContent =
        `${formatNumber(summary.energy_delivered_wh, 4)} Wh`;

    document.getElementById("metric-average-power").textContent =
        `${formatNumber(summary.average_power_w, 3)} W`;

    document.getElementById("metric-max-power").textContent =
        `${formatNumber(summary.maximum_power_w, 3)} W`;

}


function updateDashboard(results) {

    const time = results.time_s;

    updateMetrics(results.summary);

    updateChart(
        "voltage-chart",
        "Terminal Voltage",
        time,
        results.terminal_voltage_v,
        "Voltage (V)"
    );

    updateChart(
        "soc-chart",
        "State of Charge",
        time,
        results.soc_fraction.map(value => value * 100),
        "SoC (%)"
    );

    updateChart(
        "current-chart",
        "Discharge Current",
        time,
        results.current_a,
        "Current (A)",
        true
    );

    updateChart(
        "power-chart",
        "Electrical Power",
        time,
        results.power_w,
        "Power (W)",
        true
    );

    const summary = results.summary;

    document.getElementById("summary-text").textContent =
        `Simulation stopped: ${summary.stop_reason.replaceAll("_", " ")}. ` +
        `Final remaining capacity: ${formatNumber(summary.remaining_capacity_ah, 4)} Ah. ` +
        `Duration: ${formatNumber(summary.simulation_duration_s, 1)} seconds.`;

    const runtime = summary.ideal_remaining_runtime_to_zero_soc_h;

    document.getElementById("runtime-text").textContent =
        runtime === null
            ? "Remaining runtime estimate: unavailable."
            : `Ideal remaining runtime to zero SoC: ${formatNumber(runtime, 2)} hours.`;

    document.getElementById("run-state").textContent =
        "Simulation completed";

}


async function loadDefaults() {

    try {

        const response = await fetch("/api/defaults");
        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Could not load default parameters.");
        }

        document.getElementById("capacity-ah").value =
            data.capacity_ah;

        document.getElementById("initial-soc").value =
            data.initial_soc_percent;

        document.getElementById("current-a").value =
            data.current_a;

        document.getElementById("duration-s").value =
            data.duration_s;

        document.getElementById("time-step").value =
            data.time_step_s;

        document.getElementById("cutoff-voltage").value =
            data.cutoff_voltage_v;

        const maxCurrent =
            data.battery.max_continuous_discharge_current_a;

        document.getElementById("current-a").max = maxCurrent;

        document.getElementById("current-limit").textContent =
            `Maximum continuous current: ${maxCurrent} A`;

        document.getElementById("battery-model").textContent =
            `${data.battery.manufacturer} ${data.battery.model}`;

        document.getElementById("resistance-model").textContent =
            `CALCE-derived R_eff: ${formatNumber(data.effective_resistance_ohm, 5)} Ω`;

        setStatus("Model data loaded");

    } catch (error) {

        setStatus(error.message, "error");

    }

}


async function runSimulation(event) {

    event.preventDefault();

    if (typeof Chart === "undefined") {
        setStatus("Chart.js could not be loaded.", "error");
        return;
    }

    const payload = {

        capacity_ah: Number(
            document.getElementById("capacity-ah").value
        ),

        initial_soc_percent: Number(
            document.getElementById("initial-soc").value
        ),

        current_a: Number(
            document.getElementById("current-a").value
        ),

        duration_s: Number(
            document.getElementById("duration-s").value
        ),

        time_step_s: Number(
            document.getElementById("time-step").value
        ),

        cutoff_voltage_v: Number(
            document.getElementById("cutoff-voltage").value
        )

    };

    runButton.disabled = true;
    runButton.textContent = "Simulating...";

    document.getElementById("run-state").textContent =
        "Simulation running";

    setStatus("Running simulation...", "loading");

    try {

        const response = await fetch("/api/simulate", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(payload)

        });

        const results = await response.json();

        if (!response.ok) {
            throw new Error(results.error || "Simulation failed.");
        }

        updateDashboard(results);
        lastResults = results;

        document.getElementById("export-csv").disabled = false;
        document.getElementById("export-json").disabled = false;

        setStatus("Simulation completed");

    } catch (error) {

        setStatus(error.message, "error");

        document.getElementById("run-state").textContent =
            "Simulation failed";

    } finally {

        runButton.disabled = false;
        runButton.textContent = "Run Simulation";

    }

}

async function downloadSimulation(format) {

    if (!lastResults) {
        return;
    }

    const response = await fetch(`/api/export/${format}`, {

        method: "POST",

        headers: {
            "Content-Type": "application/json"
        },

        body: JSON.stringify(lastResults)

    });

    if (!response.ok) {

        const error = await response.json().catch(() => ({}));

        throw new Error(
            error.error || "Export failed."
        );

    }

    const blob = await response.blob();

    const url = window.URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = url;

    link.download = format === "csv"
        ? "BatteryLab_simulation.csv"
        : "BatteryLab_simulation.json";

    document.body.appendChild(link);

    link.click();

    link.remove();

    window.setTimeout(
        () => window.URL.revokeObjectURL(url),
        1000
    );

}


async function loadValidation() {

    const state = document.getElementById("validation-state");

    const table = document.getElementById("validation-rows");

    try {

        const response = await fetch("/api/validation");

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Validation failed.");
        }

        table.replaceChildren();

        for (const report of data.validation) {

            const values = [

                report.test_name,

                `${formatNumber(report.initial_soc_fraction * 100, 2)} %`,

                report.samples_compared.toLocaleString(),

                `${formatNumber(report.mean_absolute_error_v, 4)} V`,

                `${formatNumber(report.root_mean_square_error_v, 4)} V`,

                `${formatNumber(report.mean_error_v, 4)} V`,

                `${formatNumber(report.p95_absolute_error_v, 4)} V`

            ];

            const row = document.createElement("tr");

            for (const value of values) {

                const cell = document.createElement("td");

                cell.textContent = value;

                row.appendChild(cell);

            }

            table.appendChild(row);

        }

        state.textContent =
            `Model: ${data.model_source}. ` +
            `Independent validation data: ${data.validation_source}, ` +
            `${data.temperature_c} °C. ` +
            "Charging and resting samples are excluded from voltage error metrics.";

    } catch (error) {

        state.textContent =
            `Validation unavailable: ${error.message}`;

    }

}


async function handleExport(format) {

    try {

        await downloadSimulation(format);

        setStatus(`${format.toUpperCase()} export completed`);

    } catch (error) {

        setStatus(error.message, "error");

    }

}

form.addEventListener("submit", runSimulation);

document.getElementById("export-csv").addEventListener(
    "click",
    () => handleExport("csv")
);

document.getElementById("export-json").addEventListener(
    "click",
    () => handleExport("json")
);

loadDefaults();
loadValidation();
