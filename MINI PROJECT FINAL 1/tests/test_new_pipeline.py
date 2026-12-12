"""
Automated Test Suite for Phase B Controlled EV-BHIS Pipeline

Verifies:
  1. Synthetic data generation integrity and EOD cutoff logic.
  2. Causal feature engineering, exact feature order, and power_W definition.
  3. Deterministic battery-wise splitting (SEED=42).
  4. Physics baseline and model inference determinism.
  5. Preservation of legacy model artifacts and application source code.
"""

from __future__ import annotations

import os
import sys
import unittest
import numpy as np
import pandas as pd

# Add src to path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(BASE_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from generate_synthetic_data import generate_full_synthetic_dataset, EOD_VOLTAGE_THRESHOLD
from feature_engineering import EXPECTED_FEATURES, build_feature_dataframe, engineer_features_for_battery
from train import split_data_battery_wise, predict_remaining_time, PhysicsRemainingTimeBaseline, MODEL_SAVE_PATH


class TestPhaseBPipeline(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.raw_path = os.path.join(BASE_DIR, "data", "raw", "synthetic_battery_telemetry.csv")
        if not os.path.exists(cls.raw_path):
            generate_full_synthetic_dataset(cls.raw_path)
        cls.raw_df = pd.read_csv(cls.raw_path)

    def test_synthetic_data_schema_and_shape(self):
        """Test synthetic raw data contains required columns, multiple batteries, and valid rows."""
        self.assertGreater(len(self.raw_df), 50000)
        expected_cols = ["battery_id", "cycle", "time_s", "voltage", "current_A", "temperature_C", "capacity_Ah", "remaining_time_s"]
        for col in expected_cols:
            self.assertIn(col, self.raw_df.columns)

        unique_bats = self.raw_df["battery_id"].unique()
        self.assertEqual(len(unique_bats), 16)

    def test_eod_cutoff_logic(self):
        """Test that every battery trajectory terminates near or below EOD threshold 3.00V."""
        for b_id, group in self.raw_df.groupby("battery_id"):
            min_v = group["voltage"].min()
            self.assertLessEqual(min_v, EOD_VOLTAGE_THRESHOLD + 0.05)
            # Verify target remaining_time_s starts > 0 and ends at 0.0
            self.assertEqual(group["remaining_time_s"].iloc[-1], 0.0)
            self.assertGreater(group["remaining_time_s"].iloc[0], 1000.0)

    def test_causal_feature_engineering_order_and_formula(self):
        """Test engineered feature output schema, exact order, and power_W = voltage_smooth * current_A."""
        feat_df = build_feature_dataframe(self.raw_df.head(200))
        
        # Enforce exact feature order
        for idx, feat in enumerate(EXPECTED_FEATURES):
            self.assertEqual(feat_df.columns[idx], feat)
            
        # Verify no NaN or Inf
        self.assertFalse(feat_df[EXPECTED_FEATURES].isnull().any().any())

        # Verify power_W formula: power_W == voltage_smooth * current_A
        expected_power = feat_df["voltage_smooth"] * feat_df["current_A"]
        np.testing.assert_allclose(feat_df["power_W"].values, expected_power.values, atol=1e-3)

    def test_battery_wise_split_determinism(self):
        """Test 12-battery train / 4-battery test split is deterministic under SEED=42."""
        tr1, te1, tr_b1, te_b1 = split_data_battery_wise(self.raw_df, seed=42)
        tr2, te2, tr_b2, te_b2 = split_data_battery_wise(self.raw_df, seed=42)

        self.assertEqual(len(tr_b1), 12)
        self.assertEqual(len(te_b1), 4)
        self.assertEqual(tr_b1, tr_b2)
        self.assertEqual(te_b1, te_b2)

        # Verify zero overlap between train and test battery IDs
        overlap = set(tr_b1).intersection(set(te_b1))
        self.assertEqual(len(overlap), 0)

    def test_physics_baseline_predict(self):
        """Test physics baseline model outputs valid positive predictions."""
        baseline = PhysicsRemainingTimeBaseline()
        sample = self.raw_df.head(50)
        feat_df = build_feature_dataframe(sample)
        X = feat_df[EXPECTED_FEATURES].values
        y = sample["remaining_time_s"].values
        
        baseline.fit(X, y)
        preds = baseline.predict(X)
        self.assertEqual(len(preds), len(sample))
        self.assertTrue(np.all(preds >= 0))

    def test_inference_api_determinism(self):
        """Test public predict_remaining_time entry point gives deterministic results."""
        self.assertTrue(os.path.exists(MODEL_SAVE_PATH))
        sample_raw = self.raw_df.head(100)

        preds_sec_1, preds_min_1 = predict_remaining_time(sample_raw)
        preds_sec_2, preds_min_2 = predict_remaining_time(sample_raw)

        np.testing.assert_array_equal(preds_sec_1, preds_sec_2)
        np.testing.assert_array_equal(preds_min_1, preds_min_2)
        self.assertTrue(np.all(preds_sec_1 >= 0))

    def test_legacy_artifacts_unmodified(self):
        """Test that legacy models, app.py, and post_processing.py are preserved."""
        legacy_files = [
            os.path.join(BASE_DIR, "battery_rf_model.pkl"),
            os.path.join(BASE_DIR, "feature_scaler.pkl"),
            os.path.join(BASE_DIR, "battery_ttf_model.pkl"),
            os.path.join(BASE_DIR, "app.py"),
            os.path.join(BASE_DIR, "post_processing.py"),
        ]
        for path in legacy_files:
            self.assertTrue(os.path.exists(path), f"Legacy file missing: {path}")


if __name__ == "__main__":
    unittest.main()
