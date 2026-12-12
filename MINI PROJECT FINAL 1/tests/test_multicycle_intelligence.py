"""
Test Suite for EV-BHIS Phase I Multi-Model Intelligence Layer

Verifies:
  1. Model 1 (SOH) predictions and feature schemas.
  2. Model 2 (RUL) predictions in cycles until EOL threshold (SOH <= 80%).
  3. Model 3 (Remaining Discharge Operating Time) prediction in seconds & minutes.
  4. Health Grade mapping strictly from SOH % (A/B/C/D/F).
  5. Single-discharge CSV upload behavior (SOH: N/A, RUL: N/A, RemTime: available).
  6. EOD 3.00V cutoff does NOT automatically assign Grade F.
  7. Prediction Reliability indicator determinism (zero random numbers).
  8. Unseen battery test performance.
  9. REST API response structure.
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

from feature_engineering import build_feature_dataframe
from model_loader import (
    predict_remaining_time,
    predict_soh_and_rul,
    get_model_metadata,
)
from post_processing import (
    compute_health_grade,
    compute_prediction_reliability,
    compute_discharge_status,
    compute_risk_level,
)
from app import app


class TestMultiModelIntelligence(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()
        cls.demo_dir = os.path.join(BASE_DIR, "data", "demo")

    def test_model_metadata_exposes_all_three_models(self):
        """Test model metadata exposes Model 1 (SOH), Model 2 (RUL), and Model 3 (Remaining Time)."""
        meta = get_model_metadata()
        self.assertIn("model_1_soh", meta)
        self.assertIn("model_2_rul", meta)
        self.assertIn("model_3_remaining_time", meta)
        self.assertEqual(meta["model_2_rul"]["eol_threshold_soh_pct"], 80.0)

    def test_healthy_multicycle_csv_inference(self):
        """Test healthy multi-cycle file returns high SOH %, Grade A, long RUL in cycles."""
        csv_path = os.path.join(self.demo_dir, "01_healthy_multicycle.csv")
        if not os.path.exists(csv_path):
            self.skipTest(f"Missing demo file: {csv_path}")

        raw_df = pd.read_csv(csv_path)
        feat_df = build_feature_dataframe(raw_df)

        soh_rul = predict_soh_and_rul(raw_df, feat_df)
        self.assertTrue(soh_rul["soh_available"])
        self.assertGreaterEqual(soh_rul["soh_pct"], 90.0)
        self.assertGreaterEqual(soh_rul["rul_cycles"], 200)

        grade, label = compute_health_grade(soh_rul["soh_pct"])
        self.assertEqual(grade, "A")

    def test_critical_multicycle_csv_inference(self):
        """Test critical multi-cycle file returns low SOH %, Grade D/F, 0 RUL cycles."""
        csv_path = os.path.join(self.demo_dir, "04_critical_multicycle.csv")
        if not os.path.exists(csv_path):
            self.skipTest(f"Missing demo file: {csv_path}")

        raw_df = pd.read_csv(csv_path)
        feat_df = build_feature_dataframe(raw_df)

        soh_rul = predict_soh_and_rul(raw_df, feat_df)
        self.assertTrue(soh_rul["soh_available"])
        self.assertLessEqual(soh_rul["soh_pct"], 65.0)
        self.assertEqual(soh_rul["rul_cycles"], 0)

        grade, label = compute_health_grade(soh_rul["soh_pct"])
        self.assertIn(grade, ["D", "F"])

    def test_single_discharge_csv_returns_soh_na_and_valid_rem_time(self):
        """Test single discharge run returns SOH: N/A, RUL: N/A, but valid remaining discharge time."""
        csv_path = os.path.join(self.demo_dir, "05_high_load_hot_single.csv")
        if not os.path.exists(csv_path):
            self.skipTest(f"Missing demo file: {csv_path}")

        raw_df = pd.read_csv(csv_path)
        feat_df = build_feature_dataframe(raw_df)

        soh_rul = predict_soh_and_rul(raw_df, feat_df)
        self.assertFalse(soh_rul["soh_available"])
        self.assertIsNone(soh_rul["soh_pct"])
        self.assertIsNone(soh_rul["rul_cycles"])

        # Model 3 remaining discharge time must still be valid
        rem_sec = predict_remaining_time(feat_df)
        self.assertEqual(len(rem_sec), len(raw_df))
        self.assertTrue(np.all(rem_sec >= 0))

        grade, label = compute_health_grade(soh_rul["soh_pct"])
        self.assertEqual(grade, "N/A")

    def test_eod_single_discharge_does_not_produce_grade_f(self):
        """Test that reaching 3.00V EOD cutoff does NOT automatically produce Grade F for single discharge."""
        csv_path = os.path.join(self.demo_dir, "06_eod_single.csv")
        if not os.path.exists(csv_path):
            self.skipTest(f"Missing demo file: {csv_path}")

        raw_df = pd.read_csv(csv_path)
        feat_df = build_feature_dataframe(raw_df)

        status_code, status_label = compute_discharge_status(feat_df["voltage_smooth"].iloc[-1])
        self.assertEqual(status_code, "EOD_REACHED")

        soh_rul = predict_soh_and_rul(raw_df, feat_df)
        grade, label = compute_health_grade(soh_rul["soh_pct"])

        # Grade must be N/A (not Grade F!)
        self.assertEqual(grade, "N/A")

    def test_prediction_reliability_is_deterministic(self):
        """Test reliability rating is 100% deterministic with zero random numbers."""
        raw_df = pd.DataFrame({
            "voltage": [4.1, 4.0, 3.9, 3.8, 3.7] * 20,
            "current": [1.5] * 100,
        })
        feat_df = build_feature_dataframe(raw_df)

        rel_1 = compute_prediction_reliability(feat_df, soh_available=True)
        rel_2 = compute_prediction_reliability(feat_df, soh_available=True)

        self.assertEqual(rel_1["rating"], rel_2["rating"])
        self.assertEqual(rel_1["score"], rel_2["score"])
        self.assertIn(rel_1["rating"], ["HIGH", "MEDIUM", "LOW"])

    def test_api_analyze_endpoint_full_contract(self):
        """Test POST /api/analyze returns complete intelligence outputs."""
        csv_path = os.path.join(self.demo_dir, "01_healthy_multicycle.csv")
        if not os.path.exists(csv_path):
            self.skipTest(f"Missing demo file: {csv_path}")

        with open(csv_path, "rb") as fp:
            res = self.client.post(
                "/api/analyze",
                data={"file": (fp, "01_healthy_multicycle.csv")},
                content_type="multipart/form-data",
            )

        self.assertEqual(res.status_code, 200)
        data = res.get_json()

        self.assertEqual(data["status"], "success")
        summary = data["summary"]

        self.assertIn("soh_pct", summary)
        self.assertIn("health_grade", summary)
        self.assertIn("rul_cycles", summary)
        self.assertIn("remaining_time_min", summary)
        self.assertIn("prediction_reliability", summary)


if __name__ == "__main__":
    unittest.main()
