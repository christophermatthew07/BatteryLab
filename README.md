
# BatteryLab

### Battery Discharge Modelling & Simulation Workbench

A Python-based application for modelling, simulating, and analysing lithium-ion battery discharge behaviour.

BatteryLab uses experimental battery data to estimate terminal voltage and State of Charge (SoC) under different discharge conditions. Simulation results are displayed through a local web dashboard and can be exported for further analysis.

**Reference battery:** Samsung SDI INR18650-20R

---

## 1. Features

- **Battery Configuration** — Load battery parameters and simulation settings from JSON.
- **Experimental Characterization** — Process CALCE measurements to generate an OCV–SoC curve and estimate effective resistance.
- **Discharge Simulation** — Simulate constant-current and piecewise-constant current profiles.
- **Voltage Prediction** — Estimate terminal voltage based on SoC, OCV, and effective resistance.
- **Engineering Analysis** — Calculate discharged capacity, power, delivered energy, and runtime estimates.
- **Interactive Dashboard** — Visualize voltage, SoC, current, and power using Chart.js.
- **Model Validation** — Compare predicted voltage against independent CALCE DST measurements.
- **Data Export** — Export simulation results in CSV and JSON formats.

## 2. Reference Battery

| Parameter | Value |
|---|---:|
| Manufacturer | Samsung SDI |
| Model | INR18650-20R |
| Chemistry | Lithium-ion |
| Nominal Voltage | 3.6 V |
| Nominal Capacity | 2.0 Ah |
| Maximum Charge Voltage | 4.2 V |
| Discharge Cutoff Voltage | 2.5 V |
| Maximum Continuous Discharge Current | 20 A |

The battery configuration is stored in:

`examples/default_battery.json`

## 3. Mathematical Model

### State of Charge

SoC is calculated using coulomb counting:

\[
SoC_{k+1} =
\max\left(0,\ SoC_k-\frac{I_k\Delta t}{3600Q}\right)
\]

Where:
- \(I\) = discharge current (A)
- \(\Delta t\) = time interval (s)
- \(Q\) = battery capacity (Ah)

### Terminal Voltage

\[
V_{\text{terminal}} = OCV(SoC)-I R_{\text{eff}}
\]

The OCV value is obtained by linear interpolation of measured OCV–SoC data.

### Power

\[
P = V I
\]

### Delivered Energy

\[
E = \sum_k \frac{P_k\Delta t_k}{3600}
\]

Energy is reported in Wh.

## 4. Experimental Data

Battery characterization is based on measurements from the University of Maryland's Center for Advanced Life Cycle Engineering (CALCE).

| Dataset | Cell Sample | Application |
|---|---|---|
| Incremental OCV Test | SP20-3 | OCV–SoC characterization |
| Discharge Pulse Measurements | SP20-3 | Effective resistance estimation |
| Dynamic Stress Test (DST) | SP20-2 | Independent model validation |

All datasets used in the current workflow are measured at 25°C.

### Processed Data

The characterization script generates:

- `discharge_capacity_by_pulse_25c.csv`
- `ocv_soc_25c.csv`
- `effective_step_resistance_25c.csv`

The effective resistance is derived from voltage and current changes around discharge pulse transitions. It represents an effective step resistance, not a pure instantaneous DC resistance \(R_0\).

## 5. Model Validation

The voltage model is evaluated against two independent CALCE DST profiles:

- 50% initial SoC profile
- 80% initial SoC profile

The characterization model uses sample SP20-3, while validation uses sample SP20-2. This is cross-sample validation, not same-cell validation.

The following metrics are calculated:

| Metric | Purpose |
|---|---|
| MAE | Average absolute voltage error |
| RMSE | Error metric that penalizes larger deviations |
| Mean Error (Bias) | Indicates systematic over- or underprediction |
| Median Absolute Error | Typical absolute error |
| 95th Percentile Error | Shows the upper range of most observed errors |
| Maximum Absolute Error | Largest observed deviation |

Only discharge measurements are included in voltage error calculations. Charging and resting measurements are excluded.

## 6. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Simulation and engineering calculations |
| Flask | Backend and API |
| HTML | Dashboard structure |
| CSS | Dashboard styling |
| JavaScript | Frontend interaction |
| Chart.js | Simulation charts |
| CSV / JSON | Data processing and export |
| pytest | Automated testing |

## 7. Project Structure

```text
BatteryLab/
├── batterylab/
│   ├── __init__.py
│   ├── analysis.py
│   ├── battery.py
│   ├── characterization.py
│   ├── export.py
│   ├── profiles.py
│   ├── simulation.py
│   └── web.py
├── data/
│   ├── raw/
│   │   └── calce/
│   ├── processed/
│   └── plots/
├── examples/
│   └── default_battery.json
├── outputs/
├── static/
│   ├── css/
│   └── js/
├── templates/
├── tests/
├── tools/
├── project.py
├── test_project.py
├── requirements.txt
├── README.md
└── DESIGN.md
```

## 8. Installation

Clone the repository:

```powershell
git clone https://github.com/christophermatthew07/BatteryLab.git
cd BatteryLab
```

Create a virtual environment:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

## 9. Running the Application

Start BatteryLab:

```powershell
python project.py
```

Open the dashboard:

`http://127.0.0.1:5000`

Run the automated test suite:

```powershell
python -m pytest
```

## 10. Current Limitations

The current model focuses on discharge behaviour and does not include:

- RC polarization dynamics.
- Dynamic voltage recovery.
- Temperature-dependent parameters.
- Battery aging and capacity degradation.
- Charging behaviour.
- Detailed electrochemical modelling.
- Hardware-in-the-loop testing.

The simplified model is intended for engineering education and analysis. It is not a validated battery management system or a safety-critical prediction tool.
