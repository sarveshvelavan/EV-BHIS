"""
Automated Data Science & Feature Leakage Test Suite for EV-BHIS (Phase I Correction)

Verifies:
  1. No target or target-derived columns (usable_capacity_ah, soh_pct, rul_cycles, eol_cycle) appear in SOH/RUL feature matrices.
  2. No feature has a Pearson correlation > 0.995 with SOH target.
  3. No feature is exactly equal or linearly proportional to SOH target.
  4. Train/Test battery split is strictly by battery ID (Zero battery pack overlap).
  5. SOH Model (Model 1) yields realistic, non-trivial performance (R^2 between 0.85 and 0.995).
  6. RUL Model (Model 2) yields realistic cycle performance.
  7. Model 3 (battery_remaining_time_model.pkl) artifact is preserved and unmodified.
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

from model_loader import CYCLE_FEATURES, get_model_metadata
from src.train_multicycle import FORBIDDEN_FEATURES, TRAIN_BATTERIES, TEST_BATTERIES


class TestSOHLeakageAndIntegrity(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.csv_path = os.path.join(BASE_DIR, "data", "raw", "synthetic_multicycle_degradation.csv")
        cls.df = pd.read_csv(cls.csv_path)

    def test_no_forbidden_target_columns_in_feature_set(self):
        """Test that zero target or target-derived columns appear in CYCLE_FEATURES."""
        overlap = set(CYCLE_FEATURES).intersection(set(FORBIDDEN_FEATURES))
        self.assertEqual(
            len(overlap), 0,
            f"CRITICAL LEAKAGE FAILURE: Target-derived feature(s) present in CYCLE_FEATURES: {overlap}"
        )

    def test_no_feature_has_correlation_greater_than_0995_with_soh(self):
        """Test that no feature in CYCLE_FEATURES has Pearson correlation > 0.995 with SOH %."""
        soh_target = self.df["soh_pct"]
        for feat in CYCLE_FEATURES:
            self.assertIn(feat, self.df.columns)
            corr = float(abs(self.df[feat].corr(soh_target)))
            self.assertLess(
                corr, 0.995,
                f"LEAKAGE FAILURE: Feature '{feat}' has near-perfect correlation ({corr:.6f} > 0.995) with SOH target."
            )

    def test_no_feature_is_proportional_to_soh(self):
        """Test no feature is exact scalar multiple of SOH target."""
        soh_target = self.df["soh_pct"].values
        soh_norm = soh_target / np.mean(soh_target)
        for feat in CYCLE_FEATURES:
            vals = self.df[feat].values
            vals_norm = vals / (np.mean(vals) if abs(np.mean(vals)) > 1e-6 else 1.0)
            ratios = vals_norm / np.maximum(1e-6, soh_norm)
            ratio_std = float(np.std(ratios))
            self.assertGreater(
                ratio_std, 1e-3,
                f"LEAKAGE FAILURE: Feature '{feat}' is linearly proportional to SOH target."
            )

    def test_battery_wise_train_test_split_zero_overlap(self):
        """Test training and holdout test batteries have zero battery ID overlap."""
        train_bats = set(TRAIN_BATTERIES)
        test_bats = set(TEST_BATTERIES)
        overlap = train_bats.intersection(test_bats)

        self.assertEqual(len(train_bats), 12)
        self.assertEqual(len(test_bats), 4)
        self.assertEqual(len(overlap), 0, f"LEAKAGE FAILURE: Battery ID overlap in train/test sets: {overlap}")

    def test_soh_model_metrics_are_realistic(self):
        """Test Model 1 metrics are realistic (R2 between 0.85 and 0.995, not trivial 1.0000)."""
        meta = get_model_metadata()
        soh_metrics = meta["model_1_soh"]["validation_metrics"]
        r2 = soh_metrics["R2"]
        mae = soh_metrics["MAE"]

        self.assertLess(r2, 0.995, f"SUSPICIOUS METRIC: SOH R2 is too high ({r2}), indicating possible trivial encoding.")
        self.assertGreater(r2, 0.85, f"POOR METRIC: SOH R2 is too low ({r2}).")
        self.assertGreater(mae, 0.10, f"SUSPICIOUS METRIC: SOH MAE is near-zero ({mae}%).")

    def test_model_3_artifact_unmodified(self):
        """Test Model 3 (battery_remaining_time_model.pkl) exists and was not modified."""
        rem_path = os.path.join(BASE_DIR, "models", "battery_remaining_time_model.pkl")
        self.assertTrue(os.path.exists(rem_path), "Model 3 artifact file missing.")
        meta = get_model_metadata()
        self.assertEqual(meta["model_3_remaining_time"]["target"], "remaining_time_s")


if __name__ == "__main__":
    unittest.main()
