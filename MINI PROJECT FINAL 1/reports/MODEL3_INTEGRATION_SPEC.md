# Model 3 Integration Specification (Remaining Discharge Time)

This specification defines the strict contract a candidate Model 3 MUST satisfy to be integrated into the EV-BHIS production pipeline.

## 1. File & Format
- **Format**: Scikit-Learn estimator, trained using HistGradientBoostingRegressor, GradientBoostingRegressor, RandomForestRegressor, or Ridge.
- **Serialization**: Saved using `joblib` or `pickle`.
- **Location**: Once approved, replaces `models/battery_remaining_time_model.pkl`.

## 2. Model Input Interface (Features)
The candidate model MUST accept exactly a 2D numpy array with 5 features in the following strict order:
1. `voltage_smooth`
2. `dv_dt`
3. `current_A`
4. `power_W`
5. `capacity_Ah`

**Constraints:**
- No other features are allowed (e.g., DO NOT include temperature, internal resistance, SOC, or cycle number).
- `feature_names_in_` (if available on the estimator) must perfectly match the list above.
- Preprocessing/Scaling: The existing production pipeline DOES NOT perform any global feature scaling (like StandardScaler). If the candidate model requires scaling, the scaler logic must be embedded directly into a Scikit-Learn `Pipeline` object so that calling `.predict(X)` automatically scales the features.

## 3. Target Definition
- **Target**: `remaining_time_s`
- **Units**: Seconds
- **Definition**: The total elapsed operating time remaining from the current telemetry sample until the designated End of Discharge (EOD) voltage cutoff.

## 4. Output Interface (Predictions)
- **Output Type**: A 1D numpy array of `float` (`np.ndarray`).
- **Length**: Must match the exact number of input rows.
- **Constraints**:
  - The raw predictions MUST be numeric and finite (No `NaN`, No `Infinity`).
  - Raw predictions may be negative, but the production pipeline applies a post-processing clip: `np.maximum(0.0, predictions_s)`. It is highly recommended that the candidate model inherently predicts >= 0 without requiring aggressive clipping.

## 5. Integration Process
Any new candidate model must first be placed in `models/candidates/` and evaluated using:
1. `scripts/check_model3_candidate_compatibility.py`
2. `scripts/compare_model3_candidates.py`

Once both tests pass with a performance improvement over the baseline, the candidate can replace the production `.pkl` artifact.
