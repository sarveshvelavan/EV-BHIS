"""
Unit tests for the EV-BHIS ML inference pipeline.

Tests:
  - Feature schema validation (present / missing columns).
  - Feature ordering enforcement.
  - Feature cleaning (NaN, Inf removal).
  - Scaler and model compatibility.
  - Deterministic confidence (no random noise).
  - Post-processing functions.
  - FeatureError structured response.
"""

import unittest

import numpy as np
import pandas as pd

from feature_engineering import (
    EXPECTED_FEATURES,
    FEATURE_SPECS,
    FeatureError,
    validate_feature_schema,
    check_feature_ranges,
    clean_features,
    build_feature_dataframe,
    compute_voltage_smooth,
    compute_dv_dt,
    compute_power,
    compute_capacity,
)
from model_loader import (
    get_model_metadata,
    validate_features,
    predict_cycles,
    IncompatibleFeaturesError,
)
from post_processing import (
    convert_cycles_to_years,
    compute_health_grade,
    compute_risk_level,
    compute_soh,
    compute_confidence,
    generate_alerts,
)


class TestFeatureSchemaValidation(unittest.TestCase):
    """Test feature_engineering.validate_feature_schema()."""

    def _make_valid_df(self) -> pd.DataFrame:
        """Create a DataFrame with all required features."""
        return pd.DataFrame({
            "voltage_smooth": [3.5, 3.6],
            "dv_dt": [0.34, 0.33],
            "current_A": [0.14, 0.15],
            "power_W": [0.50, 0.55],
            "capacity_Ah": [-0.0002, -0.0003],
        })

    def test_valid_schema(self):
        df = self._make_valid_df()
        result = validate_feature_schema(df)
        self.assertTrue(result.is_valid)
        self.assertEqual(result.missing_features, [])

    def test_missing_one_feature(self):
        df = self._make_valid_df().drop(columns=["dv_dt"])
        result = validate_feature_schema(df)
        self.assertFalse(result.is_valid)
        self.assertIn("dv_dt", result.missing_features)

    def test_missing_all_features(self):
        df = pd.DataFrame({
            "voltage": [3.9], "current": [10.0],
            "temperature": [30.0], "charge_cycles": [100.0],
            "impedance": [0.02],
        })
        result = validate_feature_schema(df)
        self.assertFalse(result.is_valid)
        self.assertEqual(len(result.missing_features), 5)

    def test_case_insensitive_match(self):
        df = pd.DataFrame({
            "Voltage_Smooth": [3.5],
            "DV_DT": [0.34],
            "Current_A": [0.14],
            "Power_W": [0.50],
            "Capacity_Ah": [-0.0002],
        })
        result = validate_feature_schema(df)
        self.assertTrue(result.is_valid)

    def test_extra_columns_detected(self):
        df = self._make_valid_df()
        df["extra_column"] = 42
        result = validate_feature_schema(df)
        self.assertTrue(result.is_valid)
        self.assertIn("extra_column", result.extra_features)


class TestFeatureRangeCheck(unittest.TestCase):
    """Test feature_engineering.check_feature_ranges()."""

    def test_in_range_no_warnings(self):
        df = pd.DataFrame({
            "voltage_smooth": [3.5],
            "dv_dt": [0.34],
            "current_A": [0.14],
            "power_W": [0.50],
            "capacity_Ah": [-0.0002],
        })
        warnings = check_feature_ranges(df)
        self.assertEqual(len(warnings), 0)

    def test_out_of_range_warns(self):
        df = pd.DataFrame({
            "voltage_smooth": [3.5],
            "dv_dt": [0.34],
            "current_A": [0.14],
            "power_W": [500.0],  # WAY out of range
            "capacity_Ah": [-0.0002],
        })
        warnings = check_feature_ranges(df)
        power_warnings = [w for w in warnings if w.feature == "power_W"]
        self.assertGreater(len(power_warnings), 0)


class TestCleanFeatures(unittest.TestCase):
    """Test feature_engineering.clean_features()."""

    def _make_df(self, **overrides):
        base = {
            "voltage_smooth": [3.5, 3.6, 3.55],
            "dv_dt": [0.34, 0.33, 0.35],
            "current_A": [0.14, 0.15, 0.13],
            "power_W": [0.50, 0.55, 0.48],
            "capacity_Ah": [-0.0002, -0.0003, -0.0001],
        }
        base.update(overrides)
        return pd.DataFrame(base)

    def test_clean_no_bad_rows(self):
        df = self._make_df()
        cleaned = clean_features(df)
        self.assertEqual(len(cleaned), 3)

    def test_drops_nan_rows(self):
        df = self._make_df(voltage_smooth=[3.5, np.nan, 3.55])
        cleaned = clean_features(df)
        self.assertEqual(len(cleaned), 2)

    def test_drops_inf_rows(self):
        df = self._make_df(power_W=[0.50, np.inf, 0.48])
        cleaned = clean_features(df)
        self.assertEqual(len(cleaned), 2)

    def test_all_bad_raises(self):
        df = self._make_df(
            voltage_smooth=[np.nan, np.nan, np.nan],
        )
        with self.assertRaises(ValueError):
            clean_features(df)


class TestBuildFeatureDataframe(unittest.TestCase):
    """Test feature_engineering.build_feature_dataframe()."""

    def test_valid_csv_succeeds(self):
        df = pd.DataFrame({
            "extra": [1, 2],
            "voltage_smooth": [3.5, 3.6],
            "dv_dt": [0.34, 0.33],
            "current_A": [0.14, 0.15],
            "power_W": [0.50, 0.55],
            "capacity_Ah": [-0.0002, -0.0003],
        })
        result = build_feature_dataframe(df)
        self.assertEqual(result.columns.tolist(), EXPECTED_FEATURES)
        self.assertEqual(len(result), 2)

    def test_raw_telemetry_raises_feature_error(self):
        df = pd.DataFrame({
            "voltage": [3.9], "current": [10.0],
            "temperature": [30.0], "charge_cycles": [100.0],
            "impedance": [0.02],
        })
        with self.assertRaises(FeatureError) as ctx:
            build_feature_dataframe(df)
        self.assertEqual(len(ctx.exception.missing_features), 5)

    def test_feature_error_api_response(self):
        df = pd.DataFrame({
            "voltage": [3.9], "current": [10.0],
            "temperature": [30.0], "charge_cycles": [100.0],
            "impedance": [0.02],
        })
        try:
            build_feature_dataframe(df)
        except FeatureError as fe:
            resp = fe.to_api_response()
            self.assertEqual(resp["error"], "missing_engineered_features")
            self.assertEqual(len(resp["missing_features"]), 5)
            self.assertEqual(resp["expected_features"], EXPECTED_FEATURES)


class TestPlaceholderStubs(unittest.TestCase):
    """Verify placeholder functions raise NotImplementedError."""

    def test_compute_voltage_smooth_raises(self):
        with self.assertRaises(NotImplementedError):
            compute_voltage_smooth(pd.DataFrame())

    def test_compute_dv_dt_raises(self):
        with self.assertRaises(NotImplementedError):
            compute_dv_dt(pd.DataFrame())

    def test_compute_power_raises(self):
        with self.assertRaises(NotImplementedError):
            compute_power(pd.DataFrame())

    def test_compute_capacity_raises(self):
        with self.assertRaises(NotImplementedError):
            compute_capacity(pd.DataFrame())


class TestModelLoader(unittest.TestCase):
    """Test model_loader.py functions."""

    def test_model_metadata(self):
        meta = get_model_metadata()
        self.assertEqual(meta["model_type"], "RandomForestRegressor")
        self.assertEqual(meta["n_features"], 5)
        self.assertEqual(meta["feature_names"], EXPECTED_FEATURES)

    def test_validate_features_correct(self):
        df = pd.DataFrame({
            "voltage_smooth": [3.5],
            "dv_dt": [0.34],
            "current_A": [0.14],
            "power_W": [0.50],
            "capacity_Ah": [-0.0002],
        })
        # Should not raise
        validate_features(df)

    def test_validate_features_wrong_names(self):
        df = pd.DataFrame({
            "voltage": [3.5],
            "current": [10.0],
            "temperature": [30.0],
            "charge_cycles": [100.0],
            "impedance": [0.02],
        })
        with self.assertRaises(IncompatibleFeaturesError):
            validate_features(df)

    def test_validate_features_wrong_order(self):
        df = pd.DataFrame({
            "dv_dt": [0.34],
            "voltage_smooth": [3.5],
            "current_A": [0.14],
            "power_W": [0.50],
            "capacity_Ah": [-0.0002],
        })
        with self.assertRaises(IncompatibleFeaturesError):
            validate_features(df)

    def test_predict_cycles_valid(self):
        df = pd.DataFrame({
            "voltage_smooth": [3.50, 3.60, 3.30],
            "dv_dt": [0.34, 0.30, 0.40],
            "current_A": [0.14, 0.20, 0.05],
            "power_W": [0.50, 0.70, 0.20],
            "capacity_Ah": [-0.0002, -0.0010, 0.0005],
        })
        preds = predict_cycles(df)
        self.assertEqual(len(preds), 3)
        self.assertTrue(all(isinstance(p, (float, np.floating)) for p in preds))


class TestPostProcessing(unittest.TestCase):
    """Test post_processing.py functions."""

    def test_cycles_to_years(self):
        cycles = np.array([365, 730, 1095])
        years = convert_cycles_to_years(cycles)
        np.testing.assert_array_almost_equal(years, [1.0, 2.0, 3.0])

    def test_health_grade_boundaries(self):
        self.assertEqual(compute_health_grade(7.0), ("A", "Excellent"))
        self.assertEqual(compute_health_grade(5.0), ("B+", "Very Good"))
        self.assertEqual(compute_health_grade(3.5), ("B", "Good"))
        self.assertEqual(compute_health_grade(2.5), ("C", "Fair"))
        self.assertEqual(compute_health_grade(1.5), ("D", "Poor"))
        self.assertEqual(compute_health_grade(0.5), ("F", "Critical"))

    def test_risk_level_boundaries(self):
        self.assertEqual(compute_risk_level(5.0)[0], "Low")
        self.assertEqual(compute_risk_level(3.5)[0], "Medium")
        self.assertEqual(compute_risk_level(2.0)[0], "High")
        self.assertEqual(compute_risk_level(0.5)[0], "Critical")

    def test_soh_boundaries(self):
        self.assertGreaterEqual(compute_soh(7.0), 90.0)
        soh_mid = compute_soh(4.5)
        self.assertGreaterEqual(soh_mid, 70.0)
        self.assertLessEqual(soh_mid, 90.0)
        soh_low = compute_soh(2.0)
        self.assertGreaterEqual(soh_low, 40.0)
        self.assertLessEqual(soh_low, 70.0)
        soh_critical = compute_soh(0.5)
        self.assertLessEqual(soh_critical, 40.0)

    def test_confidence_deterministic(self):
        """Verify confidence returns the same value for the same input."""
        c1 = compute_confidence(100)
        c2 = compute_confidence(100)
        self.assertEqual(c1, c2)

    def test_confidence_no_random(self):
        """Run 100 times — all should be identical (no random jitter)."""
        results = {compute_confidence(50) for _ in range(100)}
        self.assertEqual(len(results), 1)

    def test_alerts_normal(self):
        summary = {"temp_max": 30, "mean_ttf": 5.0, "voltage_std": 0.01}
        alerts = generate_alerts(summary)
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]["severity"], "info")

    def test_alerts_high_temp(self):
        summary = {"temp_max": 50, "mean_ttf": 5.0, "voltage_std": 0.01}
        alerts = generate_alerts(summary)
        temp_alerts = [a for a in alerts if "Temperature" in a["title"]]
        self.assertGreater(len(temp_alerts), 0)
        self.assertEqual(temp_alerts[0]["severity"], "error")

    def test_alerts_low_ttf(self):
        summary = {"temp_max": 30, "mean_ttf": 1.5, "voltage_std": 0.01}
        alerts = generate_alerts(summary)
        ttf_alerts = [a for a in alerts if "Lifespan" in a["title"]]
        self.assertGreater(len(ttf_alerts), 0)


if __name__ == "__main__":
    unittest.main()
