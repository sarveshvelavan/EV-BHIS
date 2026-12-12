"""
Physics-Informed Synthetic Battery Telemetry Generator for EV-BHIS (Phase B)

Simulates non-linear lithium-ion battery discharge dynamics across multiple
distinct battery profiles to produce realistic raw telemetry data.

Data generation includes:
  - Non-linear Open Circuit Voltage (OCV) vs State of Charge (SOC) curve
  - Ohmic voltage drop (I * R_int)
  - Concentration polarization buildup
  - Temperature rise due to Joule heating (I^2 * R) and thermal dissipation
  - Dynamic load variations (discharge C-rate steps and measurement noise)
  - Battery-to-battery health variations (capacity, internal resistance)
  - Explicit End-of-Discharge (EOD) cutoff at V_terminal <= 3.00V

Deterministic: Uses fixed SEED = 42 for complete reproducibility.
"""

from __future__ import annotations

import os
import math
import logging
import numpy as np
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Fixed deterministic seed
SEED = 42

# Operational & Simulation Constants
EOD_VOLTAGE_THRESHOLD = 3.00  # Volts (Cutoff threshold)
TIME_STEP_S = 1.0             # Timestep resolution (1 second)

def ocv_curve(soc: float) -> float:
    """
    Empirical lithium-ion Open Circuit Voltage (OCV) as a function of SOC (0.0 to 1.0).
    
    Formula based on standard Li-ion electrochemistry:
      V_ocv = 3.00 + 0.85 * SOC + 0.30 * SOC^2 - 0.15 * (1 - SOC)^3 + 0.05 * ln(SOC + 0.001)
    """
    soc_clamped = max(0.0001, min(1.0, soc))
    v = (3.00 + 0.85 * soc_clamped + 0.30 * (soc_clamped ** 2) 
         - 0.15 * ((1.0 - soc_clamped) ** 3) 
         + 0.05 * math.log(soc_clamped + 0.001))
    return float(max(2.80, min(4.20, v)))


def generate_battery_discharge(
    battery_id: str,
    cycle: int,
    nominal_capacity_ah: float,
    internal_resistance_ohm: float,
    base_current_a: float,
    ambient_temp_c: float,
    rng: np.random.Generator,
) -> pd.DataFrame:
    """
    Simulate a single complete discharge cycle for one battery cell until EOD.
    """
    time_s = 0.0
    capacity_drawn_ah = 0.0
    temp_c = ambient_temp_c
    v_pol = 0.0  # Polarization voltage
    
    records = []
    
    # Continue simulation until battery hits cutoff threshold (EOD_VOLTAGE_THRESHOLD)
    while True:
        soc = max(0.0, 1.0 - (capacity_drawn_ah / nominal_capacity_ah))
        v_oc = ocv_curve(soc)
        
        # Add dynamic load variation (current pulses + measurement noise)
        pulse = 0.15 * math.sin(2 * math.pi * time_s / 120.0)
        noise = rng.normal(0.0, 0.02)
        current = max(0.1, base_current_a + pulse + noise)
        
        # Polarization voltage accumulation dynamics
        tau_pol = 60.0  # Time constant seconds
        v_pol_ss = 0.05 * (current / base_current_a) * (1.0 + 0.5 * (1.0 - soc)**2)
        v_pol = v_pol + (v_pol_ss - v_pol) * (TIME_STEP_S / tau_pol)
        
        # Terminal voltage equation: V = V_ocv - I * R_int - V_pol + noise
        v_noise = rng.normal(0.0, 0.003)
        voltage = v_oc - (current * internal_resistance_ohm) - v_pol + v_noise
        
        # Thermal model: Temperature rise from Joule heating (I^2 * R) minus ambient cooling
        joule_heat = (current ** 2) * internal_resistance_ohm
        cooling = 0.02 * (temp_c - ambient_temp_c)
        temp_c += (joule_heat * 0.015 - cooling) * TIME_STEP_S
        
        records.append({
            "battery_id": battery_id,
            "cycle": cycle,
            "time_s": time_s,
            "voltage": round(voltage, 4),
            "current_A": round(current, 4),
            "temperature_C": round(temp_c, 2),
            "capacity_Ah": round(capacity_drawn_ah, 6),
        })
        
        # Check EOD termination condition
        if voltage <= EOD_VOLTAGE_THRESHOLD or soc <= 0.001 or time_s > 15000:
            break
            
        time_s += TIME_STEP_S
        capacity_drawn_ah += (current * TIME_STEP_S) / 3600.0
        
    df = pd.DataFrame(records)
    
    # Calculate target: remaining_time_s = max_time_s - current_time_s for this discharge run
    eod_time_s = df["time_s"].max()
    df["remaining_time_s"] = eod_time_s - df["time_s"]
    
    return df


def generate_full_synthetic_dataset(
    output_csv_path: str,
    n_batteries: int = 16,
    seed: int = SEED,
) -> pd.DataFrame:
    """
    Generate physics-informed synthetic discharge telemetry across multiple batteries.
    """
    rng = np.random.default_rng(seed)
    
    logger.info("Generating synthetic battery telemetry with seed=%d for %d batteries...", seed, n_batteries)
    
    all_battery_dfs = []
    
    for i in range(1, n_batteries + 1):
        b_id = f"BATTERY_{i:02d}"
        
        # Vary battery parameters realistically across the cohort
        nom_cap = rng.uniform(2.2, 3.2)            # Nominal capacity (Ah)
        r_int = rng.uniform(0.035, 0.085)          # Internal resistance (Ohm)
        base_current = rng.uniform(0.9, 2.2)       # Base discharge current (A)
        amb_temp = rng.uniform(20.0, 30.0)         # Ambient temperature (°C)
        
        df_batt = generate_battery_discharge(
            battery_id=b_id,
            cycle=1,
            nominal_capacity_ah=nom_cap,
            internal_resistance_ohm=r_int,
            base_current_a=base_current,
            ambient_temp_c=amb_temp,
            rng=rng,
        )
        
        all_battery_dfs.append(df_batt)
        logger.info(
            "  - %s: Cap=%.2fAh, R_int=%.3f Ohm, Current=%.2fA, Discharge Duration=%.0fs (%d rows)",
            b_id, nom_cap, r_int, base_current, df_batt["time_s"].max(), len(df_batt)
        )

    full_df = pd.concat(all_battery_dfs, ignore_index=True)
    
    os.makedirs(os.path.dirname(output_csv_path), exist_ok=True)
    full_df.to_csv(output_csv_path, index=False)
    
    logger.info(
        "Successfully generated %d total telemetry rows across %d batteries -> Saved to %s",
        len(full_df), n_batteries, output_csv_path
    )
    
    return full_df


if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    output_path = os.path.join(base_dir, "data", "raw", "synthetic_battery_telemetry.csv")
    generate_full_synthetic_dataset(output_csv_path=output_path)
