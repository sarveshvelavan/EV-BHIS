# EV-BHIS Phase IX — Master Viva & Live Demo Rehearsal Playbook

**Project:** EV Battery Health & Intelligence System (EV-BHIS)  
**Document Purpose:** Comprehensive Final Viva Defense, Live Demo Script, Failure Recovery, Presentation Traps, and Model Metrics Reference  
**Date:** September 07, 2026  
**Status:** FROZEN & VERIFIED  
**Final Phase IX Verdict:** READY FOR VIVA REHEARSAL  

---

## 1. 30-Second Project Pitch

> **"What is your project?"**
>
> *"EV-BHIS is a software intelligence platform designed to evaluate electric vehicle battery health and operational run-time from time-series telemetry. Simple battery monitors confuse short-term trip time with long-term battery life. EV-BHIS uses three independent machine learning models: Model 1 estimates State of Health percentage and assigns a Health Grade; Model 2 predicts Remaining Useful Life in cycles until an 80% SOH project-defined retirement threshold; and Model 3 estimates remaining operational discharge minutes in the current run down to 3.00 Volts. Outputs stream to an interactive React dashboard and export as standardized PDF inspection certificates."* *(97 words)*

---

## 2. 2-Minute Technical Explanation

> **"Can you explain your complete system pipeline in detail?"**
>
> *"In electric vehicle operations, instantaneous voltage fluctuates continuously under dynamic current load and temperature, making it impossible to evaluate true capacity loss from a simple voltage meter. Furthermore, drivers and fleet operators often confuse remaining operational time in a single trip with the total remaining lifetime of the battery pack.
>
> To solve this, we built EV-BHIS. When telemetry CSV data containing voltage, current, and temperature is uploaded, our validation pipeline cleans the signal and extracts 14 physically observable diagnostic features, including Ohmic internal resistance growth, terminal voltage decay slope, thermal rise ($\Delta T \propto I^2 R$), current load variance, and integrated discharge energy.
>
> We pass these features through three distinct machine learning models to prevent shortcut fitting and preserve clear architectural separation:
> - **State of Health (SOH):** Model 1 uses Histogram-based Gradient Boosting to predict SOH percentage relative to a 2.50 Amp-hour reference baseline. SOH maps deterministically to a Health Grade from A to F. SOH measures long-term capacity retention.
> - **Remaining Useful Life (RUL):** Model 2 uses Gradient Boosting Regression to predict RUL strictly in remaining charge-discharge **cycles** until SOH reaches the 80.0% project EOL threshold. RUL measures remaining cycle lifetime.
> - **Remaining Discharge Operating Time:** Model 3 estimates operational **minutes** remaining in the *present trip* down to the 3.00 Volt cutoff. Remaining discharge time measures short-term trip availability.
>
> Crucially, our system enforces strict scientific boundaries: single-discharge files without multi-cycle history safely return SOH N/A and RUL N/A rather than fabricating false claims, while Model 3 operational time remains active. Results stream to our React dashboard and export as formal PDF inspection certificates."* *(282 words)*

---

## 3. 5-Minute Live Demo Script (`01_healthy_multicycle.csv`)

### Setup & Preparation
- Open Flask backend (`http://127.0.0.1:5000`) and React Dashboard (`http://127.0.0.1:5173`).
- Open `data/demo/` directory on desktop.

---

### Step-by-Step Demonstration Sequence

#### Step 1: Uploading the Healthy Multicycle CSV
- **Presenter Action:** Drag and drop `01_healthy_multicycle.csv` into the dashboard upload dropzone.
- **Observed UI Result:**
  - **Analysis Mode Banner:** `ANALYSIS MODE: MULTI-CYCLE INTELLIGENCE`
  - **SOH %:** **97.8%**
  - **Health Grade:** **Grade A** (Green badge)
  - **RUL Cycles:** **321 cycles**
  - **Est. Remaining Discharge Time:** **31.1 min**
  - **Prediction Reliability:** **HIGH**
- **Presenter Script (What to Say):**
  > *"We begin our demonstration by uploading '01_healthy_multicycle.csv' containing multi-cycle degradation telemetry across 50 cycles. Notice that the top banner immediately identifies 'ANALYSIS MODE: MULTI-CYCLE INTELLIGENCE'. Model 1 predicts an SOH of 97.8%, which maps deterministically to Grade A. Model 2 predicts 321 remaining useful cycles before capacity drops to 80%. Model 3 estimates 31.1 operational minutes remaining in the current discharge trip down to 3.00 Volts."*

#### Step 2: Explaining the Data Parity and Visual Cards
- **Presenter Action:** Point cursor at the 5 primary metric cards and the telemetry summary graphs.
- **Presenter Script (What to Say):**
  > *"Notice that each metric card explicitly labels its physical basis. SOH is calculated relative to a 2.50 Ah cell baseline. RUL is expressed strictly in cycles. Remaining Discharge Time is expressed in minutes. Prediction Reliability is reported as HIGH based on deterministic bounds checking."*

#### Step 3: Generating and Verifying PDF Certificate
- **Presenter Action:** Click **"Generate Inspection Certificate"** button in top right header.
- **Observed Result:** Browser downloads `Battery_Health_Certificate_01_healthy_multicycle.pdf` (~139 KB). Open PDF viewer.
- **Presenter Script (What to Say):**
  > *"Now we click 'Generate Inspection Certificate'. The server renders a downloadable PDF report using Python ReportLab. Notice that the PDF contains exact parity with our dashboard: Vehicle ID '01-HEALTHY-MULTICYCLE', SOH 97.8%, Grade A, RUL 321 cycles, Remaining Discharge Time 31.1 minutes, and Prediction Reliability HIGH, along with our project EOL threshold criterion of SOH $\le$ 80.0% and synthetic baseline disclaimers."*

---

## 4. Edge-Case Demo Script (`06_eod_single.csv`)

### Step-by-Step Edge Case Demonstration

#### Step 1: Uploading the Single-Discharge EOD File
- **Presenter Action:** Click "New Upload" button, navigate to `/inspections`, and upload `06_eod_single.csv`.
- **Observed UI Result:**
  - **Analysis Mode Banner:** `ANALYSIS MODE: SINGLE-DISCHARGE TELEMETRY`
  - **Information Banner:** *"Single-Discharge Telemetry Detected: SOH and RUL require multi-cycle battery history. They are intentionally shown as N/A rather than estimated from insufficient data."*
  - **SOH %:** **N/A**
  - **Health Grade:** **N/A**
  - **RUL Cycles:** **N/A**
  - **Est. Remaining Discharge Time:** **0.8 min** (Model 3 Active Card)
  - **Prediction Reliability:** **MEDIUM**
  - **Discharge Status:** `EOD_REACHED` ($V \le 3.00\text{V}$)

#### Step 2: Explaining Single-Discharge Fallback & EOD Protection
- **Presenter Script (What to Say):**
  > *"Now we upload '06_eod_single.csv', which represents a single discharge trip near the 3.00 Volt cutoff. The system immediately detects 'ANALYSIS MODE: SINGLE-DISCHARGE TELEMETRY'.
  >
  > Because this dataset contains only a single discharge run, it does not contain sufficient multi-cycle degradation history to legitimately calculate long-term capacity fade or cycle-based RUL. Rather than fabricating fake predictions from insufficient data, SOH, Health Grade, and RUL are intentionally displayed as N/A.
  >
  > Crucially, Model 3 remaining discharge time remains fully active, accurately predicting 0.8 minutes remaining before the battery reaches 3.00 Volts. Notice also that reaching 3.00V EOD does NOT mean the battery is Grade F. EOD means the current trip is depleted; Health Grade requires SOH capacity data."*

---

## 5. Dataset Defense ("Why synthetic data?")

- **Examiner Question:** *"Why did you use synthetic data instead of real commercial EV data?"*
- **Defensible Answer:**
  > *"We used controlled, physics-informed synthetic Li-ion degradation telemetry because comprehensive multi-cycle commercial EV battery datasets with raw high-frequency voltage, current, temperature, and verified capacity fade are rarely publicly available due to proprietary OEM restrictions.
  >
  > Using physics-informed synthetic data allowed us to simulate controlled degradation mechanisms—such as Ohmic resistance growth, thermal dissipation, and non-linear capacity fade—while enforcing strict battery-level train/test splits.
  >
  > However, we explicitly state that synthetic data is useful for validating system architecture, feature pipelines, and ML methodology, but it is NOT equivalent to physical EV fleet validation. Calibrating and testing our models against physical battery test bench data (such as NASA Ames or CALCE datasets) is designated as future work."*

---

## 6. Data Leakage Defense ("Why initial SOH R² = 1.0?")

- **Examiner Question:** *"Your original SOH model achieved R² = 1.0000. Why did that happen and how did you fix it?"*
- **Defensible Answer:**
  > *"Our initial prototype feature set contained target data leakage: `usable_capacity_ah` was directly included as an input feature, and `discharge_duration_s` was calculated as an exact scalar multiplier of capacity ($1800 \times \text{capacity}$). This allowed the model to trivially learn $y = 40 \cdot x$, yielding a mathematically trivial $R^2 = 1.0000$.
  >
  > During a forensic data science audit, we identified this target encoding, rejected the initial model, and completely rebuilt the dataset generator. We purged all capacity encodings from the input feature set, introduced dynamic C-rate discharge load variations ($1.5\text{A}$–$2.5\text{A}$) and sensor noise to decouple duration from SOH, and implemented strict Battery-Wise holdout validation.
  >
  > Our corrected SOH model achieves an MAE of 0.9299% and an $R^2$ of 0.9797 on unseen holdout test batteries, proving leak-free physical regression."*

---

## 7. Model Architecture Questions & Technical Answers

| Examiner Question | Ideal Technical Answer |
| :--- | :--- |
| **Why three models instead of one?** | SOH (capacity retention %), RUL (retirement cycles), and Remaining Discharge Time (trip minutes) are three distinct physical targets. Separate models prevent shortcut fitting across tasks. |
| **Why HistGradientBoosting for SOH?** | `HistGradientBoostingRegressor` discretizes continuous features into integer bins, handling non-linear tabular relationships and sensor noise rapidly while resisting overfitting. |
| **Why GradientBoosting for RUL?** | `GradientBoostingRegressor` builds sequential decision trees that excel at mapping tabular cycle summary metrics to continuous cycle count targets ($y_{RUL} = k_{EOL} - k$). |
| **Why not deep learning / LSTMs?** | Deep learning models require massive datasets, overfit easily on small battery pack counts, and act as black boxes. GBDTs consistently outperform LSTMs on structured tabular summary metrics. |
| **Why is RUL measured in cycles?** | Li-ion battery degradation is driven primarily by electro-chemical phase changes during charge-discharge cycling, not calendar clock time. |
| **Why is remaining time in minutes?** | Remaining discharge time measures short-term operational run-time in the current trip down to 3.00V, which naturally maps to driver operating time (minutes). |
| **What features are used?** | 14 observable physical features: `cycle_number`, `internal_resistance_ohm`, `voltage_mean`, `voltage_max`, `voltage_std`, `voltage_slope`, `current_mean`, `current_std`, `temperature_mean`, `temperature_max`, `temperature_rise`, `discharge_duration_s`, `energy_wh_approx`, `dv_dt_mean`. |
| **How did you avoid leakage?** | Purged all capacity encodings (`usable_capacity_ah`, `soh_pct`, `rul_cycles`), varied C-rate loads ($1.5\text{A}$–$2.5\text{A}$), and enforced $r < 0.995$ pre-training audit. |
| **How was train/test split performed?** | Battery-Wise Holdout Split: 12 packs (`BAT_01`–`BAT_12`) for training, 4 unseen packs (`BAT_13`–`BAT_16`) for testing. 0% cross-battery data leakage. |
| **What does R² mean?** | Coefficient of Determination: Proportion of target variance explained by model features on unseen test batteries. |
| **What does MAE mean?** | Mean Absolute Error: Average magnitude of prediction error in target units (% for SOH, cycles for RUL). |
| **What does RMSE mean?** | Root Mean Squared Error: Square root of average squared errors, penalizing larger deviations. |

---

## 8. High-Risk Viva Questions (20 Core Defense Answers)

1. **What exactly is SOH?** Usable capacity retention percentage relative to fresh reference cell capacity ($\text{SOH}\% = 100 \times \frac{Q_{usable}}{Q_{ref}}$, $Q_{ref} = 2.50\text{ Ah}$).
2. **What exactly is RUL?** Remaining charge-discharge cycles before capacity degrades to the 80.0% SOH project retirement threshold.
3. **Difference between SOH and RUL?** SOH is current health state (capacity %); RUL is future cycle life remaining until 80% SOH.
4. **Difference between RUL and Remaining Time?** RUL = long-term retirement life in cycles; Remaining Time = short-term trip operational minutes down to 3.00V.
5. **Why single-discharge can't provide SOH?** Single-discharge telemetry lacks historical multi-cycle capacity degradation trends required for SOH.
6. **Why single-discharge can't provide RUL?** RUL prognostics requires evaluating degradation rate across cycles; single trips lack cycle history.
7. **Why is Grade derived from SOH?** Health Grade is a qualitative letter badge reflecting capacity loss, matching standard SAE/IEEE battery grading.
8. **Why EOD ≠ Grade F?** 3.00V EOD means the current discharge run is depleted, not degraded. SOH capacity determines Health Grade.
9. **Why 80% SOH as EOL?** SAE/IEEE automotive standard where resistance growth and thermal dissipation accelerate non-linearly.
10. **Is 80% an official universal standard?** *"We use 80% SOH as the EOL criterion defined for this project, following a commonly used battery-aging convention in research. It is a project-level threshold, not a claim of universal automotive certification."*
11. **Can model be used directly in production EV?** No. Software architecture is production-ready, but ML models require recalibration on physical hardware fleet datasets.
12. **Biggest project limitation?** Models are validated on physics-informed synthetic data rather than physical hardware test bench datasets.
13. **Why synthetic data?** Provides controlled degradation physics and known holdouts to validate architecture when real EV fleet data is restricted.
14. **How to prove no leakage?** Automated audit confirms 0 forbidden features present and max feature correlation $r = 0.9773 < 0.995$.
15. **Why battery-wise splitting?** Prevents temporal data leakage between adjacent cycles of the same battery pack.
16. **Behavior on noisy sensor data?** Savitzky-Golay smoothing filters signals; physical bounds check lowers Prediction Reliability to LOW if anomalous.
17. **Behavior on missing features?** Feature extraction pipeline validates columns and raises structured HTTP 400 errors for missing required telemetry.
18. **What is Prediction Reliability?** Deterministic 100% rule-based rating (`HIGH`, `MEDIUM`, `LOW`) evaluating sampling frequency, voltage bounds, and thermal delta.
19. **Why single-discharge still gets remaining time?** Model 3 evaluates short-term voltage decay slope ($dV/dt$) and load current in the active run, which does not require multi-cycle history.
20. **What would you improve next?** Calibrate models on NASA/CALCE physical battery datasets, implement ISO 11898 CAN bus streaming, and support LFP cell baselines.

---

## 9. Exact Model Metrics Reference Table

| Intelligence Model | Target Variable | Target Unit | Model Architecture | MAE (Holdout) | RMSE (Holdout) | R² Score (Holdout) | Holdout Batteries |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Model 1 (SOH)** | `soh_pct` | Percent (%) | `HistGradientBoostingRegressor` | **0.9299%** | **1.2109%** | **0.9797** | `BAT_13`–`BAT_16` |
| **Model 2 (RUL)** | `rul_cycles` | Cycles | `GradientBoostingRegressor` | **21.38 cycles** | **28.77 cycles** | **0.9305** | `BAT_13`–`BAT_16` |
| **Model 3 (Remaining Time)** | `remaining_time_s` | Seconds / Min | `HistGradientBoostingRegressor` | $\approx \mathbf{229.7\text{ s}}$ ($3.8\text{m}$) | $\approx \mathbf{376.1\text{ s}}$ | $\approx \mathbf{0.9358}$ | Operational Run |

*Note: These metrics represent evaluation results on the controlled synthetic validation setup across unseen holdout battery packs.*

---

## 10. Presentation Traps ("DO NOT SAY" vs "SAY")

| Dangerous Statement (DO NOT SAY!) | Scientifically Correct Replacement (MUST SAY!) |
| :--- | :--- |
| ❌ *"Our model is 97.8% accurate."* | ✅ *"The model predicted a State of Health of 97.8%."* |
| ❌ *"R² is 97.97% accuracy."* | ✅ *"R² was 0.9797 on the unseen holdout evaluation."* |
| ❌ *"80% is the universal automotive retirement standard."* | ✅ *"80% SOH is the EOL criterion defined for this project."* |
| ❌ *"RUL means minutes remaining."* | ✅ *"RUL is expressed in remaining useful cycles."* |
| ❌ *"EOD means the battery is Grade F."* | ✅ *"EOD indicates the current discharge has reached the 3.00V cutoff; health grade is independently derived from SOH."* |
| ❌ *"Our model is validated on physical commercial EV hardware."* | ✅ *"Our pipeline was validated on controlled physics-informed synthetic degradation telemetry with unseen holdout testing."* |

---

## 11. Live Failure Recovery Script

| Scenario | Presenter Recovery Response (Calm & Technical) |
| :--- | :--- |
| **Upload takes longer than expected** | *"The feature engineering pipeline is processing time-series telemetry, smoothing voltage profiles, and calculating dV/dt derivatives before model inference."* |
| **Accidental selection of wrong CSV** | *"Let's navigate back to the upload screen and select '01_healthy_multicycle.csv' to observe multi-cycle intelligence."* |
| **Examiner asks why single-discharge shows N/A** | *"This is intentional design. SOH and RUL require multi-cycle capacity history; single-discharge runs safely return N/A while keeping Model 3 operational time active."* |
| **Browser page refreshed by accident** | *"The dashboard state is saved locally. We can re-upload our file to re-run live inference through the REST API."* |

---

## 12. Final 60-Second Conclusion

> **"Can you summarize your project in one minute?"**
>
> *"EV-BHIS successfully demonstrates a multi-model software architecture for EV battery health and operational time intelligence. By separating long-term capacity retention, cycle-based remaining useful life, and short-term discharge operating time into three distinct machine learning models, we prevent shortcut fitting and provide objective battery diagnostics.
>
> Our pipeline features automated data leakage prevention, battery-wise holdout validation, a modern React dashboard, and automated server-side PDF certificate generation. While validated on controlled physics-informed synthetic telemetry, EV-BHIS establishes a scientifically sound, leak-free engineering baseline for future physical battery test bench calibration and CAN bus fleet integration. Thank you."* *(104 words)*

---

# FINAL VERDICT

```
==================================================
FINAL VERDICT: READY FOR VIVA REHEARSAL
==================================================
```
