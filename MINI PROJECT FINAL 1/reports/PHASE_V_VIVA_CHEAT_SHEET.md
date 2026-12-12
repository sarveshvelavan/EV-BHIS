# EV-BHIS — Master Viva Cheat Sheet (Quick Reference)

**Project:** EV Battery Health & Intelligence System (EV-BHIS)  
**Scope:** Academic Student Engineering Project  
**Status:** FROZEN & VERIFIED  

---

## 1. Project One-Liner
> *"EV-BHIS is a multi-model software platform that analyzes EV battery telemetry to estimate State of Health (SOH %), assign a Health Grade (A–F), predict Remaining Useful Life (RUL in cycles), estimate current discharge operating time (minutes), and generate automated PDF inspection certificates."*

---

## 2. Core Intelligence Models Summary

| Model ID | Target Variable | Target Unit | Model Architecture | Unseen Holdout Metrics (`BAT_13`–`BAT_16`) | Artifact Location |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Model 1** | `soh_pct` | Percent (%) | `HistGradientBoostingRegressor` | MAE: **0.9299%** \| RMSE: **1.2109%** \| $R^2$: **0.9797** | `models/battery_soh_model.pkl` |
| **Model 2** | `rul_cycles` | Cycles | `GradientBoostingRegressor` | MAE: **21.38 cycles** \| RMSE: **28.77 cycles** \| $R^2$: **0.9305** | `models/battery_rul_model.pkl` |
| **Model 3** | `remaining_time_s` | Seconds / Min | `HistGradientBoostingRegressor` | Evaluates current discharge down to $V \le 3.00\text{V}$ cutoff | `models/battery_remaining_time_model.pkl` |

---

## 3. Key Thresholds & Health Grading

- **EOL Threshold (Retirement):** Defined strictly as $\text{SOH} \le 80.0\%$ ($2.00\text{ Ah}$ usable capacity relative to $2.50\text{ Ah}$ reference).
- **EOD Threshold (Cutoff):** Defined strictly as terminal voltage $V \le 3.00\text{V}$.
- **Deterministic Health Grades:**
  - **Grade A:** $\text{SOH} \ge 90.0\%$
  - **Grade B:** $80.0\% \le \text{SOH} < 90.0\%$
  - **Grade C:** $70.0\% \le \text{SOH} < 80.0\%$ (Below automotive EOL)
  - **Grade D:** $60.0\% \le \text{SOH} < 70.0\%$
  - **Grade F:** $\text{SOH} < 60.0\%$
  - **Grade N/A:** Single-discharge uploads (multi-cycle degradation data absent).

---

## 4. Demonstration Outputs Summary

| Demo File | SOH (%) | Health Grade | RUL (cycles) | Remaining Discharge Time | Reliability Rating | Key Scientific Takeaway |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `01_healthy_multicycle.csv` | **97.8%** | **Grade A** | **321 cycles** | **31.1 min** | **HIGH** | Healthy pack; long cycle life remaining. |
| `02_moderate_multicycle.csv` | **87.6%** | **Grade B** | **132 cycles** | **26.6 min** | **HIGH** | Normal wear; above 80% EOL boundary. |
| `03_degraded_multicycle.csv` | **73.2%** | **Grade C** | **0 cycles** | **24.4 min** | **HIGH** | Below 80% EOL boundary; RUL=0 while trip time=24.4m. |
| `04_critical_multicycle.csv` | **62.7%** | **Grade D** | **0 cycles** | **22.3 min** | **HIGH** | Severe degradation; replacement recommended. |
| `05_high_load_hot_single.csv` | **N/A** | **N/A** | **N/A** | **25.5 min** | **MEDIUM** | Single discharge run; SOH/RUL N/A by design. |

---

## 5. Main Project Limitation Statement
> *"Our intelligence models are trained and validated on physics-informed synthetic Li-ion degradation telemetry with battery-wise holdout testing. Physical test bench validation (e.g., NASA Ames or CALCE datasets) and live vehicle BMS CAN bus integration are designated as future work."*

---

## 6. Top 10 Most Important Viva Answers

1. **Why three models?** SOH (capacity %), RUL (retirement cycles), and Discharge Time (trip minutes) are mathematically separate targets. Separate models prevent shortcut fitting.
2. **What is SOH?** $\text{SOH}\% = 100 \times \frac{Q_{usable}}{Q_{ref}}$ ($Q_{ref} = 2.50\text{ Ah}$).
3. **What is RUL?** Remaining charge-discharge cycles until SOH reaches 80.0%.
4. **RUL vs Discharge Time?** RUL = long-term retirement cycles; Discharge Time = short-term trip operating minutes down to 3.00V.
5. **Why RUL=0 while Discharge Time=24 min?** RUL=0 means 80% EOL retirement boundary is crossed. The battery can still operate for 24 minutes in its current trip.
6. **Why EOL at 80% SOH?** SAE/IEEE automotive standard where resistance growth and thermal dissipation accelerate non-linearly.
7. **How was target leakage prevented?** Purged capacity encodings, varied C-rate loads ($1.5\text{A}$–$2.5\text{A}$), enforced $r < 0.995$ pre-training audit.
8. **Why Battery-Wise split?** Train on `BAT_01`–`BAT_12`, test on `BAT_13`–`BAT_16`. Prevents temporal leakage across adjacent cycles.
9. **Why GBDT over Deep Learning?** GBDTs (`HistGradientBoosting`) outperform LSTMs on tabular cycle summary features, train in seconds, and offer clear interpretability.
10. **Why EOD ≠ Grade F?** 3.00V EOD means the battery is currently depleted (discharged), not degraded. Grade is derived strictly from SOH capacity.

---

## 7. Five Statements NEVER to Say in Viva!

1. ❌ *"Our model is 97.97% accurate."* $\to$ ✅ *"Our model achieved an R² score of 0.9797 on unseen holdout test batteries."*
2. ❌ *"RUL means remaining hours or kilometers."* $\to$ ✅ *"RUL predicts remaining charge-discharge cycles until the 80% EOL threshold."*
3. ❌ *"RUL = 0 means the battery is dead and has no energy left."* $\to$ ✅ *"RUL = 0 means the battery has crossed the 80% retirement boundary."*
4. ❌ *"When voltage hits 3.00V, the battery is Grade F."* $\to$ ✅ *"3.00V is End-of-Discharge (depleted run). Health Grade is derived strictly from SOH capacity."*
5. ❌ *"Our model is validated on real commercial EV fleet hardware."* $\to$ ✅ *"Our pipeline was validated on controlled physics-informed synthetic degradation telemetry with unseen holdout testing."*
