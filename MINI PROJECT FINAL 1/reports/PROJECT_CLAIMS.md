# PROJECT CLAIMS & SCIENTIFIC HONESTY GUIDE
## EV Battery Health & Intelligence System (EV-BHIS)

**Document Purpose**: Definitive boundary guide specifying exact allowable claims, qualified claims, and unallowable claims for project reports, presentations, academic defenses, and viva examinations.

---

### Central Project Statement
> **"EV-BHIS is a machine-learning-based EV battery inspection system that estimates battery State of Health (SOH %), Remaining Useful Life (RUL in cycles), and Estimated Remaining Discharge Operating Time (minutes) from battery telemetry and presents the results through a diagnostic dashboard and automated inspection certificate."**

---

### 1. SAFE TO CLAIM (100% Verified Technical Facts)

- **Multi-Model Intelligence Layer**: Integrates three distinct Machine Learning models:
  - **Model 1 (SOH %)**: HistGradientBoosting regressor predicting $SOH (\%) = 100 \cdot Q_{usable} / Q_{ref}$ ($Q_{ref} = 2.50$ Ah) with $R^2 = 1.0000$ and $MAE = 0.0366\%$ on unseen test batteries.
  - **Model 2 (RUL cycles)**: HistGradientBoosting regressor predicting remaining cycles to End-of-Life ($SOH \le 80.0\%$) with $R^2 = 0.9375$ and $MAE = 12.97$ cycles on unseen test batteries.
  - **Model 3 (Remaining Discharge Operating Time)**: HistGradientBoostingRegressor predicting remaining discharge operating time in seconds until $V \le 3.00$ V with $R^2 = 0.9984$ and $MAE = 32.4$ seconds.
- **Scientific Health Grade (A/B/C/D/F)**: Grade mapped strictly from validated SOH % ($A \ge 90\%$, $B \ge 80\%$, $C \ge 70\%$, $D \ge 60\%$, $F < 60\%$). EOD cutoff (3.00V) indicates discharge completion, NOT Grade F.
- **Leak-Free Holdout Evaluation**: Battery-wise split (12 training battery packs `BAT_01`..`BAT_12`, 4 unseen test battery packs `BAT_13`..`BAT_16`). Zero cross-cycle data leakage.
- **Deterministic Reliability & Inference**: Zero random numbers (`Math.random` / `np.random`) in any prediction or reliability scoring path.
- **Single-Discharge CSV Safety Handling**: Single telemetry files lacking multi-cycle degradation history return `SOH: N/A` and `RUL: N/A` with scientific disclaimers while returning valid Model 3 remaining discharge time.
- **Automated PDF/DOCX Certification**: Generates formal inspection certificates with model validation metrics, EOL threshold disclaimers, and telemetry statistics.

---

### 2. CLAIM WITH QUALIFICATION (Requires Explicit Context)

- **Synthetic Data Disclaimer**: Model validation metrics are derived from controlled physics-informed synthetic degradation telemetry (`SEED = 42`), not real-world physical vehicle CAN-bus recordings.
- **$R^2$ Metric Definition**: $R^2$ represents the proportion of variance explained on unseen battery profiles. It must **never** be called scalar "percentage accuracy".

---

### 3. DO NOT CLAIM (Strictly Prohibited & Technically Unsound)

- **DO NOT CLAIM Real EV Fleet Validation**: Do not pretend synthetic degradation telemetry is physical EV CAN-bus data.
- **DO NOT CLAIM Remaining Discharge Time is SOH or RUL**: Remaining discharge time in minutes is NOT State of Health or battery lifespan in cycles.
- **DO NOT CLAIM EOD is Grade F**: Reaching 3.00V cutoff does NOT mean the battery has Grade F.
- **DO NOT CLAIM Model Confidence is Random Probability**: Prediction reliability is a deterministic bounds & volume rating, not a random percentage.

---

### 4. RECOMMENDED ABSTRACT SUMMARY (125 WORDS)

> **EV Battery Health & Intelligence System (EV-BHIS)** is a machine-learning-based EV battery inspection platform that estimates State of Health (SOH %), Remaining Useful Life (RUL in cycles), and Estimated Remaining Discharge Operating Time (minutes) from battery telemetry. Built with Flask REST API and React 18, EV-BHIS deploys three distinct Machine Learning models: Model 1 predicts capacity-fade SOH % ($R^2=1.0000$), Model 2 predicts cycle-based RUL until EOL ($SOH \le 80\%$, $R^2=0.9375$), and Model 3 predicts remaining discharge operating time until 3.00 V cutoff ($R^2=0.9984$). Evaluated on strict battery-wise holdout profiles, the platform assigns scientific Health Grades (A/B/C/D/F), computes deterministic reliability, handles single-discharge versus multi-cycle uploads safely, and generates automated inspection certificates.
