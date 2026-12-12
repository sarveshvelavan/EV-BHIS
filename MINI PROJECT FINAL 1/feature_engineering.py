"""
Feature Engineering & Schema Compatibility Layer for EV-BHIS (Phase D Integration)

Transforms raw telemetry CSV signals into the exact five causal features
expected by the production model (models/battery_remaining_time_model.pkl).

Required Feature Order:
  1. voltage_smooth : Causal Exponential Moving Average (EMA, alpha=0.20) of cell voltage [V]
  2. dv_dt          : Backward finite difference dV/dt [V/s]
  3. current_A      : Cell discharge current signal [A]
  4. power_W        : Instantaneous electrical power = voltage_smooth * current_A [W]
  5. capacity_Ah    : Causal accumulated Coulomb counting capacity [Ah]

TIME COLUMN SAFETY RULES:
  - If 'time_s' or timestamp column exists: Validated for monotonicity, actual dt calculated.
  - If neither exists (e.g. legacy test_battery_data.csv): Explicitly documents and applies an assumed 
    fixed sampling interval of dt = 1.0s. This assumption is explicitly reported in API responses.
"""

from __future__ import annotations

import logging
import numpy as np
import pandas as pd
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict, Any, Union

logger = logging.getLogger(__name__)

# Exact feature names expected by production model in fixed order
EXPECTED_FEATURES: List[str] = [
    "voltage_smooth",
    "dv_dt",
    "current_A",
    "power_W",
    "capacity_Ah",
]

EMA_ALPHA: float = 0.20


@dataclass
class TimeValidationInfo:
    """Stores metadata about time column validation and sampling interval assumptions."""
    has_time_column: bool
    time_column_used: Optional[str]
    is_monotonic: bool
    mean_dt_seconds: float
    used_assumed_dt: bool
    warning_message: Optional[str] = None


@dataclass
class ValidationResult:
    """Result of raw telemetry schema validation."""
    is_valid: bool
    missing_columns: List[str] = field(default_factory=list)
    time_info: Optional[TimeValidationInfo] = None
    error_message: Optional[str] = None


class FeatureError(Exception):
    """Raised when required raw telemetry columns are missing or unparseable."""

    def __init__(self, message: str, available_columns: List[str]):
        self.message = message
        self.available_columns = available_columns
        super().__init__(message)

    def to_api_response(self) -> Dict[str, Any]:
        return {
            "error": "raw_telemetry_incompatible",
            "message": self.message,
            "available_columns": self.available_columns,
            "required_raw_columns": ["voltage", "current (or current_A)"],
        }


def validate_time_safety(df: pd.DataFrame) -> Tuple[np.ndarray, TimeValidationInfo]:
    """
    Validate time column safety and return dt array alongside metadata.
    """
    cols_lower = {c.lower(): c for c in df.columns}
    
    time_col = None
    for cand in ["time_s", "time", "timestamp", "seconds", "t_s"]:
        if cand in cols_lower:
            time_col = cols_lower[cand]
            break

    if time_col is not None:
        raw_time = pd.to_numeric(df[time_col], errors="coerce")
        if raw_time.isna().any():
            raw_time = raw_time.fillna(method="ffill").fillna(0.0)
            
        # If timestamps are datetime objects, convert to elapsed seconds
        if pd.api.types.is_datetime64_any_dtype(df[time_col]):
            t_seconds = (df[time_col] - df[time_col].iloc[0]).dt.total_seconds().values
        else:
            t_seconds = raw_time.values

        is_mono = bool(np.all(np.diff(t_seconds) >= 0))
        if not is_mono:
            t_seconds = np.maximum.accumulate(t_seconds)

        dt = np.diff(t_seconds, prepend=t_seconds[0])
        dt = np.where(dt <= 0, 1.0, dt)
        mean_dt = float(np.mean(dt))

        time_info = TimeValidationInfo(
            has_time_column=True,
            time_column_used=time_col,
            is_monotonic=is_mono,
            mean_dt_seconds=round(mean_dt, 3),
            used_assumed_dt=False,
            warning_message=None if is_mono else f"Time column '{time_col}' was non-monotonic and was monotonically rectified.",
        )
        return dt, time_info
    else:
        # Fallback for legacy CSVs without time column (e.g. test_battery_data.csv)
        n_rows = len(df)
        dt = np.ones(n_rows, dtype=float)
        time_info = TimeValidationInfo(
            has_time_column=False,
            time_column_used=None,
            is_monotonic=True,
            mean_dt_seconds=1.0,
            used_assumed_dt=True,
            warning_message=(
                "No explicit 'time_s' or 'timestamp' column was found in the uploaded CSV. "
                "The pipeline explicitly applied a default sampling interval of dt = 1.0s."
            ),
        )
        return dt, time_info


def validate_raw_schema(df: pd.DataFrame) -> ValidationResult:
    """
    Check if DataFrame contains required raw signals ('voltage' and 'current'/'current_A').
    """
    available = [c.strip() for c in df.columns]
    available_lower = [c.lower().strip() for c in available]

    missing = []
    if "voltage" not in available_lower:
        missing.append("voltage")
    if "current" not in available_lower and "current_a" not in available_lower:
        missing.append("current_A")

    if missing:
        return ValidationResult(
            is_valid=False,
            missing_columns=missing,
            error_message=f"Uploaded CSV is missing required raw telemetry signal(s): {missing}. Available: {available}",
        )

    _, time_info = validate_time_safety(df)
    return ValidationResult(is_valid=True, time_info=time_info)


def build_feature_dataframe(
    df: pd.DataFrame, return_time_info: bool = False
) -> Union[pd.DataFrame, Tuple[pd.DataFrame, TimeValidationInfo]]:
    """
    Transform raw telemetry DataFrame into the exact 5 engineered features in fixed order.
    
    Args:
        df: Input DataFrame containing raw telemetry signals.
        return_time_info: If True, returns (feature_dataframe, time_validation_info).
                          If False (default), returns feature_dataframe directly.
    """
    validation = validate_raw_schema(df)
    if not validation.is_valid:
        raise FeatureError(validation.error_message, df.columns.tolist())

    time_info = validation.time_info
    dt, _ = validate_time_safety(df)

    # Normalize column names for voltage and current
    cols_map = {c.lower().strip(): c for c in df.columns}
    v_col = cols_map["voltage"]
    i_col = cols_map.get("current_a", cols_map.get("current"))

    voltage_raw = pd.to_numeric(df[v_col], errors="coerce").fillna(3.5).values
    current_raw = pd.to_numeric(df[i_col], errors="coerce").fillna(0.0).values

    # 1. voltage_smooth: Causal Exponential Moving Average (EMA, alpha=0.20)
    voltage_smooth = np.zeros_like(voltage_raw)
    voltage_smooth[0] = voltage_raw[0]
    for i in range(1, len(voltage_raw)):
        voltage_smooth[i] = EMA_ALPHA * voltage_raw[i] + (1.0 - EMA_ALPHA) * voltage_smooth[i - 1]

    # 2. dv_dt: Causal backward difference dV/dt [V/s]
    dv_dt = np.zeros_like(voltage_smooth)
    if len(voltage_smooth) > 1:
        dv_dt[1:] = (voltage_smooth[1:] - voltage_smooth[:-1]) / dt[1:]
        dv_dt[0] = dv_dt[1]

    # 3. current_A: Discharge current signal [A]
    current_A = current_raw

    # 4. power_W: Consistently defined as voltage_smooth * current_A [W]
    power_W = voltage_smooth * current_A

    # 5. capacity_Ah: Causal Coulomb counting accumulation up to time t
    cap_col = cols_map.get("capacity_ah")
    if cap_col and not df[cap_col].isna().any():
        capacity_Ah = pd.to_numeric(df[cap_col], errors="coerce").values
    else:
        capacity_Ah = np.cumsum(current_A * dt) / 3600.0

    # Build output feature dataframe with EXACT expected columns in FIXED ORDER
    feature_df = pd.DataFrame({
        "voltage_smooth": np.round(voltage_smooth, 5),
        "dv_dt": np.round(dv_dt, 6),
        "current_A": np.round(current_A, 4),
        "power_W": np.round(power_W, 5),
        "capacity_Ah": np.round(capacity_Ah, 6),
    })[EXPECTED_FEATURES]

    if return_time_info:
        return feature_df, time_info
    return feature_df


def engineer_features_for_battery(df: pd.DataFrame) -> pd.DataFrame:
    """Helper alias for battery group feature engineering."""
    return build_feature_dataframe(df, return_time_info=False)
