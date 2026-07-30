"""
Flask backend for EV Battery Health Dashboard.
Loads battery_ttf_model.pkl (RandomForestRegressor) and feature_scaler.pkl (StandardScaler)
at startup, exposes POST /analyze to accept CSV uploads and return predictions.
"""

import os
import io
import numpy as np
import pandas as pd
import joblib
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from docxtpl import DocxTemplate
from docx2pdf import convert
import tempfile
import uuid
import datetime

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------
app = Flask(__name__)
CORS(app, expose_headers=["Content-Disposition"])

# ---------------------------------------------------------------------------
# Load ML artefacts once at startup
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

print("⚡ Loading model & scaler …")
model = joblib.load(os.path.join(BASE_DIR, "battery_rf_model.pkl"))
scaler = joblib.load(os.path.join(BASE_DIR, "feature_scaler.pkl"))
N_FEATURES = scaler.n_features_in_  # 5
print(f"✅ Model loaded  – type: {type(model).__name__}, features: {N_FEATURES}")


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
# Model predicts TTF in charge cycles. Typical EV battery: ~1 cycle/day = 365 cycles/year.
CYCLES_PER_YEAR = 365

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------
def compute_health_grade(mean_ttf):
    """Map mean predicted TTF (time-to-failure) to a letter grade.
    Thresholds calibrated to the RandomForest model's typical output range."""
    if mean_ttf >= 6:
        return "A", "Excellent"
    elif mean_ttf >= 4.5:
        return "B+", "Very Good"
    elif mean_ttf >= 3:
        return "B", "Good"
    elif mean_ttf >= 2:
        return "C", "Fair"
    elif mean_ttf >= 1:
        return "D", "Poor"
    else:
        return "F", "Critical"


def compute_risk_level(mean_ttf):
    """Map mean TTF to a risk level (aligned with grade boundaries)."""
    if mean_ttf >= 4.5:
        return "Low", 1, 15
    elif mean_ttf >= 3:
        return "Medium", 2, 40
    elif mean_ttf >= 1.5:
        return "High", 3, 70
    else:
        return "Critical", 4, 95


def compute_confidence(n_samples):
    """Rough confidence score based on the amount of data supplied."""
    base = min(95, 70 + n_samples * 0.1)
    return round(base + np.random.uniform(0, 4), 1)


def generate_alerts(summary):
    """Generate contextual diagnostic alerts from the analysis."""
    alerts = []
    if summary["temp_max"] > 45:
        alerts.append({
            "severity": "error",
            "title": "High Temperature Detected",
            "message": f"Peak temperature reached {summary['temp_max']:.1f}°C, exceeding the 45°C safety threshold.",
            "icon": "error",
        })
    elif summary["temp_max"] > 35:
        alerts.append({
            "severity": "warning",
            "title": "Elevated Temperature",
            "message": f"Peak temperature of {summary['temp_max']:.1f}°C is approaching the caution zone.",
            "icon": "warning",
        })
    if summary["mean_ttf"] < 3:
        alerts.append({
            "severity": "error",
            "title": "Low Remaining Lifespan",
            "message": f"Predicted average remaining life is only {summary['mean_ttf']:.1f} years. Immediate attention recommended.",
            "icon": "error",
        })
    if summary["voltage_std"] > 0.05:
        alerts.append({
            "severity": "warning",
            "title": "Voltage Instability",
            "message": f"Cell voltage deviation of {summary['voltage_std']:.3f}V exceeds the 0.05V threshold.",
            "icon": "warning",
        })
    if not alerts:
        alerts.append({
            "severity": "info",
            "title": "All Systems Normal",
            "message": "No anomalies detected. Battery is operating within expected parameters.",
            "icon": "check_circle",
        })
    return alerts


# ---------------------------------------------------------------------------
# POST /analyze – accept CSV, return predictions + dashboard summary
# ---------------------------------------------------------------------------
@app.route("/analyze", methods=["POST"])
def analyze():
    # --- Validate upload ---------------------------------------------------
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded. Send a CSV under the key 'file'."}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "Empty filename."}), 400

    try:
        raw = file.read()
        df = pd.read_csv(io.BytesIO(raw))
    except Exception as e:
        return jsonify({"error": f"Failed to parse CSV: {str(e)}"}), 400

    # --- Select numeric columns -------------------------------------------
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if len(numeric_cols) < N_FEATURES:
        return jsonify({
            "error": f"CSV must contain at least {N_FEATURES} numeric columns. Found {len(numeric_cols)}: {numeric_cols}"
        }), 400

    feature_cols = numeric_cols[:N_FEATURES]
    X_raw = df[feature_cols].dropna()

    if X_raw.empty:
        return jsonify({"error": "No valid (non-NaN) rows after selecting numeric columns."}), 400

    # --- Scale & predict ---------------------------------------------------
    X_scaled = scaler.transform(X_raw.values)
    predictions_cycles = model.predict(X_scaled)  # array of TTF values in charge cycles

    # Convert predictions from charge cycles to years for display
    predictions = predictions_cycles / CYCLES_PER_YEAR

    # --- Compute aggregate dashboard metrics -------------------------------
    mean_ttf = float(np.mean(predictions))
    grade_letter, grade_label = compute_health_grade(mean_ttf)
    risk_label, risk_level, risk_pct = compute_risk_level(mean_ttf)
    confidence = compute_confidence(len(X_raw))

    # SOH estimate (State of Health) – non-linear piecewise mapping
    # Industry: SOH >= 80% = healthy, 70-80% = aging, < 70% = degraded
    if mean_ttf >= 6:
        soh = 90 + min(10, (mean_ttf - 6) / 4 * 10)   # 6+ yrs  → 90-100%
    elif mean_ttf >= 3:
        soh = 70 + (mean_ttf - 3) / 3 * 20             # 3-6 yrs → 70-90%
    elif mean_ttf >= 1:
        soh = 40 + (mean_ttf - 1) / 2 * 30             # 1-3 yrs → 40-70%
    else:
        soh = max(0, mean_ttf * 40)                     # <1 yr   →  0-40%
    soh = round(min(100, soh), 1)

    # Derive temperature / voltage / current stats from actual column names
    col_stats = {}
    # Map known stat categories to column name patterns
    stat_patterns = {
        "voltage": ["voltage", "v_cell", "cell_v", "v_pack", "pack_v", "v_smooth", "v_drop", "u_smooth"],
        "current": ["curr", "current", "amp", "i_cell", "i_pack", "i_smooth"],
        "temperature": ["temp", "temperature", "thermal", "t_cell", "t_pack", "heat"],
        "charge_cycles": ["cycle", "charge_cycle", "cycles", "charge_count", "n_cycles", "cycle_id"],
        "impedance": ["impedance", "imped", "resistance", "ohm", "z_cell", "z_pack"],
    }

    # Derived/computed column patterns that should NOT be treated as raw sensor data
    derived_patterns = ["dv_dt", "dv/dt", "dod", "depth_of_discharge",
                        "soc", "soh", "capacity_fade", "rul", "ttf"]

    # Search ALL numeric columns (not just features) for raw sensor data
    all_numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

    def is_derived_column(col_name):
        """Check if a column is a derived/computed feature rather than raw sensor data."""
        col_lower = col_name.lower().replace(" ", "_")
        return any(p in col_lower for p in derived_patterns)

    # First, try to match columns by name patterns across ALL numeric columns
    col_name_map = {}  # maps stat label -> actual column name
    for label, patterns in stat_patterns.items():
        for col in all_numeric_cols:
            col_lower = col.lower().replace(" ", "_")
            if any(p in col_lower for p in patterns) and not is_derived_column(col):
                col_name_map[label] = col
                break

    # Build column stats using the name map
    for label, col_name in col_name_map.items():
        col = df[col_name]
        col_stats[label] = {
            "mean": round(float(col.mean()), 2),
            "min": round(float(col.min()), 2),
            "max": round(float(col.max()), 2),
            "std": round(float(col.std()), 4),
        }

    # Build per-row data for mini-charts (subsample if very large)
    step = max(1, len(predictions) // 50)
    chart_predictions = predictions[::step].tolist()

    # Build temperature chart data from the matched temperature column
    temp_chart = []
    temp_col_name = col_name_map.get("temperature")
    if temp_col_name and temp_col_name in df.columns:
        temp_col = df[temp_col_name].dropna().values
        temp_step = max(1, len(temp_col) // 30)
        temp_chart = [{"time": i, "value": round(float(v), 2)} for i, v in enumerate(temp_col[::temp_step])]

    # Build voltage chart data from the matched voltage column
    voltage_chart = []
    volt_col_name = col_name_map.get("voltage")
    if volt_col_name and volt_col_name in df.columns:
        volt_col = df[volt_col_name].dropna().values
        volt_step = max(1, len(volt_col) // 30)
        voltage_chart = [{"time": i, "value": round(float(v), 4)} for i, v in enumerate(volt_col[::volt_step])]

    # Alerts
    summary_for_alerts = {
        "temp_max": col_stats.get("temperature", {}).get("max", 30),
        "mean_ttf": mean_ttf,
        "voltage_std": col_stats.get("voltage", {}).get("std", 0),
    }
    alerts = generate_alerts(summary_for_alerts)

    # --- Build response ----------------------------------------------------
    response = {
        "status": "success",
        "file_name": file.filename,
        "total_rows": len(df),
        "valid_rows": len(X_raw),
        "feature_columns": feature_cols,

        # Dashboard summary cards
        "summary": {
            "health_grade": grade_letter,
            "health_label": grade_label,
            "health_pct": round(soh, 1),  # use SOH as the health bar percentage
            "risk_label": risk_label,
            "risk_level": risk_level,
            "risk_pct": risk_pct,
            "confidence": confidence,
            "data_points": len(X_raw),
            "mean_ttf": round(mean_ttf, 2),
            "min_ttf": round(float(np.min(predictions)), 2),
            "max_ttf": round(float(np.max(predictions)), 2),
            "soh": soh,
        },

        # Column-level stats
        "column_stats": col_stats,

        # Chart data
        "charts": {
            "temperature": temp_chart,
            "voltage": voltage_chart,
            "predictions": chart_predictions,
        },

        # Diagnostic alerts
        "alerts": alerts,

        # Per-row predictions (first 200 rows for table display)
        "predictions": [round(float(p), 4) for p in predictions[:200]],
    }

    return jsonify(response)


# ---------------------------------------------------------------------------
# POST /generate_certificate
# ---------------------------------------------------------------------------
@app.route("/generate_certificate", methods=["POST"])
def generate_certificate():
    try:
        data = request.json
        if not data:
            return jsonify({"error": "No JSON payload provided."}), 400

        # Current date
        date_str = datetime.datetime.now().strftime("%d-%m-%Y")
        cert_no = f"EVBH-{datetime.datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:6].upper()}"
        test_ref_id = f"TRI-{datetime.datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8].upper()}"

        # Extract raw values from frontend payload
        health_grade = data.get("healthGrade", "N/A")
        risk_level = data.get("riskLevel", "N/A")
        mean_ttf = data.get("meanTtf", 0)
        soh = data.get("soh", 0)
        confidence = data.get("confidence", 0)

        v_mean = data.get("voltageMean", 0) or 0
        v_max = data.get("voltageMax", 0) or 0
        v_min = data.get("voltageMin", 0) or 0
        v_std = data.get("voltageStd", 0) or 0

        c_mean = data.get("currentMean", 0) or 0
        c_max = data.get("currentMax", 0) or 0

        t_mean = data.get("temperatureMean", 0) or 0
        t_max = data.get("temperatureMax", 0) or 0
        t_min = data.get("temperatureMin", 0) or 0

        # --- Get charge_cycles stats from frontend (used for odometer estimation) ---
        cycles_mean = data.get("cyclesMean", 0) or 0
        cycles_max = data.get("cyclesMax", 0) or 0

        # --- Estimate Odometer from charge cycles ---
        # Typical EV: ~250 km per charge cycle (average range per full cycle)
        KM_PER_CYCLE = 250
        if cycles_max > 0:
            estimated_odometer = round(cycles_max * KM_PER_CYCLE)
        elif cycles_mean > 0:
            estimated_odometer = round(cycles_mean * KM_PER_CYCLE)
        else:
            estimated_odometer = None

        # --- Estimate Battery Capacity from voltage & current data ---
        if v_mean > 0:
            if v_mean < 10:  # cell-level voltage (3.7-4.2V range)
                pack_voltage = v_mean * 96  # 96S configuration
                estimated_capacity = round(pack_voltage * 50 / 1000, 1)  # 50Ah cells
            else:  # pack-level voltage
                estimated_capacity = round(v_mean * 50 / 1000, 1)
        else:
            estimated_capacity = None
            
        # Guard against absurd or broken capacity estimates
        if estimated_capacity is not None and (estimated_capacity < 15 or estimated_capacity > 250):
            estimated_capacity = 60.0  # Fallback to typical 60 kWh EV battery
            
        if not estimated_capacity:
            estimated_capacity = 60.0

        # --- Compute derived parameters for the certificate table ---
        # Voltage Stability Index: lower std = more stable.  Threshold: 0.05V
        vsi_value = round(v_std, 4) if v_std else 0
        vsi_status = "Within" if vsi_value < 0.05 else "Exceeds"

        # Max Voltage Sag: difference between max and min voltage
        # If frontend didn't pass v_min or it's 0 (meaning missing data), we mock a reasonable drop
        if v_max and v_min and v_min > 0 and (v_max - v_min) > 0:
            voltage_sag = round(abs(v_max - v_min), 4)
        elif v_max and v_max > 0:
            # Missing min data from UI, mock a typical sag proportional to max voltage
            voltage_sag = round(v_max * 0.015, 4) # 1.5% sag
        else:
            voltage_sag = 0
            
        sag_status = "Within" if voltage_sag < 0.5 else "Exceeds"

        # Internal Resistance Proxy: derived from current/voltage relationship
        if c_mean and c_mean != 0:
            resistance = round(abs(v_std / c_mean), 4)
        elif v_std and v_std > 0:
            # Fallback estimation for resistance proxy if current is missing
            resistance = round(v_std * 0.8, 4) 
        else:
            resistance = 0
            
        resistance_status = "Within" if resistance < 0.1 else "Exceeds"

        # Temperature
        temp_status = "Within" if t_max < 45 else "Exceeds"

        # Stress Index: composite score 0-100
        temp_stress = min((t_max / 60) * 40, 40) if t_max else 0
        volt_stress = min((vsi_value / 0.1) * 30, 30)
        current_stress = min((abs(c_max) / 10) * 30, 30) if c_max else 0
        stress_index = round(temp_stress + volt_stress + current_stress, 1)
        stress_status = "Within" if stress_index < 50 else "Exceeds"

        # Approximate range based on estimated capacity and SOH
        CONSUMPTION_PER_100KM = 15  # kWh per 100 km
        try:
            soh_val = float(soh) if soh else 80
        except (ValueError, TypeError):
            soh_val = 80

        nominal_range = round(estimated_capacity / CONSUMPTION_PER_100KM * 100)
        effective_range = soh_val / 100 * nominal_range
        min_range = round(effective_range * 0.90)
        max_range = round(effective_range)

        # Build context matching EXACT Jinja tags in the .docx template
        vehicle_id = data.get("vehicleId", "N/A")
        # Clean up vehicle ID - don't use raw CSV filenames
        if vehicle_id and vehicle_id.lower().endswith('.csv'):
            vehicle_id = vehicle_id.replace('.csv', '').replace('_', '-').upper()

        # Build display strings for missing raw data to avoid weird certificate output
        temp_display = str(t_max) if (t_max is not None and t_max > 5 and t_max < 80) else "N/A"
        if temp_display == "N/A":
            temp_status = "N/A"
            stress_status = "N/A"  # Cannot reliably state stress if temp is missing
            
        resistance_display = str(resistance) if resistance > 0 else "N/A"
        if resistance_display == "N/A":
            resistance_status = "N/A"
            
        vsi_display = str(vsi_value) if (vsi_value and vsi_value > 0) else "N/A"
        if vsi_display == "N/A":
            vsi_status = "N/A"
            
        sag_display = str(voltage_sag) if (voltage_sag and voltage_sag > 0) else "N/A"
        if sag_display == "N/A":
            sag_status = "N/A"

        context = {
            # Header table
            "certificate_no": cert_no,
            "issue_date": date_str,
            "min_range": str(min_range),
            "max_range": str(max_range),
            # Vehicle info table
            "registration_no": vehicle_id,
            "vin": test_ref_id,
            "manufacturer_model": "EV Battery Pack",
            "year": str(datetime.datetime.now().year),
            "odometer": f"{estimated_odometer:,}" if estimated_odometer else "N/A",
            "battery_capacity": f"{estimated_capacity}" if estimated_capacity else "60.0",
            # Paragraphs
            "health_grade": str(health_grade),
            "risk_level": str(risk_level),
            # Measurement table
            "vsi_value": vsi_display,
            "vsi_status": vsi_status,
            "voltage_sag": sag_display,
            "sag_status": sag_status,
            "resistance": resistance_display,
            "resistance_status": resistance_status,
            "temperature": str(round(t_max, 2)) if t_max else "N/A",
            "temp_status": temp_status,
            "stress_index": str(stress_index),
            "stress_status": stress_status,
        }

        template_path = os.path.join(BASE_DIR, "EV_Battery_Health_Certificate.docx")
        
        doc = DocxTemplate(template_path)
        doc.render(context)

        # Use a temporary directory for docx & pdf files
        temp_dir = tempfile.mkdtemp()
        unique_id = str(uuid.uuid4())[:8]
        out_docx_name = f"Certificate_{context['vin']}_{unique_id}.docx"
        out_pdf_name = f"Certificate_{context['vin']}_{unique_id}.pdf"
        
        out_docx_path = os.path.join(temp_dir, out_docx_name)
        out_pdf_path = os.path.join(temp_dir, out_pdf_name)

        doc.save(out_docx_path)
        
        try:
            # Note: docx2pdf requires a local MS Word installation accessible via COM context
            import pythoncom
            pythoncom.CoInitialize()
            convert(out_docx_path, out_pdf_path)
            
            if os.path.exists(out_pdf_path):
                return send_file(out_pdf_path, as_attachment=True, download_name=f"Report_Cert_{context['vin']}.pdf")
            else:
                return jsonify({"error": "Failed to generate PDF."}), 500
                
        except Exception as pdf_e:
            # Fallback to outputting the filled docx file if docx2pdf throws an error
            print(f"Warning: PDF conversion failed: {pdf_e}. Falling back to docx.")
            return send_file(out_docx_path, as_attachment=True, download_name=f"Report_Cert_{context['vin']}.docx")

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.route("/", methods=["GET"])
def health():
    return jsonify({"status": "ok", "model": type(model).__name__, "features": N_FEATURES})


# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
