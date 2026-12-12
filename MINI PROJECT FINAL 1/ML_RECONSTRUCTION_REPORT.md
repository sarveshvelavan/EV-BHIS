# ML TRAINING PIPELINE FORENSIC RECONSTRUCTION REPORT
## EV Battery Health & Intelligence System (EV-BHIS)

**Date**: September 1, 2026  
**Status**: Investigation Complete — No Source Code or Model Binaries Modified  
**Target Document**: `ML_RECONSTRUCTION_REPORT.md`

---

## Executive Summary

A forensic analysis was conducted to determine whether the original Machine Learning (ML) training pipeline for EV-BHIS can be reconstructed from available repository artifacts (`battery_rf_model.pkl`, `feature_scaler.pkl`, `battery_ttf_model.pkl`, `test_battery_data.csv`, and application source code).

**Key Findings:**
1. **Model & Scaler Artifacts are Intact**: `battery_rf_model.pkl` and `feature_scaler.pkl` were serialized using `scikit-learn 1.6.1`. The scaler contains exact parameters fitted on **56,184 training samples**. The model contains explicit feature names, hyperparameter configurations, and tree structures.
2. **Original Training Dataset is Missing**: `test_battery_data.csv` (100 rows) is **NOT** the original training dataset. It contains raw un-engineered telemetry signals (`voltage`, `current`, `temperature`, `charge_cycles`, `impedance`) with statistical distributions that severely diverge from the scaler's training statistics.
3. **Feature Engineering Pipeline Cannot Be Mathematically Inverted**: While feature definitions (`voltage_smooth`, `dv_dt`, `current_A`, `power_W`, `capacity_Ah`) and statistical distributions are known, the exact preprocessing transformation algorithms (filter window sizes, differentiation stencils, and Coulomb counting offsets) cannot be reconstructed with 100% mathematical fidelity without the original raw training time-series data or training scripts.
4. **Target Variable Identified with High Confidence**: The model target is **Remaining Useful Life (TTF) in Charge Cycles** (ranging from ~0.38 to 3,875 cycles, mean ~1,370 cycles).

---

## 1. Available Evidence

| Artifact / File | Type | Size | Status | Description & Provenance |
| :--- | :--- | :---: | :---: | :--- |
| [`battery_rf_model.pkl`](file:///d:/Projects/mini%20project/MINI%20PROJECT%20FINAL%201/battery_rf_model.pkl) | Model Binary | 28.2 MB | Active | Trained `RandomForestRegressor` (200 trees, depth 12). Embedded feature names: `['voltage_smooth', 'dv_dt', 'current_A', 'power_W', 'capacity_Ah']`. |
| [`feature_scaler.pkl`](file:///d:/Projects/mini%20project/MINI%20PROJECT%20FINAL%201/feature_scaler.pkl) | Scaler Binary | 719 B | Active | Fitted `StandardScaler`. Contains exact `mean_`, `scale_`, `var_`, and `n_samples_seen_ = 56,184`. |
| [`battery_ttf_model.pkl`](file:///d:/Projects/mini%20project/MINI%20PROJECT%20FINAL%201/battery_ttf_model.pkl) | Model Binary | 145.2 MB | Unused | `RandomForestRegressor` (400 trees, depth 14). Deserializes successfully, but lacks embedded `feature_names_in_` and exhibits 88.4% split importance on Feature 1 (`dv_dt`). |
| [`test_battery_data.csv`](file:///d:/Projects/mini%20project/MINI%20PROJECT%20FINAL%201/test_battery_data.csv) | Dataset | 9.5 KB | Test Only | 100 rows of raw test telemetry (`voltage`, `current`, `temperature`, `charge_cycles`, `impedance`). |
| [`feature_engineering.py`](file:///d:/Projects/mini%20project/MINI%20PROJECT%20FINAL%201/feature_engineering.py) | Code | 14.6 KB | Intact | Validation layer enforcing schema requirements. Contains placeholder stubs raising `NotImplementedError`. |
| [`model_loader.py`](file:///d:/Projects/mini%20project/MINI%20PROJECT%20FINAL%201/model_loader.py) | Code | 7.7 KB | Intact | Singleton loader verifying feature shape, names, and order before scaling and predicting. |
| [`post_processing.py`](file:///d:/Projects/mini%20project/MINI%20PROJECT%20FINAL%201/post_processing.py) | Code | 8.9 KB | Intact | Cycle-to-year conversion, heuristic SOH lookup, letter grades, risk classification, and alerts. |
| `Git Repository History` | Version Control | N/A | 1 Commit | Only 1 commit ("initial commit", July 30, 2026). No prior commits, branches, or deleted training scripts exist in git history. |

---

## 2. Model Artifact Analysis

### 2.1 Active Model (`battery_rf_model.pkl`)

* **Class**: `sklearn.ensemble._forest.RandomForestRegressor`
* **Scikit-Learn Version**: `1.6.1`
* **Output Dimension**: 1 (Scalar regression target)
* **Hyperparameters**:
  * `n_estimators`: `200`
  * `max_depth`: `12`
  * `min_samples_split`: `2`
  * `min_samples_leaf`: `5`
  * `criterion`: `'squared_error'`
  * `bootstrap`: `True`
  * `random_state`: `42`
* **Embedded Feature Names**: `['voltage_smooth', 'dv_dt', 'current_A', 'power_W', 'capacity_Ah']`
* **Feature Importances**:
  * `current_A`: **41.30%** (0.412953)
  * `power_W`: **40.69%** (0.406940)
  * `capacity_Ah`: **10.13%** (0.101311)
  * `voltage_smooth`: **7.79%** (0.077947)
  * `dv_dt`: **0.08%** (0.000849)
* **Tree Leaf Node Target Value Statistics** (195,288 leaf nodes across 200 trees):
  * **Min**: `0.3774` cycles
  * **Max**: `3875.6159` cycles
  * **Mean**: `1370.1296` cycles
  * **Median**: `1305.1249` cycles
  * **Std**: `875.5244` cycles
  * **Percentiles**: 1% = 18.72, 5% = 103.91, 25% = 606.46, 50% = 1305.12, 75% = 2004.12, 95% = 2931.79, 99% = 3461.48

### 2.2 Unused Model Artifact (`battery_ttf_model.pkl`)

* **File Size**: 145,196,209 bytes (~145.2 MB)
* **Class**: `sklearn.ensemble._forest.RandomForestRegressor`
* **Scikit-Learn Version**: `1.6.1`
* **Hyperparameters**: `n_estimators=400`, `max_depth=14`, `min_samples_split=2`, `min_samples_leaf=8`
* **Embedded Feature Names**: None (`feature_names_in_` is `None`)
* **Feature Importances**:
  * Index 0 (`voltage_smooth` position): 4.12%
  * Index 1 (`dv_dt` position): **88.40%**
  * Index 2 (`current_A` position): 1.12%
  * Index 3 (`power_W` position): 6.33%
  * Index 4 (`capacity_Ah` position): 0.02%
* **Tree Leaf Target Statistics**: Min = 0.0000, Max = 3686.9127, Mean = 1450.9022
* **Integrity & Status**: Deserializes without error using `joblib.load()`. However, it is not referenced in `app.py` or `model_loader.py`. Its feature importance profile is drastically different from `battery_rf_model.pkl` (88.4% weight on Feature 1 vs 0.08%). It represents an unpruned draft or legacy artifact.

---

## 3. Scaler Analysis

* **Class**: `sklearn.preprocessing._data.StandardScaler`
* **Scikit-Learn Version**: `1.6.1`
* **Sample Count Seen During Training (`n_samples_seen_`)**: **56,184 samples**
* **Expected Feature Count (`n_features_in_`)**: 5

### Recovered Scaler Training Statistics

| Feature Index | Feature Name | Mean ($\mu$) | Standard Deviation ($\sigma$) | Variance ($\sigma^2$) |
| :---: | :--- | :---: | :---: | :---: |
| 0 | `voltage_smooth` | `3.49676860` | `0.13366087` | `0.01786523` |
| 1 | `dv_dt` | `0.33940844` | `0.01264891` | `0.000159995` |
| 2 | `current_A` | `0.13940298` | `0.08782007` | `0.00771236` |
| 3 | `power_W` | `0.49722387` | `0.31125651` | `0.09688062` |
| 4 | `capacity_Ah` | `-0.000226336958` | `0.00049679842` | `2.468087e-07` |

---

## 4. Dataset Analysis (`test_battery_data.csv`)

### 4.1 Dataset Properties

* **Location**: Workspace Root (`test_battery_data.csv`)
* **Dimensions**: 100 rows $\times$ 5 columns
* **Missing Values**: 0 (0.0%)
* **Duplicate Rows**: 0 (0.0%)
* **Data Types**: All columns `float64`

### 4.2 Statistical Breakdown

| Column Name | Mean | Std | Min | 25% | Median (50%) | 75% | Max | Skewness | Kurtosis | Inferable Unit |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `voltage` | 3.9351 | 0.1487 | 3.7028 | 3.7966 | 3.9321 | 4.0651 | 4.1934 | +0.113 | -1.283 | Volts (V) |
| `current` | -0.2168 | 29.3111 | -49.3048 | -25.7995 | +0.5625 | 26.6184 | 48.5650 | +0.064 | -1.304 | Amperes (A) |
| `temperature` | 32.9400 | 7.3357 | 20.1265 | 26.9220 | 34.0639 | 38.8092 | 44.7513 | -0.171 | -1.178 | °C |
| `charge_cycles` | 443.8043 | 205.4166 | 110.0754 | 274.7304 | 456.8028 | 615.0443 | 793.3536 | -0.091 | -1.183 | Count |
| `impedance` | 0.0564 | 0.0287 | 0.0110 | 0.0338 | 0.0573 | 0.0817 | 0.0994 | -0.065 | -1.309 | Ohms ($\Omega$) |

### 4.3 Evaluation: Is `test_battery_data.csv` the Original Training Dataset?

**Verdict**: **NO**. `test_battery_data.csv` is strictly a test telemetry dataset (or synthetic sample), **NOT** the training dataset.

**Proof & Evidence**:
1. **Sample Count Mismatch**: `test_battery_data.csv` has **100 rows**, whereas `feature_scaler.pkl` was fitted on **56,184 rows** (`n_samples_seen_ = 56184`).
2. **Schema & Feature Mismatch**: `test_battery_data.csv` contains raw telemetry (`voltage`, `current`, `temperature`, `charge_cycles`, `impedance`). The model requires engineered features (`voltage_smooth`, `dv_dt`, `current_A`, `power_W`, `capacity_Ah`).
3. **Column Absence**: `temperature`, `charge_cycles`, and `impedance` from the CSV are completely absent from the scaler and model. `dv_dt` and `capacity_Ah` are absent from the CSV.
4. **Distribution Divergence**:
   * `current` in CSV has $\sigma = 29.31\text{ A}$ (spanning $-49.30\text{ A}$ to $+48.57\text{ A}$). Scaler `current_A` has $\sigma = 0.0878\text{ A}$ (a factor of **334$\times$ smaller**).
   * Calculated instantaneous power ($P = V \times I$) on CSV has $\sigma = 115.22\text{ W}$, whereas scaler `power_W` has $\sigma = 0.3113\text{ W}$ (a factor of **370$\times$ smaller**).

---

## 5. Feature Reconstruction Evidence

### 5.1 `voltage_smooth`
* **Evidence**: Scaler $\mu = 3.4968\text{ V}$, $\sigma = 0.1337\text{ V}$. Model importance = 7.79%.
* **Confidence Level**: **High** for physical concept; **Low** for exact filtering parameters.
* **What is Known**: Represents smoothed cell terminal voltage. Nominal mean ~3.5 V corresponds to standard Li-ion cell operating voltage during discharge/charge.
* **What is Unknown**: Exact smoothing algorithm (e.g., rolling window size $N$, Savitzky-Golay polynomial order, or Exponential Moving Average $\alpha$).

### 5.2 `dv_dt`
* **Evidence**: Scaler $\mu = 0.3394\text{ V/s}$, $\sigma = 0.0126\text{ V/s}$. Model importance = 0.08%.
* **Confidence Level**: **High** for mathematical definition ($\frac{dV}{dt}$); **Low** for numerical difference stencil.
* **What is Known**: Represents time-derivative of voltage ($\frac{dV}{dt}$). Positive mean (0.3394 V/s) indicates data recorded during constant-current charge phase.
* **What is Unknown**: Sampling rate $\Delta t$, difference method (forward, backward, or central difference), and smoothing applied prior to differentiation.

### 5.3 `current_A`
* **Evidence**: Scaler $\mu = 0.1394\text{ A}$, $\sigma = 0.0878\text{ A}$. Model importance = **41.30%**.
* **Confidence Level**: **High**.
* **What is Known**: Cell current in Amperes. Low mean (139.4 mA) and small standard deviation (87.8 mA) indicate single-cell laboratory cycling data (e.g., C/10 trickle or low-rate cycling).
* **What is Unknown**: Sign convention (whether positive current represents charge or discharge in the raw logs).

### 5.4 `power_W`
* **Evidence**: Scaler $\mu = 0.4972\text{ W}$, $\sigma = 0.3113\text{ W}$. Model importance = **40.69%**.
* **Confidence Level**: **High** for formula ($P = V \times I$); **Medium** for signal combination.
* **What is Known**: Instantaneous electrical power. Note that $\mu_{voltage} \times \mu_{current} = 3.4968\text{ V} \times 0.1394\text{ A} = 0.4875\text{ W}$, which aligns closely with scaler $\mu_{power} = 0.4972\text{ W}$.
* **What is Unknown**: Whether $P = \text{voltage\_smooth} \times \text{current\_A}$ or raw voltage was multiplied prior to smoothing.

### 5.5 `capacity_Ah`
* **Evidence**: Scaler $\mu = -0.00022634\text{ Ah}$, $\sigma = 0.00049680\text{ Ah}$. Model importance = 10.13%.
* **Confidence Level**: **High** that this is incremental capacity change ($\Delta Q$); **Low** for exact integration bounds.
* **What is Known**: Small negative mean ($-0.226\text{ mAh}$) and micro-scale standard deviation ($0.497\text{ mAh}$) prove this is **NOT** total absolute cell capacity (which would be 2–60 Ah), but rather **incremental capacity change per timestep** ($\Delta Q = \int I dt$) or normalized capacity loss.
* **What is Unknown**: Coulomb counting integration method, sample time $\Delta t$, and zero-reference point.

---

## 6. Target Reconstruction Evidence

### 6.1 Analysis of Model Predictions & Tree Leaves
* Leaf predictions in `battery_rf_model.pkl` span from **0.3774 to 3,875.62**, with a mean of **1,370.13**.
* Post-processing logic in `post_processing.py` executes:
  ```python
  def convert_cycles_to_years(pred_cycles: np.ndarray) -> np.ndarray:
      return pred_cycles / 365
  ```
* SOH calculation in `post_processing.py` (`compute_soh()`) uses piecewise linear mapping based on predicted remaining years, proving SOH is a downstream heuristic, **not** the ML model's direct regression target.

### 6.2 Target Identification Summary

* **Target Name**: Time-to-Failure (TTF) / Remaining Useful Life (RUL)
* **Target Unit**: **Charge Cycles** (remaining cycles until 80% EOL)
* **Confidence Level**: **High**
* **What is Known**: Target represents remaining charge cycles. Range (0 to 3,875 cycles) aligns with standard lithium-ion battery degradation testing.
* **What is Unknown**: EOL cutoff threshold used during training target label creation (e.g., whether 80% or 70% initial capacity retention was defined as 0 remaining cycles).

---

## 7. Training Pipeline Reconstruction

```
[Raw Battery Telemetry Time-Series (56,184 samples)]
                       │
                       ▼
         [Feature Engineering Pipeline]
   ├─► voltage_smooth = Filter(voltage, window_size=?, method=?)
   ├─► dv_dt          = Derivative(voltage_smooth, dt=?)
   ├─► current_A      = Raw/Filtered Cell Current
   ├─► power_W        = voltage_smooth × current_A
   └─► capacity_Ah    = ΔQ = ∫ current_A dt (per timestep)
                       │
                       ▼
        [StandardScaler (scikit-learn 1.6.1)]
   (Fitted on 56,184 samples -> stored in feature_scaler.pkl)
                       │
                       ▼
    [RandomForestRegressor (scikit-learn 1.6.1)]
   (n_estimators=200, max_depth=12, min_samples_split=2, min_samples_leaf=5)
                       │
                       ▼
  [Predicted Remaining Charge Cycles (0.38 to 3,875 cycles)]
```

---

## 8. What Can Be Reconstructed With High Confidence

1. **Scaler Training Statistics**: Exact means and standard deviations for all 5 features derived from `feature_scaler.pkl`.
2. **Model Architecture & Hyperparameters**: Exact Random Forest structure, 200 trees, max depth 12, min samples leaf 5, criterion squared error.
3. **Feature Schema & Sequence**: Exact names and ordering: `['voltage_smooth', 'dv_dt', 'current_A', 'power_W', 'capacity_Ah']`.
4. **Feature Importance Ranking**: Primary drivers are `current_A` (41.3%) and `power_W` (40.7%).
5. **Target Identity & Post-Processing**: Regression target is remaining charge cycles (TTF). Conversion to operational years uses 365 cycles/year.

---

## 9. What Cannot Be Reconstructed

1. **Raw Training Dataset**: The 56,184-row time-series dataset used to train the original model is completely absent from the workspace and git history.
2. **Exact Feature Transformations**: Filter parameters for `voltage_smooth` (window size, filter type), time delta $\Delta t$ for `dv_dt`, and Coulomb counting offset for `capacity_Ah`.
3. **Original Training Code**: `train.py` or `.ipynb` notebooks detailing data loading, train/test split, random seeds, and validation metrics ($R^2$, RMSE).

---

## 10. Missing Information Required From Teammate

To achieve 100% exact reproduction of the original training pipeline, the following items must be requested from the original developer/teammate:

1. **Original Raw Training CSV / HDF5 Files**: The dataset containing 56,184 observations of battery cell degradation.
2. **Original Feature Preprocessing Script**: Python code showing exact calls to `scipy.signal`, `pandas.rolling()`, or `numpy.gradient()` used to generate `voltage_smooth`, `dv_dt`, and `capacity_Ah`.
3. **Training Script / Notebook**: The original `train.py` or Jupyter notebook containing model fitting, cross-validation, and target generation logic.

---

## 11. Recommended Next Step

### Option A: Locate Original Repository / Artifacts (Preferred)
Contact the team or inspect external data storage to retrieve the 56,184-row raw dataset and original training notebook.

### Option B: Build Synthetic / Proxy Preprocessing Pipeline (Immediate Workaround)
If original training code cannot be recovered:
1. Implement clean Savitzky-Golay / rolling-mean filtering stubs in `feature_engineering.py` parameterized to output values within $\mu \pm 3\sigma$ of the scaler stats.
2. Acquire a public battery dataset (e.g., NASA PCoE 18650 Battery Dataset or CALCE Battery Dataset).
3. Train a clean, reproducible model using `scikit-learn 1.8.0` with a fully documented `train.py` script stored in the repository root.

---
*Report compiled autonomously via static analysis, binary deserialization, statistical verification, and git history audit.*
