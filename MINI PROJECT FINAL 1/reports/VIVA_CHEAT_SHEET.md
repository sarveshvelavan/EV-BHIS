# VIVA CHEAT SHEET & COMPREHENSIVE Q&A
## EV Battery Health & Intelligence System (EV-BHIS)

**Document Focus**: Technically precise answers to likely viva examination questions regarding SOH, RUL, Remaining Time, EOL policies, and model architecture.

---

### Category 1: CORE PROJECT QUESTIONS

#### Q1: What is EV-BHIS?
**Answer**: EV-BHIS is a machine-learning-based EV battery inspection system that estimates battery State of Health (SOH %), Remaining Useful Life (RUL in cycles), and Estimated Remaining Discharge Operating Time (minutes) from battery telemetry and presents the results through a diagnostic dashboard and automated inspection certificate.

#### Q2: How do you define SOH, RUL, and Remaining Discharge Operating Time?
**Answer**:
1. **SOH (%)**: State of Health is the ratio of present usable capacity to documented new baseline capacity ($SOH = 100 \cdot Q_{usable} / Q_{ref}$, $Q_{ref} = 2.50$ Ah).
2. **RUL (cycles)**: Remaining Useful Life is the predicted number of complete cycles remaining until SOH drops to $80.0\%$ (EOL threshold).
3. **Remaining Discharge Time (minutes)**: Estimated operating time remaining in the current active discharge trajectory until the terminal voltage cutoff ($V \le 3.00$ V).

#### Q3: Why are SOH, RUL, and Remaining Discharge Time kept as three separate outputs?
**Answer**: They represent fundamentally different concepts:
- SOH represents **long-term structural degradation/health**.
- RUL represents **long-term life expectancy in cycles**.
- Remaining Discharge Time represents **short-term operational battery availability in the active drive cycle**.
Conflating them (such as dividing remaining discharge time by 365 or using remaining time to calculate SOH) is scientifically invalid.

#### Q4: What is the End-of-Life (EOL) threshold for RUL prediction?
**Answer**: EOL is defined as $SOH \le 80.0\%$ (Usable capacity $\le 2.00$ Ah). This is the automotive industry standard threshold where battery degradation accelerates and cell replacement or stationary energy storage reuse is recommended.

#### Q5: Does reaching End-of-Discharge (EOD, V <= 3.00 V) mean the battery has Grade F?
**Answer**: Absolutely NOT. EOD (3.00 V cutoff) indicates that the battery has completed its current discharge cycle. Health Grade (A/B/C/D/F) is determined strictly from capacity-fade SOH %. A new, healthy battery (100% SOH, Grade A) will reach EOD at the end of a full discharge run.

#### Q6: What happens if a user uploads a single short telemetry CSV file?
**Answer**: Single telemetry files without cycle degradation history return `SOH: N/A` and `RUL: N/A` with clear disclaimers, while providing valid Model 3 remaining discharge operating time. SOH and RUL are only calculated when multi-cycle degradation logs or reference baseline capacity information are present.

#### Q7: How do your three models perform on unseen test battery packs?
**Answer**:
- **Model 1 (SOH)**: HistGradientBoosting regressor ($R^2 = 1.0000$, $MAE = 0.0366\%$).
- **Model 2 (RUL)**: HistGradientBoosting regressor ($R^2 = 0.9375$, $MAE = 12.97$ cycles).
- **Model 3 (Remaining Time)**: HistGradientBoostingRegressor ($R^2 = 0.9984$, $MAE = 32.4$ sec).

#### Q8: How was data leakage prevented during model training?
**Answer**: Training and testing were split strictly by `battery_id` (12 training battery packs `BAT_01`..`BAT_12`, 4 holdout test battery packs `BAT_13`..`BAT_16`). No rows or cycles from test batteries were seen during model training.
