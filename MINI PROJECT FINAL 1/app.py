"""
EV Battery Health & Intelligence System (EV-BHIS) — REST API Backend (Phase I Integration)

REST API Endpoints:
  - GET  /                     — Health check & status of all 3 active intelligence models
  - POST /api/analyze          — Accept CSV upload, run feature engineering,
                                 predict SOH (%) [Model 1], RUL (cycles) [Model 2],
                                 Remaining Discharge Time (minutes) [Model 3],
                                 and return structured JSON dashboard summary.
  - POST /api/generate_certificate — Render docx/PDF Battery Health Inspection Certificate.

CORE INTELLIGENCE OUTPUTS:
  1. State of Health (SOH %) — Model 1
  2. Health Grade (A/B/C/D/F) — Derived strictly from SOH %
  3. Remaining Useful Life (RUL in cycles) — Model 2 (EOL threshold SOH <= 80%)
  4. Estimated Remaining Discharge Operating Time (minutes) — Model 3
  5. Prediction Reliability (HIGH / MEDIUM / LOW) — Deterministic, 0 randoms
"""

from __future__ import annotations

import os
import sys
import uuid
import time
import logging
import datetime
import tempfile
import numpy as np
import pandas as pd
from typing import Dict, Any, Tuple, Optional

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS

from docxtpl import DocxTemplate
from docx2pdf import convert

from feature_engineering import (
    EXPECTED_FEATURES,
    build_feature_dataframe,
    FeatureError,
    TimeValidationInfo,
)
from model_loader import (
    get_model_metadata,
    predict_remaining_time,
    predict_soh_and_rul,
    IncompatibleFeaturesError,
)
from post_processing import (
    convert_seconds_to_minutes,
    convert_seconds_to_hours,
    compute_discharge_status,
    compute_health_grade,
    compute_prediction_reliability,
    compute_risk_level,
    generate_alerts,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
CORS(app)

# Load metadata on startup
try:
    model_meta = get_model_metadata()
    logger.info("Intelligence layer initialized with 3 models:")
    logger.info("  Model 1 (SOH): %s", model_meta["model_1_soh"]["name"])
    logger.info("  Model 2 (RUL): %s", model_meta["model_2_rul"]["name"])
    logger.info("  Model 3 (Remaining Time): %s", model_meta["model_3_remaining_time"]["name"])
except Exception as e:
    logger.error("Failed to load model metadata at startup: %s", e)
    model_meta = {}


def _build_chart_data(df: pd.DataFrame, predictions_min: np.ndarray) -> Dict[str, Any]:
    """Extract chart data and summary statistics from raw CSV columns."""
    cols_lower = {str(c).lower().strip(): c for c in df.columns}
    
    v_col = cols_map_get(cols_lower, ["voltage", "volts", "v"])
    i_col = cols_map_get(cols_lower, ["current_a", "current", "amps", "i"])
    t_col = cols_map_get(cols_lower, ["temperature_c", "temperature", "temp", "t"])

    n_rows = len(df)
    step = max(1, n_rows // 50)

    voltage_series = df[v_col].dropna().values[::step] if v_col else []
    current_series = df[i_col].dropna().values[::step] if i_col else []
    temp_series = df[t_col].dropna().values[::step] if t_col else []
    rem_time_series = predictions_min[::step]

    charts = {
        "remaining_time_min": [round(float(p), 2) for p in rem_time_series],
        "voltage": [round(float(v), 3) for v in voltage_series],
        "current": [round(float(i), 3) for i in current_series],
        "temperature": [round(float(t), 2) for t in temp_series],
    }

    stats = {}
    if v_col:
        v_vals = df[v_col].dropna()
        stats["voltage"] = {
            "mean": round(float(v_vals.mean()), 3),
            "std": round(float(v_vals.std()), 4) if len(v_vals) > 1 else 0.0,
            "min": round(float(v_vals.min()), 3),
            "max": round(float(v_vals.max()), 3),
        }
    if i_col:
        i_vals = df[i_col].dropna()
        stats["current"] = {
            "mean": round(float(i_vals.mean()), 3),
            "min": round(float(i_vals.min()), 3),
            "max": round(float(i_vals.max()), 3),
        }
    if t_col:
        t_vals = df[t_col].dropna()
        stats["temperature"] = {
            "mean": round(float(t_vals.mean()), 2),
            "max": round(float(t_vals.max()), 2),
        }

    return {"charts": charts, "column_stats": stats}


def cols_map_get(cols_lower: Dict[str, str], candidates: list[str]) -> Optional[str]:
    for cand in candidates:
        if cand in cols_lower:
            return cols_lower[cand]
    return None


@app.route("/", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "service": "EV-BHIS Multi-Model Intelligence Engine",
        "models": model_meta,
    })


@app.route("/api/analyze", methods=["POST"])
def analyze():
    """
    Primary API Endpoint for EV-BHIS Battery Intelligence Analysis.
    """
    t_start = time.time()

    if "file" not in request.files:
        return jsonify({"error": "No file uploaded. Please upload a telemetry CSV file."}), 400

    file = request.files["file"]
    if not file.filename or not file.filename.endswith(".csv"):
        return jsonify({"error": "Invalid file type. File must be a .csv file."}), 400

    try:
        raw_df = pd.read_csv(file.stream)
        logger.info("CSV uploaded: '%s', rows=%d, cols=%s", file.filename, len(raw_df), raw_df.columns.tolist())
    except Exception as e:
        logger.error("Failed to parse CSV '%s': %s", file.filename, e)
        return jsonify({"error": f"Failed to parse CSV file: {str(e)}"}), 400

    if len(raw_df) == 0:
        return jsonify({"error": "Uploaded CSV file is empty."}), 400

    # 1. Detect cycle column & current discharge cycle if raw time-series multi-cycle
    cols_lower = {str(c).lower().strip(): c for c in raw_df.columns}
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

    is_raw_multicycle = (
        "voltage_mean" not in raw_df.columns
        and cycle_col is not None
        and raw_df[cycle_col].nunique() > 1
    )

    if is_raw_multicycle:
        latest_cycle_val = raw_df[cycle_col].iloc[-1]
        eval_df = raw_df[raw_df[cycle_col] == latest_cycle_val].copy()
    else:
        eval_df = raw_df

    # 2. Feature Engineering on current discharge segment (eval_df)
    try:
        feature_df, time_info = build_feature_dataframe(eval_df, return_time_info=True)
    except FeatureError as fe:
        return jsonify(fe.to_api_response()), 400
    except Exception as e:
        logger.error("Feature engineering failed: %s", e, exc_info=True)
        return jsonify({"error": f"Feature engineering failed: {str(e)}"}), 400

    # 3. Model 3: Estimated Remaining Discharge Time (seconds & minutes)
    try:
        pred_seconds = predict_remaining_time(feature_df)
    except IncompatibleFeaturesError as ife:
        return jsonify(ife.to_api_response()), 400
    except Exception as e:
        logger.error("Model 3 inference failed: %s", e, exc_info=True)
        return jsonify({"error": f"Remaining-time inference failed: {str(e)}"}), 500

    pred_minutes = convert_seconds_to_minutes(pred_seconds)
    pred_hours = convert_seconds_to_hours(pred_seconds)

    latest_rem_sec = float(pred_seconds[-1])
    latest_rem_min = float(pred_minutes[-1])
    latest_rem_hours = float(pred_hours[-1])

    # 4. Model 1 (SOH) and Model 2 (RUL) Inference
    soh_rul_results = predict_soh_and_rul(raw_df, feature_df)
    soh_available = soh_rul_results["soh_available"]
    soh_pct = soh_rul_results["soh_pct"]
    rul_cycles = soh_rul_results["rul_cycles"]

    # 5. SOH Health Grade Mapping
    health_grade, health_label = compute_health_grade(soh_pct)

    # 6. Operational Status, Risk, and Reliability
    latest_v = float(feature_df["voltage_smooth"].iloc[-1])
    chart_info = _build_chart_data(eval_df, pred_minutes)
    temp_max = float(chart_info["column_stats"].get("temperature", {}).get("max", 30.0))
    voltage_std = float(chart_info["column_stats"].get("voltage", {}).get("std", 0.0))

    discharge_code, discharge_label = compute_discharge_status(latest_v)
    risk_label, risk_level, risk_pct = compute_risk_level(latest_v, temp_max, voltage_std)
    reliability = compute_prediction_reliability(feature_df, soh_available=soh_available)

    # 6. Diagnostic Alerts
    summary_for_alerts = {
        "temp_max": temp_max,
        "latest_voltage": latest_v,
        "soh_pct": soh_pct,
    }
    alerts = generate_alerts(summary_for_alerts)

    pipeline_ms = round((time.time() - t_start) * 1000, 1)

    response_payload = {
        "status": "success",
        "file_name": file.filename,
        "n_samples_predicted": len(feature_df),
        "pipeline_execution_ms": pipeline_ms,
        "model_info": model_meta,
        "summary": {
            # Primary Core Intelligence Outputs
            "soh_pct": soh_pct,
            "soh_value": soh_pct,
            "soh_available": soh_available,
            "health_grade": health_grade,
            "health_label": health_label,
            "rul_cycles": rul_cycles,
            "remaining_time_min": round(latest_rem_min, 1),
            "remaining_time_s": round(latest_rem_sec, 1),
            "remaining_time_hours": round(latest_rem_hours, 2),
            "prediction_reliability": reliability["rating"],
            "reliability_details": reliability,
            
            # Operational & Diagnostic Indicators
            "discharge_status": discharge_code,
            "discharge_status_label": discharge_label,
            "risk_label": risk_label,
            "risk_level": risk_level,
            "risk_pct": risk_pct,
            
            # Disclaimers
            "soh_disclaimer": soh_rul_results["soh_disclaimer"],
            "rul_disclaimer": soh_rul_results["rul_disclaimer"],
            
            # Legacy Compatibility Aliases
            "confidence": reliability["score"],
            "data_sufficiency_score": reliability["score"],
            "mean_ttf": round(latest_rem_min, 1),
            "min_remaining_min": round(float(np.min(pred_minutes)), 1),
            "max_remaining_min": round(float(np.max(pred_minutes)), 1),
        },
        "engineered_features_summary": {
            "voltage_smooth_mean": round(float(feature_df["voltage_smooth"].mean()), 3),
            "dv_dt_mean": round(float(feature_df["dv_dt"].mean()), 6),
            "current_A_mean": round(float(feature_df["current_A"].mean()), 3),
            "power_W_mean": round(float(feature_df["power_W"].mean()), 3),
            "capacity_Ah_max": round(float(feature_df["capacity_Ah"].max()), 4),
        },
        "alerts": alerts,
        "charts": chart_info["charts"],
        "column_stats": chart_info["column_stats"],
        "predictions_sample_min": [round(float(p), 2) for p in pred_minutes[:100]],
    }

    logger.info(
        "Analysis complete for '%s' in %.1fms: SOH=%s, Grade=%s, RUL=%s cycles, RemTime=%.1fmin, Reliability=%s",
        file.filename, pipeline_ms, f"{soh_pct}%" if soh_pct is not None else "N/A",
        health_grade, f"{rul_cycles}" if rul_cycles is not None else "N/A",
        latest_rem_min, reliability["rating"]
    )
    return jsonify(response_payload), 200


@app.route("/api/generate_certificate", methods=["POST"])
def generate_certificate():
    """
    Render docx/PDF Battery Health Inspection Certificate with complete intelligence outputs.
    """
    try:
        data = request.get_json(force=True) or {}
        
        cert_no = f"CERT-{datetime.datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:4].upper()}"
        date_str = datetime.datetime.now().strftime("%B %d, %Y")
        test_ref_id = f"REF-{str(uuid.uuid4())[:8].upper()}"

        rem_min = data.get("remaining_time_min") or data.get("meanTtf") or 0.0
        soh_pct = data.get("soh_pct")
        soh_str = f"{soh_pct:.1f}%" if soh_pct is not None else "N/A"
        health_grade = data.get("health_grade") or data.get("healthGrade") or "N/A"
        rul_cycles = data.get("rul_cycles")
        rul_str = f"{rul_cycles} cycles" if rul_cycles is not None else "N/A"
        reliability = data.get("prediction_reliability") or "MEDIUM"

        risk_level = data.get("risk_label") or data.get("riskLevel") or "Low Operational Risk"
        vehicle_id = data.get("vehicleId", "EV-PACK-01")
        if vehicle_id and vehicle_id.lower().endswith(".csv"):
            vehicle_id = vehicle_id.replace(".csv", "").replace("_", "-").upper()

        context = {
            "certificate_no": cert_no,
            "issue_date": date_str,
            "registration_no": vehicle_id,
            "vin": test_ref_id,
            "manufacturer_model": "EV Battery Intelligence System (EV-BHIS)",
            "year": str(datetime.datetime.now().year),
            "soh_pct": soh_str,
            "health_grade": str(health_grade),
            "rul_cycles": rul_str,
            "min_range": f"{round(float(rem_min), 1)} min",
            "prediction_reliability": str(reliability),
            "risk_level": str(risk_level),
            "eol_threshold": "SOH <= 80.0%",
            "reference_capacity": "2.50 Ah (Documented Cell Baseline)",
            "voltage": f"{data.get('voltage', '3.70')} V",
            "temperature": f"{data.get('temperature', '25.0')} °C",
            "model_disclaimer": "Model-based predictions trained on controlled degradation telemetry. End-of-Life defined as SOH <= 80.0%. Single-discharge files report SOH/RUL as N/A.",
        }

        template_path = os.path.join(BASE_DIR, "EV_Battery_Health_Certificate.docx")
        doc = DocxTemplate(template_path)
        doc.render(context)

        temp_dir = tempfile.mkdtemp()
        unique_id = str(uuid.uuid4())[:8]
        out_docx_path = os.path.join(temp_dir, f"Certificate_{context['vin']}_{unique_id}.docx")
        out_pdf_path = os.path.join(temp_dir, f"Certificate_{context['vin']}_{unique_id}.pdf")

        doc.save(out_docx_path)

        try:
            import pythoncom
            pythoncom.CoInitialize()
            convert(out_docx_path, out_pdf_path)

            if os.path.exists(out_pdf_path):
                return send_file(out_pdf_path, as_attachment=True, download_name=f"Battery_Health_Certificate_{context['vin']}.pdf")
        except Exception as pdf_e:
            logger.warning("PDF conversion fallback to DOCX: %s", pdf_e)
            return send_file(out_docx_path, as_attachment=True, download_name=f"Battery_Health_Certificate_{context['vin']}.docx")

        return send_file(out_docx_path, as_attachment=True, download_name=f"Battery_Health_Certificate_{context['vin']}.docx")

    except Exception as e:
        logger.error("Certificate generation failed: %s", e, exc_info=True)
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
