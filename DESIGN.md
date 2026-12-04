
# BatteryLab — Engineering Design

## 1. System Overview

BatteryLab is a battery discharge modelling and simulation application developed in Python.

The project uses experimental battery measurements to build a simplified voltage model, simulate discharge behaviour, and evaluate model predictions against separate experimental data.

The main workflow is:

1. Process experimental battery measurements.
2. Build the OCV–SoC characteristic.
3. Estimate effective battery resistance.
4. Simulate discharge under a specified load.
5. Calculate electrical performance metrics.
6. Compare predictions with experimental DST measurements.
7. Display and export the results.

## 2. Battery Characterization

### 2.1 OCV–SoC Curve

The OCV curve is derived from CALCE incremental OCV measurements at 25°C using sample SP20-3.

The cell is discharged through several pulses, with resting periods between them. The voltage measured during the final 300 seconds of each resting period is averaged to obtain an OCV point.

Discharged capacity is calculated from measured current and time:

\[
Q_{\text{discharged}} =
\frac{1}{3600}\int |I(t)|\,dt
\]

The corresponding SoC is estimated as:

\[
SoC = 1-\frac{Q_{\text{discharged}}}{Q_{\text{characterized}}}
\]

The resulting OCV–SoC data is stored in:

`data/processed/ocv_soc_25c.csv`

The simulation uses linear interpolation between measured points.

### 2.2 Effective Resistance Estimation

The effective resistance is estimated from the voltage and current changes around each discharge pulse:

\[
R_{\text{eff}} = \frac{|\Delta V|}{|\Delta I|}
\]

The voltage response is sampled shortly after the current transition, approximately one second after the pulse begins.

The median of the calculated resistance values is used as the model parameter.

The resulting measurements are stored in:

`data/processed/effective_step_resistance_25c.csv`

**Model assumption:** This value is an effective step resistance. It includes the voltage response observed around the measurement interval and should not be interpreted as a pure instantaneous DC resistance \(R_0\).

## 3. Battery Voltage Model

The current implementation uses a first-order equivalent resistance model:

\[
V_{\text{terminal}} = OCV(SoC)-I R_{\text{eff}}
\]

The model estimates terminal voltage from:
- Current battery SoC.
- Interpolated open-circuit voltage.
- Discharge current.
- Effective resistance.

This approach provides a manageable baseline for studying the relationship between load current, SoC, and terminal voltage.

It does not separately represent ohmic response, charge-transfer polarization, or diffusion effects.

## 4. Discharge Simulation

### 4.1 SoC Update

The simulation uses coulomb counting:

\[
SoC_{k+1} =
\max\left(0,\ SoC_k-\frac{I_k\Delta t}{3600Q}\right)
\]

The discharge current is treated as positive inside the simulation engine.

### 4.2 Load Profiles

The simulation engine supports piecewise-constant current profiles.

Each segment contains:

- `start_s`
- `end_s`
- `current_a`

The profile validator checks that segments are valid, continuous, and cover the requested simulation duration.

The simulation time step is shortened when necessary to align with a load-profile transition.

### 4.3 Simulation Flow

At each simulation point, the engine:

1. Reads the active discharge current.
2. Interpolates OCV using the current SoC.
3. Calculates terminal voltage.
4. Records time, current, SoC, voltage, and discharged capacity.
5. Updates discharged capacity and SoC.
6. Checks voltage cutoff and SoC depletion.
7. Continues until a stop condition or the requested duration is reached.

The output is passed to the analysis module for further calculations.

## 5. Engineering Analysis

### 5.1 Electrical Power

\[
P_k = V_k I_k
\]

Power is calculated at every simulation point.

### 5.2 Delivered Energy

Cumulative energy is calculated using left-step integration:

\[
E_{k+1} =
E_k+\frac{P_k\Delta t_k}{3600}
\]

The left-step method is used because the load profile is piecewise constant.

### 5.3 Performance Metrics

The analysis module calculates:

- Final SoC.
- Final, minimum, and maximum terminal voltage.
- Discharged capacity.
- Remaining capacity.
- Delivered energy.
- Average power.
- Maximum power.
- Simulation duration.
- Ideal remaining runtime for constant-current discharge.

The runtime estimate assumes discharge continues at the same current until zero SoC. It does not account for a future voltage cutoff.

## 6. Model Validation

### 6.1 Validation Dataset

The model is evaluated against CALCE Dynamic Stress Test (DST) measurements at 25°C.

| Purpose | Dataset |
|---|---|
| OCV and resistance characterization | SP20-3 |
| DST validation | SP20-2, 50SOC |
| DST validation | SP20-2, 80SOC |

The characterization and validation datasets come from different cell samples. The results therefore represent cross-sample validation.

### 6.2 Initial SoC Estimation

The final 300 seconds of the resting period preceding each DST profile are used to calculate the mean resting voltage.

The initial SoC is estimated through inverse interpolation of the OCV–SoC curve.

This is an estimated initial condition rather than a directly measured SoC value.

### 6.3 SoC During DST

The raw CALCE measurements use negative current for discharge and positive current for charging.

Net discharged capacity is calculated as:

\[
Q_{\text{net}} =
Q_{\text{discharge}}-Q_{\text{charge}}
\]

The estimated SoC is:

\[
SoC_k =
SoC_{\text{initial}}-
\frac{Q_{\text{net},k}-Q_{\text{net,initial}}}{Q}
\]

Only discharge samples are used for voltage error calculations. Charging and resting samples are excluded.

Measurements outside the characterized SoC range are also excluded.

### 6.4 Voltage Error

The predicted voltage is compared with the measured terminal voltage:

\[
e_k = V_{\text{predicted},k}-V_{\text{measured},k}
\]

The following metrics are reported:

**Mean Absolute Error (MAE)**

\[
MAE = \frac{1}{N}\sum_{k=1}^{N}|e_k|
\]

**Root Mean Square Error (RMSE)**

\[
RMSE = \sqrt{\frac{1}{N}\sum_{k=1}^{N}e_k^2}
\]

**Mean Error (Bias)**

\[
Bias = \frac{1}{N}\sum_{k=1}^{N}e_k
\]

Additional metrics include median absolute error, 95th percentile absolute error, and maximum absolute error.

MAE describes average error magnitude, RMSE penalizes larger deviations, and bias indicates systematic overprediction or underprediction.

The validation results should be interpreted alongside the sample difference and model assumptions.

## 7. Software Architecture

The project separates calculations, simulation, data handling, and presentation.

| Module | Responsibility |
|---|---|
| `battery.py` | Battery configuration, OCV data, resistance loading, terminal voltage |
| `characterization.py` | Capacity integration and OCV interpolation |
| `profiles.py` | Load-profile validation and current lookup |
| `simulation.py` | Time-domain discharge simulation |
| `analysis.py` | Power, energy, performance metrics, and DST validation |
| `export.py` | CSV and JSON export |
| `web.py` | Flask routes and API endpoints |
| `project.py` | Application entry point |

The frontend uses HTML and CSS for the dashboard structure and layout. JavaScript sends simulation requests to Flask and uses Chart.js to display the returned results.

## 8. Data Export

Simulation results are available in two formats.

**CSV**
- Time.
- Current.
- SoC.
- Terminal voltage.
- Power.
- Cumulative energy.
- Discharged capacity.

**JSON**
- Complete simulation output.
- Time-series arrays.
- Summary metrics.
- Stop reason.
- Model information.

## 9. Model Limitations

The current model has several limitations:

1. A single effective resistance is used across the full SoC range.
2. RC polarization and transient voltage recovery are not modelled.
3. Temperature effects are not included.
4. Battery aging and capacity degradation are not included.
5. Charging behaviour is outside the current simulation scope.
6. Characterization and validation use different cell samples.

These assumptions can lead to larger voltage errors under high-current, low-SoC, or rapidly changing load conditions.

The model is intended as a simplified engineering simulation, not as a substitute for a validated battery management or protection system.

## 10. Possible Future Work

Potential extensions include:

- Adding an RC equivalent-circuit branch.
- Making resistance dependent on SoC and temperature.
- Modelling transient voltage recovery.
- Comparing different numerical time steps.
- Validating against additional cell samples and discharge profiles.
- Connecting the simulation to measured hardware data.
