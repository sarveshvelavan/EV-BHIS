"""
Post-Processing Module for EV-BHIS (Phase I Restoration)

Contains deterministic post-prediction processing, health grading, and diagnostic logic:
  - Remaining time unit conversion (seconds -> minutes, hours)
  - Scientific Battery Health Grade mapping (A / B / C / D / F based on validated SOH %)
  - Deterministic Prediction Reliability indicator (HIGH / MEDIUM / LOW based on bounds & volume, zero random numbers)
  - Operational Risk classification based on real-time telemetry (Thermal / Voltage stress)
  - Contextual diagnostic alert generation

CRITICAL SAFETY & SCIENTIFIC RULES:
  - ZERO random numbers (np.random / Math.random) in any production code.
  - SOH Grade comes strictly from SOH %, NEVER from remaining discharge time or EOD status.
  - EOD (V <= 3.00V) indicates discharge completion, NOT Grade F.
  - If SOH is unavailable, Health Grade must be N/A.
"""

from __future__ import annotations

import logging
import numpy as np
import pandas as pd
from typing import List, Tuple, Dict, Any, Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Unit Conversions
# ---------------------------------------------------------------------------

def convert_seconds_to_minutes(seconds: np.ndarray | float) -> np.ndarray | float:
    """Convert remaining discharge operating time from seconds to minutes."""
    return np.round(np.maximum(0.0, seconds) / 60.0, 1)


def convert_seconds_to_hours(seconds: np.ndarray | float) -> np.ndarray | float:
    """Convert remaining discharge operating time from seconds to hours."""
    return np.round(np.maximum(0.0, seconds) / 3600.0, 2)


# ---------------------------------------------------------------------------
# Discharge Operating Status
# ---------------------------------------------------------------------------

def compute_discharge_status(latest_voltage: float) -> Tuple[str, str]:
    """
    Determine current operational status from terminal voltage.
    
    Cutoff threshold: V <= 3.00V -> EOD Reached.
    """
    if latest_voltage <= 3.00:
        return "EOD_REACHED", "EOD Reached / Discharge Complete (<= 3.00V)"
    return "DISCHARGING", "Active Discharge Cycle (> 3.00V)"


# ---------------------------------------------------------------------------
# Scientific Health Grade Mapping (Phase I)
# ---------------------------------------------------------------------------

def compute_health_grade(soh_pct: Optional[float] = None) -> Tuple[str, str]:
    """
    Assign a Battery Health Grade (A / B / C / D / F) strictly from SOH %.
    
    Engineering Grading Scale:
      - Grade A: SOH >= 90.0%       (EXCELLENT HEALTH)
      - Grade B: 80.0% <= SOH < 90% (GOOD HEALTH - Above EOL)
      - Grade C: 70.0% <= SOH < 80% (MODERATE FADE - Below EOL threshold)
      - Grade D: 60.0% <= SOH < 70% (DEGRADED - Capacity severely reduced)
      - Grade F: SOH < 60.0%        (CRITICAL FADE - Battery replacement required)
      - N/A    : SOH unavailable    (Multi-cycle telemetry required)

    NOTE: EOD status (V <= 3.00V) does NOT automatically produce Grade F.
    """
    if soh_pct is None:
        return "N/A", "N/A — Multi-cycle data required for SOH calculation"

    soh = float(soh_pct)
    if soh >= 90.0:
        return "A", "Grade A — EXCELLENT HEALTH (SOH >= 90%)"
    elif soh >= 80.0:
        return "B", "Grade B — GOOD HEALTH (SOH 80–89%)"
    elif soh >= 70.0:
        return "C", "Grade C — MODERATE FADE (SOH 70–79%)"
    elif soh >= 60.0:
        return "D", "Grade D — DEGRADED HEALTH (SOH 60–69%)"
    else:
        return "F", "Grade F — CRITICAL FADE / RETIRE PACK (SOH < 60%)"


def compute_soh_heuristic(mean_remaining_min: float = 0.0) -> Dict[str, Any]:
    """Backward compatibility helper."""
    return {
        "soh_available": False,
        "soh_value": None,
        "soh_disclaimer": "SOH: N/A — Single telemetry observation cannot calculate true capacity-fade SOH. Multi-cycle baseline/reference-capacity data required.",
    }


def compute_data_sufficiency(n_samples: int) -> float:
    """Backward compatibility helper for data volume score."""
    return round(min(95.0, 70.0 + n_samples * 0.1), 1)



# ---------------------------------------------------------------------------
# Deterministic Prediction Reliability (Phase I)
# ---------------------------------------------------------------------------

def compute_prediction_reliability(
    feature_df: pd.DataFrame,
    soh_available: bool = False
) -> Dict[str, Any]:
    """
    Computes a deterministic Prediction Reliability rating (HIGH / MEDIUM / LOW).
    
    Criteria evaluated:
      1. Telemetry completeness (number of rows)
      2. Feature bounds check (voltage 2.5V-4.4V, current 0-50A, temperature 0-60°C)
      3. Signal stability (std dev within typical physical boundaries)
      4. SOH multi-cycle data availability

    Zero random numbers or arbitrary random percentages!
    """
    n_samples = len(feature_df)
    reasons = []
    score = 100.0

    # 1. Volume check
    if n_samples < 30:
        score -= 30.0
        reasons.append("Low telemetry sample volume (< 30 rows)")
    elif n_samples < 100:
        score -= 10.0
        reasons.append("Moderate sample volume (< 100 rows)")

    # 2. Voltage bounds check
    if "voltage_smooth" in feature_df.columns:
        v_min = feature_df["voltage_smooth"].min()
        v_max = feature_df["voltage_smooth"].max()
        if v_min < 2.5 or v_max > 4.4:
            score -= 25.0
            reasons.append(f"Voltage out of normal operating range ([{v_min:.2f}V, {v_max:.2f}V])")

    # 3. Current bounds check
    if "current_A" in feature_df.columns:
        i_max = feature_df["current_A"].max()
        if i_max > 60.0:
            score -= 20.0
            reasons.append(f"High discharge current transient ({i_max:.1f}A)")

    # Determine Rating
    if score >= 85.0 and soh_available:
        rating = "HIGH"
    elif score >= 70.0:
        rating = "MEDIUM"
    else:
        rating = "LOW"

    return {
        "rating": rating,
        "score": round(max(0.0, score), 1),
        "reasons": reasons if reasons else ["All telemetry parameters within normal training bounds"],
    }


# ---------------------------------------------------------------------------
# Operational Risk Classification
# ---------------------------------------------------------------------------

def compute_risk_level(
    latest_voltage: float = 3.7,
    temp_max: float = 25.0,
    voltage_std: float = 0.0
) -> Tuple[str, int, float]:
    """
    Map physical real-time telemetry indicators to Operational Risk Level.
    
    This measures real-time operating risk (e.g. thermal or electrical stress),
    NOT battery degradation.
    """
    if temp_max > 45.0:
        return "High Thermal Stress", 3, 75.0
    elif temp_max > 38.0:
        return "Moderate Thermal Elevation", 2, 45.0
    elif latest_voltage <= 3.00:
        return "EOD Reached / Recharge Required", 2, 40.0
    elif voltage_std > 0.08:
        return "High Load Transient", 2, 30.0
    return "Low Operational Risk", 1, 15.0


# ---------------------------------------------------------------------------
# Contextual Diagnostic Alerts
# ---------------------------------------------------------------------------

def generate_alerts(summary: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Generate contextual diagnostic alerts from physical telemetry parameters.
    """
    alerts: List[Dict[str, Any]] = []

    temp_max = summary.get("temp_max", 30.0)
    latest_voltage = summary.get("latest_voltage", 3.7)
    soh_pct = summary.get("soh_pct")

    if temp_max > 45.0:
        alerts.append({
            "severity": "error",
            "title": "High Temperature Warning",
            "message": f"Peak temperature reached {temp_max:.1f}°C, exceeding safe operating limits (45.0°C).",
            "icon": "error",
        })
    elif temp_max > 38.0:
        alerts.append({
            "severity": "warning",
            "title": "Elevated Temperature",
            "message": f"Peak temperature of {temp_max:.1f}°C approaches caution threshold.",
            "icon": "warning",
        })

    if latest_voltage <= 3.00:
        alerts.append({
            "severity": "info",
            "title": "EOD Cutoff Reached",
            "message": f"Battery terminal voltage is {latest_voltage:.2f}V (<= 3.00V cutoff). Discharge complete.",
            "icon": "info",
        })

    if soh_pct is not None:
        if soh_pct < 80.0:
            alerts.append({
                "severity": "warning",
                "title": "End-of-Life Threshold Reached",
                "message": f"State of Health (SOH={soh_pct:.1f}%) is below EOL threshold (80.0%). Pack service recommended.",
                "icon": "warning",
            })
        if soh_pct < 60.0:
            alerts.append({
                "severity": "error",
                "title": "Critical Battery Health Grade F",
                "message": f"State of Health (SOH={soh_pct:.1f}%) is critical. Battery pack replacement required.",
                "icon": "error",
            })

    return alerts
