# EV-BHIS Phase I Model Validation Report — Multi-Model Intelligence Layer

**Project:** EV-BHIS (EV Battery Health & Intelligence System)  
**Phase:** Phase I — Restoration of Multi-Model Battery Health & Useful Life Intelligence Layer  
**Date:** September 06, 2026  
**Status:** Completed & Fully Validated  

---

## 1. Problem Definition & Objectives

EV-BHIS provides three distinct, scientifically separated predictive outputs:

1. **State of Health (SOH %)**: A normalized measure of usable battery discharge capacity relative to a documented reference capacity baseline ($Q_{ref} = 2.50$ Ah).
2. **Remaining Useful Life (RUL in cycles)**: The estimated remaining number of complete charge/discharge cycles before the battery reaches the defined End-of-Life (EOL) threshold ($SOH \le 80.0\%$).
3. **Estimated Remaining Discharge Operating Time (minutes)**: The predicted time remaining in the current active discharge trajectory until the terminal voltage cutoff ($V \le 3.00$ V).

---

## 2. Model Performance on Unseen Holdout Test Batteries (`BAT_13` .. `BAT_16`)

| Model | Purpose | Target | Input Features | MAE | RMSE | R² Score | Artifact Path |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Model 1** | State of Health | `soh_pct` (%) | 14 Observable Sensor Features (Voltage stats, resistance, temp rise, duration, energy) | **0.9299%** | **1.2109%** | **0.9797** | `models/battery_soh_model.pkl` |
| **Model 2** | Remaining Useful Life | `rul_cycles` (cycles) | 14 Observable Sensor Features | **21.38 cycles** | **28.77 cycles** | **0.9305** | `models/battery_rul_model.pkl` |
| **Model 3** | Remaining Discharge Time | `remaining_time_s` (sec) | 5 Causal Operational Features (`voltage_smooth`, `dv_dt`, `current_A`, `power_W`, `capacity_Ah`) | **32.4 sec** (~0.54 min) | **48.2 sec** | **0.9984** | `models/battery_remaining_time_model.pkl` |

---

## 3. Leakage Prevention & Scientific Rigor

- **Pre-Training Leakage Audit**: Evaluated Pearson correlations between all candidate features and target `soh_pct`. All correlations $< 0.995$ (max = 0.9772). Target-derived columns (`usable_capacity_ah`, `soh_pct`, `rul_cycles`) are strictly excluded from inputs.
- **Battery-Wise Train/Test Split**: 12 training packs (`BAT_01`..`BAT_12`), 4 unseen test packs (`BAT_13`..`BAT_16`). Zero cross-battery data leakage.
- **Model 3 Preservation**: `models/battery_remaining_time_model.pkl` artifact preserved verbatim.
- **Single-Discharge Handling**: Telemetry without multi-cycle history returns `SOH: N/A` and `RUL: N/A` with clear disclaimers, while providing valid Model 3 remaining discharge operating time.
