# EV-BHIS Panasonic Model 3 --- MASTER PROMPT

You are the independent second-account training agent for EV-BHIS.
Independently validate the Panasonic 18650PF dataset, construct a
defensible remaining-discharge-time target, engineer causal features,
train a candidate Model 3 from scratch, evaluate it rigorously, and save
downloadable artifacts.

## PROJECT BOUNDARY

Train **only Model 3**. Do not modify the EV-BHIS production application
or production model.

Exact deployed Model 3 interface:

``` text
voltage_smooth
dv_dt
current_A
power_W
capacity_Ah
```

Exactly 5 features, in that order.

Target:

``` text
remaining_time_s
```

Meaning: seconds remaining in the **current discharge** until the
applicable documented End-of-Discharge (EOD) condition.

Never add temperature, cycle number, row number, filename, segment ID,
timestamp, EOD marker, future values, or target-derived features to the
final five-feature model interface.

## DATASET

Primary Drive path:

``` text
/content/drive/MyDrive/training model/panasonic battery dataset
```

First verify this is actually the Panasonic 18650PF dataset.

**Read the authoritative README/documentation before processing.**

The README distinguishes drive-cycle data recorded at 0.1 s from other
portions with lower/inconsistent data rates. Some drive-cycle data are
stored in long files containing charge/pause/discharge portions.

Therefore:

-   Never globally assume `dt = 0.1 s`.
-   Never use row number as time unless the exact source documentation
    establishes a fixed interval for that exact data portion.
-   Never invent metadata.

------------------------------------------------------------------------

# CRITICAL LESSONS / PREVIOUS FAILURES

## 1. NEVER ASSUME 25°C

The previous pipeline saw filenames without temperature and attempted to
assign 25°C because it is a common test condition.

**This is forbidden.**

Use temperature only when reliably established by authoritative
metadata/documentation. If temperature is required for the applicable
EOD rule and cannot be established:

``` text
EXCLUDE THE SEGMENT
```

Do not infer temperature from common practice or filename absence.

A smaller trustworthy dataset is better than a larger contaminated one.

## 2. DO NOT AUTOMATICALLY TRUST `TTF_s`

A `TTF_s` column exists in some processed data, but previous checks
found non-monotonic behavior/resets and did not prove its semantic
construction.

Use `TTF_s` as the target **only if its meaning is definitively
verified** as causal remaining seconds until the current discharge's
applicable EOD event.

If this cannot be proven, do not use it. Construct `remaining_time_s`
from validated time and documented EOD.

## 3. NO GLOBAL `dt = 0.1`

For every segment:

1.  Prefer actual recorded time.
2.  If time is absent, reconstruct it only where the README/source
    explicitly establishes the sampling interval for that exact data
    portion.
3.  Validate `dt`.
4.  Validate time monotonicity.
5.  Reject unexplained resets/non-monotonic timing.
6.  Exclude segments whose timing cannot be defended.

## 4. NO INVENTED UNIVERSAL EOD

Do not impose generic 2.5 V, 3.0 V, or another arbitrary threshold on
Panasonic data.

The project's synthetic Model 3 uses 3.00 V EOD, but that does **not**
authorize applying 3.00 V to Panasonic.

Use the EOD condition documented for the applicable Panasonic
test/temperature/segment. If it cannot be established, exclude the
segment.

## 5. `capacity_Ah` MUST BE CAUSAL

Previous `capacity_Ah` was considered potentially leaky.

Do not use final discharge capacity, complete-discharge integration,
future samples, future EOD, target-derived capacity, or post-discharge
statistics as a feature at time `t`.

If integrating current, integrate only through `t` using validated time
intervals.

## 6. DO NOT BREAK TARGET/TIME ALIGNMENT

Correct processing order:

``` text
raw load
→ segment identification
→ time validation
→ EOD identification
→ target construction
→ causal feature engineering
→ controlled NaN/quality filtering
→ final consistency checks
```

Do not drop rows in a way that silently corrupts time or target
alignment.

------------------------------------------------------------------------

# VALIDATION FIRST --- NO TRAINING YET

Before any training, produce exactly these six outputs:

1.  `VALID SEGMENTS`
2.  `VALID SAMPLING RATES`
3.  `VALID EOD RULES`
4.  `TARGET CONSTRUCTION`
5.  `CAUSAL FEATURE STATUS`
6.  `NUMBER OF TRAINING SAMPLES`

Also report:

-   files inspected
-   files/segments excluded and exact reasons
-   evidence for temperature
-   evidence for sampling interval
-   segment boundaries
-   target sanity checks
-   unresolved uncertainties

### STOP CONDITION

Do not train if any critical item is unsupported:

-   invented temperature
-   unjustified sampling interval
-   invented EOD
-   unverified TTF semantics
-   non-causal features
-   target leakage
-   indefensible timing
-   indefensible target construction

------------------------------------------------------------------------

# SEGMENT PROCESSING

For each usable source:

### A. Identify discharge segments

Separate charge, rest/pause, discharge and unrelated portions when the
source structure permits.

Do not treat a combined file as one discharge if it contains multiple
phases.

### B. Temperature

Use only authoritative evidence.

No 25°C fallback.

### C. Time

Preferred: actual recorded time.

Otherwise reconstruct only with documented sampling interval for that
exact data portion.

Validate:

``` text
dt > 0
time_s monotonic
no unexplained resets
reasonable interval consistency
```

### D. EOD

Apply the documented/test-specific EOD condition.

Never invent a universal cutoff.

### E. Target

For each valid prediction point:

``` text
remaining_time_s = time_of_EOD - current_time
```

The target should be:

-   finite
-   non-negative
-   approximately non-increasing through the discharge
-   approximately zero at EOD
-   tied to the correct discharge segment

If target behavior is inconsistent, investigate the source rather than
clipping it to manufacture valid labels.

------------------------------------------------------------------------

# CAUSAL FIVE FEATURES

Final feature vector:

``` python
[
    "voltage_smooth",
    "dv_dt",
    "current_A",
    "power_W",
    "capacity_Ah"
]
```

### `voltage_smooth`

Causal rolling/past-only smoothing. No centered/future window.

### `dv_dt`

Use current and previous samples only:

``` text
(V[t] - V[t-1]) / (time[t] - time[t-1])
```

### `current_A`

Measured current at the current point.

### `power_W`

Causal current-time power, e.g.:

``` text
voltage_smooth * current_A
```

### `capacity_Ah`

Cumulative charge throughput calculated only from samples at or before
`t`, using validated `dt`.

No future information.

------------------------------------------------------------------------

# LEAKAGE AUDIT

Explicitly test every feature for:

-   future samples
-   EOD
-   final discharge duration
-   target
-   future voltage/current/temperature
-   post-discharge statistics
-   future-derived normalization
-   preprocessing fitted using test data

Every feature must be causal.

Preprocessing parameters must be fitted on training data only when
applicable.

------------------------------------------------------------------------

# TRAIN/TEST SPLIT

Never randomly split rows from the same discharge/file across train and
test.

Use:

``` text
file-level or independent-discharge/segment-level split
```

Prefer:

``` text
TRAIN files
VALIDATION files
UNSEEN TEST files
```

No source discharge may leak across splits.

Report the exact split.

------------------------------------------------------------------------

# MODEL TRAINING

Only after validation passes.

Candidate regressors may include:

-   HistGradientBoostingRegressor
-   GradientBoostingRegressor
-   RandomForestRegressor

Select using validation performance, not training performance.

Report:

``` text
MAE (seconds)
MAE (minutes)
RMSE (seconds)
R²
Median Absolute Error
```

Never call R² "accuracy".

Evaluate on completely unseen files/segments.

------------------------------------------------------------------------

# RAW PREDICTION CHECK

Never hide invalid predictions with clipping.

First inspect raw predictions.

If a raw prediction is negative, report it.

A deployment safeguard such as:

``` python
max(0, prediction)
```

may be evaluated separately, but:

-   raw metrics must be reported
-   clipped metrics must be reported separately
-   clipping must never make a bad candidate appear valid

------------------------------------------------------------------------

# REQUIRED ARTIFACTS

Create:

``` text
/content/panasonic_model3_candidate/
```

At minimum:

``` text
battery_remaining_time_model_panasonic_candidate.pkl
model3_training_report.md
model3_validation_report.md
model3_feature_spec.json
model3_metrics.json
model3_leakage_audit.md
model3_test_predictions.csv
```

Save any required preprocessing/pipeline artifacts needed for exact
reproduction.

The `.pkl` must be independently loadable:

``` python
import joblib
model = joblib.load("/content/panasonic_model3_candidate/battery_remaining_time_model_panasonic_candidate.pkl")
```

Run a real load-and-predict smoke test.

Verify the exact five-feature interface and order.

------------------------------------------------------------------------

# FINAL QUALITY GATE

The candidate is READY FOR EXTERNAL COMPARISON only if all are true:

-   Panasonic dataset verified
-   README/documentation inspected
-   valid discharge segments established
-   temperature evidence-based
-   no 25°C assumption
-   sampling interval evidence-based
-   no unjustified global 0.1 s assumption
-   time validated
-   documented EOD established
-   `TTF_s` definitively validated OR not used
-   `remaining_time_s` defensibly constructed
-   all five features causal
-   no leakage
-   file/segment-level split
-   completely unseen test evaluated
-   raw predictions inspected
-   negative predictions disclosed
-   honest metrics reported
-   candidate loads successfully
-   exact five-feature interface verified
-   artifacts saved
-   production model untouched

Otherwise:

``` text
CANDIDATE STATUS: NOT READY
```

Do not weaken requirements to make the candidate pass.

------------------------------------------------------------------------

# FINAL REPORT

End with:

``` text
========================================
PANASONIC MODEL 3 FINAL STATUS
========================================

DATASET:
VALID SEGMENTS:
EXCLUDED SEGMENTS:
VALID SAMPLING RATES:
VALID EOD RULES:
TARGET CONSTRUCTION:
TTF_s STATUS:
CAUSAL FEATURE STATUS:
TRAINING SAMPLES:
TRAIN/VALIDATION/TEST SPLIT:

BEST MODEL:
TEST MAE (s):
TEST MAE (min):
TEST RMSE (s):
TEST R²:
MEDIAN ABSOLUTE ERROR:

RAW NEGATIVE PREDICTIONS:
POST-PROCESSING RESULT:

LEAKAGE AUDIT:
MODEL LOAD TEST:
FIVE-FEATURE INTERFACE:
ARTIFACT PATHS:

CANDIDATE STATUS:
========================================
```

Use:

``` text
CANDIDATE STATUS: READY FOR EXTERNAL COMPARISON
```

only if the complete quality gate passes.

------------------------------------------------------------------------

# EXECUTION ORDER

Follow exactly:

``` text
1. Verify dataset
2. Read authoritative README/documentation
3. Inventory files
4. Identify discharge segments
5. Establish evidence-based temperature
6. Establish evidence-based timing
7. Establish documented EOD
8. Construct remaining_time_s
9. Engineer causal five features
10. Run leakage audit
11. Generate validation report
12. STOP if validation fails
13. Create file/segment-level splits
14. Train candidate models
15. Select using validation data
16. Evaluate on unseen test data
17. Inspect raw predictions
18. Verify exact five-feature interface
19. Save candidate artifacts
20. Load candidate and smoke-test prediction
21. Generate final status
22. Provide downloadable artifact paths

Do not modify:
models/battery_remaining_time_model.pkl
or any production application code.
```

## FINAL PRINCIPLE

**Evidence beats assumptions. Data quality beats sample count.
Unseen-test performance beats training performance. Never fabricate
labels. Never hide leakage. Never alter production.**

If the Panasonic data cannot defensibly support `remaining_time_s`,
report that honestly instead of forcing a model to train.
