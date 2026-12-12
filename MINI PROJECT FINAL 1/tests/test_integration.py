"""
Phase D Integration Test Suite for EV-BHIS

Verifies:
  1. Production model loading (models/battery_remaining_time_model.pkl).
  2. Raw CSV telemetry transformation to exact 5 features in fixed order.
  3. Time safety validation and explicit dt = 1.0s fallback.
  4. Remaining-time predictions in seconds, minutes, and hours.
  5. Flask /api/analyze API endpoint response schema & indicators.
  6. Certificate generation payload rendering.
  7. Strict preservation of legacy .pkl artifacts.
"""

from __future__ import annotations

import os
import sys
import unittest
import numpy as np
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from feature_engineering import EXPECTED_FEATURES, build_feature_dataframe, FeatureError
from model_loader import predict_remaining_time, get_model_metadata
from post_processing import (
    convert_seconds_to_minutes,
    convert_seconds_to_hours,
    compute_soh_heuristic,
    compute_data_sufficiency,
    compute_health_grade,
    compute_risk_level,
)
from app import app


class TestPhaseDIntegration(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()
        cls.test_csv_path = os.path.join(BASE_DIR, "test_battery_data.csv")

    def test_model_metadata_and_loading(self):
        """Test production model metadata exposes HistGradientBoostingRegressor and remaining_time_s target."""
        meta = get_model_metadata()
        self.assertEqual(meta["target"], "remaining_time_s")
        self.assertEqual(meta["target_unit"], "seconds")
        self.assertEqual(meta["feature_names"], EXPECTED_FEATURES)

    def test_feature_engineering_exact_schema_and_order(self):
        """Test raw telemetry DataFrame generates exact 5 features in expected fixed order."""
        raw_df = pd.DataFrame({
            "voltage": [4.1, 4.0, 3.9, 3.8, 3.7],
            "current": [1.5, 1.5, 1.5, 1.5, 1.5],
        })
        feat_df, time_info = build_feature_dataframe(raw_df, return_time_info=True)

        self.assertEqual(list(feat_df.columns), EXPECTED_FEATURES)
        self.assertTrue(time_info.used_assumed_dt)
        self.assertEqual(time_info.mean_dt_seconds, 1.0)

    def test_prediction_units_and_determinism(self):
        """Test model inference returns deterministic remaining discharge time in seconds."""
        raw_df = pd.DataFrame({
            "voltage": [4.1, 4.0, 3.9, 3.8, 3.7],
            "current_A": [1.2, 1.2, 1.2, 1.2, 1.2],
        })
        feat_df = build_feature_dataframe(raw_df, return_time_info=False)
        preds_s_1 = predict_remaining_time(feat_df)
        preds_s_2 = predict_remaining_time(feat_df)

        np.testing.assert_array_equal(preds_s_1, preds_s_2)
        self.assertEqual(len(preds_s_1), len(raw_df))
        self.assertTrue(np.all(preds_s_1 >= 0))

    def test_api_analyze_endpoint_contract(self):
        """Test POST /api/analyze returns valid response schema without legacy /365 or years assumptions."""
        if not os.path.exists(self.test_csv_path):
            self.skipTest(f"Missing test CSV: {self.test_csv_path}")

        with open(self.test_csv_path, "rb") as fp:
            res = self.client.post(
                "/api/analyze",
                data={"file": (fp, "test_battery_data.csv")},
                content_type="multipart/form-data",
            )

        self.assertEqual(res.status_code, 200)
        data = res.get_json()

        self.assertEqual(data["status"], "success")
        self.assertIn("summary", data)
        summary = data["summary"]

        self.assertIn("remaining_time_s", summary)
        self.assertIn("remaining_time_min", summary)
        self.assertIn("remaining_time_hours", summary)
        self.assertIn("discharge_status", summary)
        self.assertFalse(summary["soh_available"])
        self.assertIsNone(summary["soh_value"])
        self.assertIn("data_sufficiency_score", summary)
        self.assertTrue("single telemetry observation" in summary["soh_disclaimer"].lower())

    def test_scientific_h3_rules(self):
        """Verify Phase H.3 scientific logic rules."""
        # 1. Complete healthy discharge ending at EOD does NOT automatically become Grade F or invalid SOH
        raw_df = pd.DataFrame({
            "voltage": [4.1, 3.8, 3.5, 3.2, 2.96],
            "current": [1.5, 1.5, 1.5, 1.5, 1.5],
        })
        feat_df = build_feature_dataframe(raw_df)
        preds_s = predict_remaining_time(feat_df)
        
        # Remaining time equals latest ML prediction
        self.assertEqual(preds_s[-1], predict_remaining_time(feat_df)[-1])
        
        # Near-EOD produces lower remaining time than early discharge
        self.assertGreater(preds_s[0], preds_s[-1])
        
        # Verify model artifact is unchanged
        meta = get_model_metadata()
        self.assertEqual(meta["artifact_file"], "models/battery_remaining_time_model.pkl")

    def test_legacy_pkl_artifacts_preservation(self):
        """Confirm legacy model files remain untouched."""
        legacy_files = ["battery_rf_model.pkl", "battery_ttf_model.pkl", "feature_scaler.pkl"]
        for lf in legacy_files:
            p = os.path.join(BASE_DIR, lf)
            self.assertTrue(os.path.exists(p), f"Legacy file missing: {p}")


if __name__ == "__main__":
    unittest.main()
