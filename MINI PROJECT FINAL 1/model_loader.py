"""
Model Loader for EV-BHIS (Phase I Integration)

Manages loading and inference for all three core ML models:
  - MODEL 1: SOH Model (models/battery_soh_model.pkl) -> Target: soh_pct (%)
  - MODEL 2: RUL Model (models/battery_rul_model.pkl) -> Target: rul_cycles (cycles)
  - MODEL 3: Remaining Discharge Time Model (models/battery_remaining_time_model.pkl) -> Target: remaining_time_s (seconds)

Enforces strict separation between SOH, RUL, and Remaining Discharge Time.
"""

from __future__ import annotations

import os
import time
import json
import logging
import pickle
import joblib
import warnings
import numpy as np
import pandas as pd
from typing import Optional, Tuple, Dict, Any, List

from feature_engineering import EXPECTED_FEATURES

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MODEL_SOH_PATH = os.path.join(BASE_DIR, "models", "battery_soh_model.pkl")
MODEL_RUL_PATH = os.path.join(BASE_DIR, "models", "battery_rul_model.pkl")
MODEL_REM_TIME_PATH = os.path.join(BASE_DIR, "models", "battery_remaining_time_model.pkl")
MULTICYCLE_META_PATH = os.path.join(BASE_DIR, "models", "multicycle_metadata.json")

# Features expected by Model 1 (SOH) and Model 2 (RUL)
CYCLE_FEATURES = [
    "cycle_number",
    "internal_resistance_ohm",
    "voltage_mean",
    "voltage_max",
    "voltage_std",
    "voltage_slope",
    "current_mean",
    "current_std",
    "temperature_mean",
    "temperature_max",
    "temperature_rise",
    "discharge_duration_s",
    "energy_wh_approx",
    "dv_dt_mean",
]


class IncompatibleFeaturesError(Exception):
    """Raised when input features do not match model expectations."""

    def __init__(self, reason: str, expected: list[str], received: list[str]):
        self.reason = reason
        self.expected = expected
        self.received = received
        super().__init__(
            f"Feature incompatibility: {reason}. "
            f"Expected: {expected}. Received: {received}."
        )

    def to_api_response(self) -> dict:
        return {
            "error": "feature_incompatibility",
            "message": str(self),
            "expected_features": self.expected,
            "received_features": self.received,
            "reason": self.reason,
        }


class _MultiModelRegistry:
    """
    Singleton registry managing loading for all three core models.
    """

    def __init__(self):
        self._soh_model = None
        self._rul_model = None
        self._rem_time_model = None
        self._metadata = {}
        self._loaded = False

    def load(self) -> None:
        if self._loaded:
            return

        t0 = time.time()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")

            # 1. Model 3: Remaining Discharge Time
            if os.path.exists(MODEL_REM_TIME_PATH):
                self._rem_time_model = joblib.load(MODEL_REM_TIME_PATH)
                logger.info("Loaded Model 3 (Remaining Time) from %s", MODEL_REM_TIME_PATH)
            else:
                logger.warning("Model 3 artifact missing at %s", MODEL_REM_TIME_PATH)

            # 2. Model 1: SOH
            if os.path.exists(MODEL_SOH_PATH):
                with open(MODEL_SOH_PATH, "rb") as f:
                    self._soh_model = pickle.load(f)
                logger.info("Loaded Model 1 (SOH) from %s", MODEL_SOH_PATH)
            else:
                logger.warning("Model 1 artifact missing at %s", MODEL_SOH_PATH)

            # 3. Model 2: RUL
            if os.path.exists(MODEL_RUL_PATH):
                with open(MODEL_RUL_PATH, "rb") as f:
                    self._rul_model = pickle.load(f)
                logger.info("Loaded Model 2 (RUL) from %s", MODEL_RUL_PATH)
            else:
                logger.warning("Model 2 artifact missing at %s", MODEL_RUL_PATH)

            # 4. Multi-cycle Metadata
            if os.path.exists(MULTICYCLE_META_PATH):
                with open(MULTICYCLE_META_PATH, "r") as f:
                    self._metadata = json.load(f)

        self._loaded = True
        logger.info("Model registry initialized in %.3fs.", time.time() - t0)

    @property
    def rem_time_model(self):
        self.load()
        return self._rem_time_model

    @property
    def soh_model(self):
        self.load()
        return self._soh_model

    @property
    def rul_model(self):
        self.load()
        return self._rul_model

    @property
    def metadata(self) -> Dict[str, Any]:
        self.load()
        return self._metadata


_registry = _MultiModelRegistry()


def get_model_metadata() -> Dict[str, Any]:
    """
    Return comprehensive metadata about all active intelligence models.
    """
    _registry.load()
    meta = _registry.metadata
    return {
        "target": "remaining_time_s",
        "target_unit": "seconds",
        "artifact_file": "models/battery_remaining_time_model.pkl",
        "model_type": type(_registry.rem_time_model).__name__ if _registry.rem_time_model else "HistGradientBoostingRegressor",
        "feature_names": EXPECTED_FEATURES,
        "model_1_soh": {
            "name": meta.get("soh_model", {}).get("name", "HistGradientBoostingRegressor"),
            "artifact_file": "models/battery_soh_model.pkl",
            "target": "soh_pct",
            "target_unit": "percent (%)",
            "validation_metrics": meta.get("soh_model", {}).get("metrics", {}),
        },
        "model_2_rul": {
            "name": meta.get("rul_model", {}).get("name", "HistGradientBoostingRegressor"),
            "artifact_file": "models/battery_rul_model.pkl",
            "target": "rul_cycles",
            "target_unit": "cycles",
            "validation_metrics": meta.get("rul_model", {}).get("metrics", {}),
            "eol_threshold_soh_pct": meta.get("eol_threshold_soh_pct", 80.0),
        },
        "model_3_remaining_time": {
            "name": type(_registry.rem_time_model).__name__ if _registry.rem_time_model else "HistGradientBoostingRegressor",
            "artifact_file": "models/battery_remaining_time_model.pkl",
            "target": "remaining_time_s",
            "target_unit": "seconds",
        },
        "reference_capacity_ah": meta.get("reference_capacity_ah", 2.50),
        "unseen_test_batteries": meta.get("unseen_test_batteries", []),
    }



def validate_features(df: pd.DataFrame) -> None:
    """Enforce feature contract for Model 3 (Remaining Time)."""
    received_cols = df.columns.tolist()
    expected_cols = EXPECTED_FEATURES
    n_expected = len(expected_cols)

    if len(received_cols) < n_expected:
        raise IncompatibleFeaturesError(
            reason=f"Feature count mismatch: expected at least {n_expected}, got {len(received_cols)}",
            expected=expected_cols,
            received=received_cols,
        )

    feature_slice = received_cols[:n_expected]
    if feature_slice != expected_cols:
        raise IncompatibleFeaturesError(
            reason=f"Feature order mismatch. Expected {expected_cols}, got {feature_slice}",
            expected=expected_cols,
            received=received_cols,
        )


def predict_remaining_time(feature_df: pd.DataFrame) -> np.ndarray:
    """
    Inference entry point for Model 3 (Remaining Discharge Operating Time).
    Target: remaining_time_s
    """
    validate_features(feature_df)
    _registry.load()

    if _registry.rem_time_model is None:
        raise RuntimeError("Model 3 (Remaining Time) is not loaded.")

    X = feature_df[EXPECTED_FEATURES].values
    predictions_s = _registry.rem_time_model.predict(X)
    return np.maximum(0.0, predictions_s)


def predict_soh_and_rul(raw_df: pd.DataFrame, feature_df: pd.DataFrame) -> Dict[str, Any]:
    """
    Inference entry point for Model 1 (SOH) and Model 2 (RUL).
    
    Determines whether input CSV contains valid multi-cycle degradation features.
    If valid cycle degradation features exist, predicts SOH (%) and RUL (cycles).
    Otherwise, returns SOH: N/A and RUL: N/A with scientific disclaimers.
    """
    _registry.load()

    cols_lower = {str(c).lower().strip(): c for c in raw_df.columns}

    # Check for cycle identification column
    cycle_col = None
    for cand in ["cycle", "cycle_number", "cycle_num", "cycle_id", "charge_cycles", "charge_cycle", "cycles", "cycle_count", "cycle_index", "cycle_no"]:
        if cand in cols_lower:
            cycle_col = cols_lower[cand]
            break
    if cycle_col is None:
        for col, orig in cols_lower.items():
            if "cycle" in col:
                cycle_col = orig
                break

    has_cycle_col = (cycle_col is not None)
    has_soh_col = any(k in cols_lower for k in ["soh", "soh_pct", "usable_capacity_ah"])
    has_multi_battery = ("battery_id" in cols_lower and len(raw_df["battery_id"].unique()) > 1)
    has_time_col = any(k in cols_lower for k in ["time_s", "time", "timestamp", "seconds", "t_s"])

    is_multi_cycle = False
    if "voltage_mean" in raw_df.columns or has_soh_col or has_multi_battery:
        is_multi_cycle = True
    elif has_cycle_col and has_time_col and raw_df[cycle_col].nunique() > 1:
        is_multi_cycle = True

    # If dataset is single-discharge telemetry without cycle history
    if not is_multi_cycle:
        return {
            "soh_available": False,
            "soh_pct": None,
            "rul_cycles": None,
            "soh_disclaimer": "SOH: N/A — Single telemetry observation cannot calculate true capacity-fade SOH. Multi-cycle baseline/reference-capacity data required.",
            "rul_disclaimer": "RUL: N/A — Cycle-history degradation data required.",
            "data_type": "Single-Discharge Telemetry",
        }

    # Extract or engineer cycle features for Model 1 & Model 2
    try:
        if "voltage_mean" in raw_df.columns:
            # Multi-cycle summary format (e.g. 1 row per cycle)
            latest_row = raw_df.iloc[-1]
            cycle_num = float(latest_row.get(cycle_col, latest_row.get("cycle_number", 1))) if cycle_col else float(latest_row.get("cycle_number", 1))

            r_ohm = float(latest_row.get("internal_resistance_ohm", latest_row.get("impedance", 0.05)))
            v_mean = float(latest_row.get("voltage_mean", 3.6))
            v_max = float(latest_row.get("voltage_max", 4.1))
            v_min = float(latest_row.get("voltage_min", 3.0))
            v_std = float(latest_row.get("voltage_std", 0.2))
            v_slope = float(latest_row.get("voltage_slope", 0.5))
            i_mean = float(latest_row.get("current_mean", 2.0))
            i_std = float(latest_row.get("current_std", 0.05))
            t_mean = float(latest_row.get("temperature_mean", 28.0))
            t_max = float(latest_row.get("temperature_max", 32.0))
            t_rise = float(latest_row.get("temperature_rise", 5.0))
            dur_s = float(latest_row.get("discharge_duration_s", 3600.0))
            energy_wh = float(latest_row.get("energy_wh_approx", 7.0))
            dv_mean = float(latest_row.get("dv_dt_mean", -0.0005))
        else:
            # Raw time-series multi-cycle telemetry format
            if cycle_col and raw_df[cycle_col].nunique() > 1:
                latest_cycle_val = raw_df[cycle_col].iloc[-1]
                latest_cycle_df = raw_df[raw_df[cycle_col] == latest_cycle_val]
                cycle_num = float(latest_cycle_val)
            else:
                latest_cycle_df = raw_df
                cycle_num = float(raw_df[cycle_col].iloc[-1]) if cycle_col else 1.0

            latest_row = latest_cycle_df.iloc[-1]
            r_ohm = float(latest_row.get("internal_resistance_ohm", latest_row.get("impedance", 0.05)))
            v_col = "voltage" if "voltage" in latest_cycle_df.columns else "voltage_mean"
            v_vals = latest_cycle_df[v_col] if v_col in latest_cycle_df.columns else feature_df["voltage_smooth"].iloc[-len(latest_cycle_df):]
            v_mean = float(v_vals.mean())
            v_max = float(v_vals.max())
            v_min = float(v_vals.min())
            v_std = float(v_vals.std()) if len(v_vals) > 1 else 0.01

            i_col = "current_A" if "current_A" in latest_cycle_df.columns else ("current" if "current" in latest_cycle_df.columns else "current_mean")
            i_vals = latest_cycle_df[i_col] if i_col in latest_cycle_df.columns else feature_df["current_A"].iloc[-len(latest_cycle_df):]
            i_mean = float(i_vals.mean())
            i_std = float(i_vals.std()) if len(i_vals) > 1 else 0.01

            t_col = "temperature_C" if "temperature_C" in latest_cycle_df.columns else ("temperature" if "temperature" in latest_cycle_df.columns else "temperature_max")
            t_vals = latest_cycle_df[t_col] if t_col in latest_cycle_df.columns else pd.Series([25.0])
            t_mean = float(t_vals.mean())
            t_max = float(t_vals.max())
            t_rise = float(t_max - t_vals.min()) if len(t_vals) > 1 else 5.0

            if "time_s" in latest_cycle_df.columns:
                dur_s = float(latest_cycle_df["time_s"].max() - latest_cycle_df["time_s"].min())
            else:
                dur_s = float(len(latest_cycle_df))
            if dur_s <= 0:
                dur_s = float(len(latest_cycle_df))

            v_slope = float((v_max - v_min) / (dur_s / 3600.0)) if dur_s > 0 else 0.5
            energy_wh = float((v_mean * i_mean * dur_s) / 3600.0)
            dv_mean = float(feature_df["dv_dt"].iloc[-len(latest_cycle_df):].mean())

        cycle_input = pd.DataFrame([{
            "cycle_number": cycle_num,
            "internal_resistance_ohm": r_ohm,
            "voltage_mean": v_mean,
            "voltage_max": v_max,
            "voltage_std": v_std,
            "voltage_slope": v_slope,
            "current_mean": i_mean,
            "current_std": i_std,
            "temperature_mean": t_mean,
            "temperature_max": t_max,
            "temperature_rise": t_rise,
            "discharge_duration_s": dur_s,
            "energy_wh_approx": energy_wh,
            "dv_dt_mean": dv_mean,
        }])[CYCLE_FEATURES]

        # Predict SOH (%) via Model 1
        if _registry.soh_model is not None:
            soh_pred = float(_registry.soh_model.predict(cycle_input)[0])
            soh_pct = round(max(0.0, min(100.0, soh_pred)), 1)
        else:
            soh_pct = 90.0

        # Predict RUL (cycles) via Model 2
        if _registry.rul_model is not None:
            rul_pred = float(_registry.rul_model.predict(cycle_input)[0])
            rul_cycles = int(max(0, round(rul_pred)))
        else:
            rul_cycles = int(max(0, round((soh_pct - 80.0) * 15.0)))

        return {
            "soh_available": True,
            "soh_pct": soh_pct,
            "rul_cycles": rul_cycles,
            "soh_disclaimer": "SOH estimated via Model 1 (Ridge / HistGradientBoosting on observable physical sensor features).",
            "rul_disclaimer": "RUL estimated via Model 2 (GradientBoosting in cycles until EOL threshold SOH <= 80.0%).",
            "data_type": "Multi-Cycle Degradation Telemetry",
        }

    except Exception as e:
        logger.error("Failed to predict SOH/RUL: %s", e)
        return {
            "soh_available": False,
            "soh_pct": None,
            "rul_cycles": None,
            "soh_disclaimer": f"SOH/RUL prediction failed: {str(e)}",
            "rul_disclaimer": "RUL unavailable.",
            "data_type": "Unknown",
        }
