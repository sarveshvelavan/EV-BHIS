# TECHNICAL DEBT & SYSTEM LIMITATIONS REPORT
## EV Battery Health & Intelligence System (EV-BHIS)

---

## 1. Missing Training Pipeline & Unreproducible Model Artifacts

* **Item**: Complete absence of model training scripts (`train.py`, `.ipynb`), dataset split parameters, feature engineering transformation rules, or hyperparameter optimization logs.
* **Impact**: The model binary `battery_rf_model.pkl` cannot be reproduced, audited for data leakage, or retrained from raw source data within this repository.
* **Risk**: High. If model performance drifts or dependencies update past unpickling compatibility, the system cannot rebuild its model.

---

## 2. Placeholder Feature Engineering Stubs

* **Item**: Stubs for `compute_voltage_smooth()`, `compute_dv_dt()`, `compute_power()`, and `compute_capacity()` in [`feature_engineering.py`](file:///d:/Projects/mini%20project/MINI%20PROJECT%20FINAL%201/feature_engineering.py) raise `NotImplementedError`.
* **Impact**: Raw telemetry CSV files containing standard sensor signals (`voltage`, `current`, `temperature`, `charge_cycles`, `impedance`) cannot be directly converted into model input features by `app.py`.
* **Current Supported Input Schema**: Uploaded CSV files **must** already contain pre-engineered feature columns:
  * `voltage_smooth`
  * `dv_dt`
  * `current_A`
  * `power_W`
  * `capacity_Ah`

---

## 3. Unused Model Artifact (`battery_ttf_model.pkl`)

* **Item**: A 145.2 MB model binary `battery_ttf_model.pkl` (Random Forest, 400 estimators, max depth 14) exists in the project root folder.
* **Impact**: Unreferenced during application execution. Docstrings in early versions of `app.py` cited `battery_ttf_model.pkl`, but code explicitly loads `battery_rf_model.pkl` (28.2 MB).
* **Remediation**: Clarify whether `battery_ttf_model.pkl` represents a legacy model or an intended replacement, and archive or integrate it accordingly.

---

## 4. Operational & Physics Assumptions

| Parameter / Heuristic | Assumption Value | Location in Codebase | Scientific / Engineering Context |
| :--- | :---: | :--- | :--- |
| **Cycles to Years Ratio** | $365\text{ cycles/year}$ | [`post_processing.py:22`](file:///d:/Projects/mini%20project/MINI%20PROJECT%20FINAL%201/post_processing.py#L22) | Assumes 1 full charge cycle per day. Real-world EV usage varies ($150 - 400\text{ cycles/year}$). |
| **Odometer Estimation** | $250\text{ km/cycle}$ | [`app.py:333`](file:///d:/Projects/mini%20project/MINI%20PROJECT%20FINAL%201/app.py#L333) | Assumes an average EV range of 250 km per charge cycle. |
| **Nominal Pack Capacity Fallback** | $60.0\text{ kWh}$ | [`app.py:354`](file:///d:/Projects/mini%20project/MINI%20PROJECT%20FINAL%201/app.py#L354) | Fallback capacity used when telemetry metrics are incomplete. |
| **SOH Calculation** | Piecewise Linear Lookup | [`post_processing.py:116`](file:///d:/Projects/mini%20project/MINI%20PROJECT%20FINAL%201/post_processing.py#L116) | Derived from predicted TTF years via heuristic linear segments ($90-100\%$, $70-90\%$, $40-70\%$, $<40\%$), not a direct ML target. |
| **Health Grade & Risk Tiers** | Fixed Cutoffs | [`post_processing.py:48, 77`](file:///d:/Projects/mini%20project/MINI%20PROJECT%20FINAL%201/post_processing.py#L48) | Hardcoded threshold boundaries ($6.0, 4.5, 3.0, 2.0, 1.0\text{ years}$). |

---

## 5. Dependency & Serialization Warning

* **Item**: Model and scaler pickles generate `InconsistentVersionWarning` on startup because they were serialized using `scikit-learn 1.6.1` and loaded in environment running `scikit-learn 1.8.0`.
* **Impact**: Non-fatal runtime warning. Future scikit-learn major releases may break unpickling compatibility.
