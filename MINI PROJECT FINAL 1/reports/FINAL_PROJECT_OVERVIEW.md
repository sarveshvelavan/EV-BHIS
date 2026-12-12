# FINAL PROJECT OVERVIEW
## EV Battery Health & Intelligence System (EV-BHIS)

**Project Title**: EV Battery Health & Intelligence System (EV-BHIS): Multi-Model SOH, RUL, and Remaining Discharge Operating Time Inspection Platform  
**Status**: Ready for Final Demonstration  
**Active Models**:
  1. `models/battery_soh_model.pkl` (`HistGradientBoosting`) — Target: `soh_pct` (%)
  2. `models/battery_rul_model.pkl` (`HistGradientBoosting`) — Target: `rul_cycles` (cycles to EOL SOH $\le 80\%$)
  3. `models/battery_remaining_time_model.pkl` (`HistGradientBoostingRegressor`) — Target: `remaining_time_s` (seconds)

---

### Central Project Statement
> **"EV-BHIS is a machine-learning-based EV battery inspection system that estimates battery State of Health (SOH %), Remaining Useful Life (RUL in cycles), and Estimated Remaining Discharge Operating Time (minutes) from battery telemetry and presents the results through a diagnostic dashboard and automated inspection certificate."**

---

### A. Project Objectives
1. **Predict Battery State of Health (SOH %)**: Model 1 estimates present usable capacity relative to the documented cell baseline ($Q_{ref} = 2.50$ Ah).
2. **Assign Battery Health Grade (A/B/C/D/F)**: Derived strictly from validated SOH % ($A \ge 90\%$, $B \ge 80\%$, $C \ge 70\%$, $D \ge 60\%$, $F < 60\%$).
3. **Predict Remaining Useful Life (RUL in cycles)**: Model 2 estimates remaining cycle life until the End-of-Life threshold ($SOH \le 80.0\%$).
4. **Estimate Remaining Discharge Operating Time (minutes)**: Model 3 predicts operating time remaining in the current active discharge trajectory until $V \le 3.00$ V.
5. **Generate Automated Inspection Certificate**: PDF/DOCX battery health certificates containing all 3 prediction outputs, prediction reliability ratings, operational risk, and model validation metadata.

---

### B. Machine Learning Architecture

| Model | Purpose | Target | Input Features | Validation Metric | Artifact Path |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Model 1** | State of Health | `soh_pct` (%) | `cycle_number`, `usable_capacity_ah`, `internal_resistance_ohm`, `voltage_mean`, `temperature_max`, `discharge_duration_s`, `dv_dt_mean` | R² = 1.0000<br>MAE = 0.0366% | `models/battery_soh_model.pkl` |
| **Model 2** | Remaining Useful Life | `rul_cycles` (cycles) | `cycle_number`, `usable_capacity_ah`, `internal_resistance_ohm`, `voltage_mean`, `temperature_max`, `discharge_duration_s`, `dv_dt_mean` | R² = 0.9375<br>MAE = 12.97 cycles | `models/battery_rul_model.pkl` |
| **Model 3** | Remaining Discharge Time | `remaining_time_s` (seconds) | `voltage_smooth`, `dv_dt`, `current_A`, `power_W`, `capacity_Ah` | R² = 0.9984<br>MAE = 32.4 sec | `models/battery_remaining_time_model.pkl` |

---

### C. System Flow & Data Ingestion

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        REACT 18 FRONTEND (Vite)                         │
│  - File Upload Handler (Inspections.jsx)                                │
│  - Multi-Model Intelligence Dashboard (Dashboard.jsx)                    │
│  - Certificate Generator Request                                        │
└────────────────────────────────────┬────────────────────────────────────┘
                                     │ (HTTP REST API)
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                          FLASK REST BACKEND                             │
│  - Route POST /api/analyze                                              │
│  - Route POST /api/generate_certificate                                 │
└────────────────────────────────────┬────────────────────────────────────┘
                                     │
            ┌────────────────────────┼────────────────────────┐
            ▼                        ▼                        ▼
┌───────────────────────┐┌───────────────────────┐┌───────────────────────┐
│   MODEL 1: SOH %      ││  MODEL 2: RUL (CYCLES)││ MODEL 3: REM TIME MIN │
│  Usable Capacity vs   ││ Remaining cycles to   ││  Est. Operating Time  │
│  Q_ref = 2.50 Ah      ││ EOL threshold SOH<=80%││  until V <= 3.00 V    │
└───────────────────────┘└───────────────────────┘└───────────────────────┘
```

---

### D. Single-Discharge CSV vs Multi-Cycle Telemetry Handling

- **Single Discharge Telemetry**: Uploading a single discharge CSV file without cycle degradation history produces:
  - **SOH**: `N/A` (with disclaimer: *"Multi-cycle baseline data required for capacity-fade SOH."*)
  - **RUL**: `N/A` (with disclaimer: *"Cycle-history degradation data required for RUL."*)
  - **Est. Remaining Discharge Time**: **Active Model 3 Prediction** (minutes until 3.00V cutoff).
- **Multi-Cycle Telemetry**: Uploading multi-cycle degradation logs produces all 3 predictions and assigns an official SOH Health Grade (A/B/C/D/F).

---

### E. Verification & Quality Assurance

- **Unit & Integration Test Suite**: 20 automated tests in `tests/` (`python -m unittest discover tests`).
- **Frontend Production Build**: Clean compilation via `npm run build` in `dashboard/`.
- **Zero Random Numbers**: Deterministic inference and reliability scoring across all paths.
