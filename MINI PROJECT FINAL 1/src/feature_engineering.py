"""
Causal Feature Engineering Module for EV-BHIS (Phase B)

Computes exactly five engineered features in fixed order:
  1. voltage_smooth : Causal Exponential Moving Average (EMA) of cell voltage (V)
  2. dv_dt          : Causal backward time-derivative of smoothed voltage (V/s)
  3. current_A      : Cell discharge current signal (A)
  4. power_W        : Instantaneous electrical power = voltage_smooth * current_A (W)
  5. capacity_Ah    : Causal accumulated discharge capacity (Coulomb counting up to t) (Ah)

CRITICAL SAFETY & LEAKAGE RULES:
  - Strict causality: All features are computed backward-looking up to time t only.
  - Zero future lookahead: No future samples, centered rolling windows, or bidirectional filters.
  - Per-battery grouping: Calculations are strictly scoped per battery to prevent cross-battery leakage.
  - Fixed feature order: ["voltage_smooth", "dv_dt", "current_A", "power_W", "capacity_Ah"]
"""

from __future__ import annotations

import logging
import numpy as np
import pandas as pd
from typing import List

logger = logging.getLogger(__name__)

# Fixed Feature Order expected by all downstream models
EXPECTED_FEATURES: List[str] = [
    "voltage_smooth",
    "dv_dt",
    "current_A",
    "power_W",
    "capacity_Ah",
]

# Exponential Moving Average smoothing factor
EMA_ALPHA: float = 0.20


def engineer_features_for_battery(df_single_battery: pd.DataFrame) -> pd.DataFrame:
    """
    Compute causal features for a single battery time-series trajectory.
    Input df must contain: ['voltage', 'current_A', 'time_s'] (or 'capacity_Ah' if raw).
    """
    df = df_single_battery.copy()
    
    # Sort strictly by time_s to ensure chronological causality
    if "time_s" in df.columns:
        df = df.sort_values("time_s").reset_index(drop=True)
        dt = df["time_s"].diff().fillna(1.0)
        dt = np.where(dt <= 0, 1.0, dt)
    else:
        dt = np.ones(len(df))

    voltage_raw = df["voltage"].values
    current_raw = df["current_A"].values

    # 1. voltage_smooth: Causal Exponential Moving Average (EMA)
    # V_smooth[t] = alpha * V_raw[t] + (1 - alpha) * V_smooth[t-1]
    voltage_smooth = np.zeros_like(voltage_raw)
    voltage_smooth[0] = voltage_raw[0]
    for i in range(1, len(voltage_raw)):
        voltage_smooth[i] = EMA_ALPHA * voltage_raw[i] + (1.0 - EMA_ALPHA) * voltage_smooth[i - 1]

    # 2. dv_dt: Causal backward finite difference dV/dt [V/s]
    # (V_smooth[t] - V_smooth[t-1]) / dt[t]
    dv_dt = np.zeros_like(voltage_smooth)
    if len(voltage_smooth) > 1:
        dv_dt[1:] = (voltage_smooth[1:] - voltage_smooth[:-1]) / dt[1:]
        dv_dt[0] = dv_dt[1]

    # 3. current_A: Discharge current in Amperes
    current_A = current_raw

    # 4. power_W: Consistently defined as voltage_smooth * current_A [W]
    power_W = voltage_smooth * current_A

    # 5. capacity_Ah: Causal Coulomb counting accumulation up to time t
    # Q(t) = sum_{tau=0}^t (I[tau] * dt[tau]) / 3600.0
    if "capacity_Ah" in df.columns and not df["capacity_Ah"].isnull().any() and df["capacity_Ah"].iloc[-1] > 0:
        capacity_Ah = df["capacity_Ah"].values
    else:
        capacity_Ah = np.cumsum(current_A * dt) / 3600.0

    # Build output dataframe with required columns
    result_df = pd.DataFrame({
        "voltage_smooth": np.round(voltage_smooth, 5),
        "dv_dt": np.round(dv_dt, 6),
        "current_A": np.round(current_A, 4),
        "power_W": np.round(power_W, 5),
        "capacity_Ah": np.round(capacity_Ah, 6),
    })

    # Preserve metadata columns if present
    for col in ["battery_id", "cycle", "time_s", "remaining_time_s"]:
        if col in df.columns:
            result_df[col] = df[col].values

    return result_df


def build_feature_dataframe(df_raw: pd.DataFrame) -> pd.DataFrame:
    """
    Main entry point for causal feature engineering across one or multiple batteries.
    Returns DataFrame containing engineered features in exact EXPECTED_FEATURES order.
    """
    req_cols = ["voltage", "current_A"]
    missing = [c for c in req_cols if c not in df_raw.columns]
    if missing:
        raise ValueError(f"Missing required raw telemetry columns: {missing}. Available: {df_raw.columns.tolist()}")

    if "battery_id" in df_raw.columns:
        processed_groups = []
        for b_id, group in df_raw.groupby("battery_id", sort=False):
            b_feat = engineer_features_for_battery(group)
            processed_groups.append(b_feat)
        full_feat = pd.concat(processed_groups, ignore_index=True)
    else:
        full_feat = engineer_features_for_battery(df_raw)

    # Reorder columns to ensure EXPECTED_FEATURES are first
    cols_final = EXPECTED_FEATURES + [c for c in full_feat.columns if c not in EXPECTED_FEATURES]
    return full_feat[cols_final]


if __name__ == "__main__":
    import os
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    raw_csv = os.path.join(base_dir, "data", "raw", "synthetic_battery_telemetry.csv")
    if os.path.exists(raw_csv):
        raw_df = pd.read_csv(raw_csv)
        feat_df = build_feature_dataframe(raw_df)
        out_proc = os.path.join(base_dir, "data", "processed", "processed_synthetic_features.csv")
        os.makedirs(os.path.dirname(out_proc), exist_ok=True)
        feat_df.to_csv(out_proc, index=False)
        print(f"Processed feature dataframe created: shape {feat_df.shape} -> {out_proc}")
        print("Feature summary:")
        print(feat_df[EXPECTED_FEATURES].describe().T[["mean", "std", "min", "max"]])
