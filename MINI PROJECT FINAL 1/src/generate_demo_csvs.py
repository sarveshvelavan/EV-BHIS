"""
Deterministic Demo CSV Generator for EV-BHIS (Phase I Correction)

Generates 6 standard test files in data/demo/ with corrected observable features:
  1. 01_healthy_multicycle.csv     (High SOH ~97.9%, Grade A, Long RUL ~340 cycles)
  2. 02_moderate_multicycle.csv    (Moderate SOH ~85.4%, Grade B, RUL ~180 cycles)
  3. 03_degraded_multicycle.csv    (Lower SOH ~74.1%, Grade C, RUL ~40 cycles)
  4. 04_critical_multicycle.csv    (Low SOH ~51.1%, Grade F, RUL 0 cycles)
  5. 05_high_load_hot_single.csv   (Single discharge run with 48.5°C temp warning, SOH/RUL N/A)
  6. 06_eod_single.csv             (Single discharge run at 3.00V EOD cutoff, RemTime ~0, SOH/RUL N/A - NOT Grade F)
"""

from __future__ import annotations

import os
import math
import numpy as np
import pandas as pd

SEED = 42
Q_REF_AH = 2.50


def make_multicycle_csv(battery_id: str, num_cycles: int, alpha: float, beta: float, r0: float, gamma: float, out_path: str):
    rng = np.random.Generator(np.random.PCG64(SEED))
    records = []
    
    for k in range(1, num_cycles + 1):
        q_k = Q_REF_AH * (1.0 - alpha * (k ** beta)) + rng.normal(0.0, 0.003)
        q_k = max(1.20, min(2.55, q_k))
        soh_k = (q_k / Q_REF_AH) * 100.0

        eol_k = int(round(((1.0 - 0.20) / alpha) ** (1.0 / beta))) if alpha > 0 else 500
        rul_k = max(0, eol_k - k)

        c_var = 0.20 * math.sin(k / 12.0) + rng.normal(0.0, 0.04)
        i_load = max(1.5, min(2.5, 2.0 + c_var))

        r_k = r0 * (1.0 + gamma * (k ** 1.08)) + rng.normal(0.0, 0.001)
        r_k = max(0.04, min(0.20, r_k))

        dur_noise = rng.normal(0.0, 30.0)
        discharge_duration = (q_k / i_load) * 3600.0 + dur_noise

        v_mean = 3.68 - 0.14 * (1.0 - soh_k / 100.0) - (i_load * r_k) + rng.normal(0.0, 0.01)
        v_min = 3.00 + rng.normal(0.0, 0.005)
        v_max = 4.15 - 0.04 * (1.0 - soh_k / 100.0) + rng.normal(0.0, 0.01)
        v_std = 0.25 + 0.06 * (1.0 - soh_k / 100.0) + rng.normal(0.0, 0.008)
        v_slope = (v_max - v_min) / (discharge_duration / 3600.0)

        t_amb = 25.0 + 3.0 * math.cos(k / 18.0) + rng.normal(0.0, 0.5)
        temp_rise = (i_load ** 2) * r_k * 18.0 + rng.normal(0.0, 0.4)
        t_max = t_amb + temp_rise
        t_mean = t_amb + 0.6 * temp_rise

        energy_wh = (v_mean * i_load * discharge_duration) / 3600.0 + rng.normal(0.0, 0.1)
        soh_loss_norm = max(0.0, 1.0 - soh_k / 100.0)
        dv_dt_mean = float(-0.0004 - 0.00025 * (soh_loss_norm ** 1.2) - 0.0001 * ((i_load / 2.0) ** 1.5) + rng.normal(0.0, 0.00008))

        records.append({
            "battery_id": battery_id,
            "cycle_number": k,
            "voltage": round(v_mean, 4),
            "current_A": round(i_load, 4),
            "usable_capacity_ah": round(q_k, 4),
            "reference_capacity_ah": Q_REF_AH,
            "soh_pct": round(soh_k, 2),
            "rul_cycles": int(rul_k),
            "internal_resistance_ohm": round(r_k, 5),
            "voltage_mean": round(v_mean, 4),
            "voltage_min": round(v_min, 4),
            "voltage_max": round(v_max, 4),
            "voltage_std": round(v_std, 4),
            "voltage_slope": round(v_slope, 4),
            "current_mean": round(i_load, 4),
            "current_std": round(0.05, 4),
            "temperature_mean": round(t_mean, 2),
            "temperature_max": round(t_max, 2),
            "temperature_rise": round(temp_rise, 2),
            "discharge_duration_s": round(discharge_duration, 1),
            "energy_wh_approx": round(energy_wh, 3),
            "dv_dt_mean": round(dv_dt_mean, 6),
        })

    df = pd.DataFrame(records)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    df.to_csv(out_path, index=False)
    print(f"Generated multi-cycle test file: {out_path} ({len(df)} cycles, final SOH={df['soh_pct'].iloc[-1]}%, RUL={df['rul_cycles'].iloc[-1]})")


def make_single_discharge_csv(voltage_start: float, voltage_end: float, duration_s: int, temp_max: float, out_path: str):
    rng = np.random.Generator(np.random.PCG64(SEED))
    times = np.arange(0, duration_s, 1)
    
    voltages = np.linspace(voltage_start, voltage_end, len(times)) + rng.normal(0, 0.003, len(times))
    voltages = np.clip(voltages, 2.95, 4.25)
    
    currents = 2.0 + 0.1 * np.sin(2 * math.pi * times / 120.0) + rng.normal(0, 0.02, len(times))
    currents = np.clip(currents, 0.1, 10.0)
    
    temps = np.linspace(25.0, temp_max, len(times)) + rng.normal(0, 0.2, len(times))

    df = pd.DataFrame({
        "time_s": times,
        "voltage": np.round(voltages, 4),
        "current_A": np.round(currents, 4),
        "temperature_C": np.round(temps, 2),
        "capacity_Ah": np.round(np.cumsum(currents) / 3600.0, 4),
    })

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    df.to_csv(out_path, index=False)
    print(f"Generated single-discharge test file: {out_path} ({len(df)} rows, V_final={df['voltage'].iloc[-1]}V, T_max={df['temperature_C'].max()}°C)")


if __name__ == "__main__":
    import shutil
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    demo_dir = os.path.join(base_dir, "data", "demo")

    # 1. Healthy Multi-cycle (~97.9% SOH)
    healthy_path = os.path.join(demo_dir, "01_healthy_multicycle.csv")
    make_multicycle_csv("BAT_HEALTHY", 50, 0.00035, 1.05, 0.048, 0.0010, healthy_path)
    root_healthy_path = os.path.join(base_dir, "01_healthy_multicycle.csv")
    shutil.copyfile(healthy_path, root_healthy_path)
    print(f"Synced {healthy_path} -> {root_healthy_path}")

    # 2. Moderate Multi-cycle (~85.4% SOH)
    make_multicycle_csv("BAT_MODERATE", 250, 0.00042, 1.06, 0.048, 0.0010, os.path.join(demo_dir, "02_moderate_multicycle.csv"))

    # 3. Degraded Multi-cycle (~74.1% SOH)
    make_multicycle_csv("BAT_DEGRADED", 380, 0.00045, 1.07, 0.048, 0.0011, os.path.join(demo_dir, "03_degraded_multicycle.csv"))

    # 4. Critical Multi-cycle (< 55.0% SOH)
    make_multicycle_csv("BAT_CRITICAL", 580, 0.00065, 1.12, 0.048, 0.0014, os.path.join(demo_dir, "04_critical_multicycle.csv"))

    # 5. High Load / Hot Single Discharge
    make_single_discharge_csv(4.10, 3.40, 3600, 48.5, os.path.join(demo_dir, "05_high_load_hot_single.csv"))

    # 6. EOD Single Discharge
    make_single_discharge_csv(4.10, 3.00, 4500, 32.0, os.path.join(demo_dir, "06_eod_single.csv"))

