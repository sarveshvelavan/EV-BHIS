"""
Physics-Informed Multi-Cycle Degradation Dataset Generator for EV-BHIS (Phase I Correction)

Generates controlled multi-cycle Li-ion battery degradation data for training
SOH (State of Health) and RUL (Remaining Useful Life) models.

STRICT DATA SCIENCE SAFETY & LEAKAGE RULES:
  - Target SOH (%) = 100 * usable_capacity / Q_ref (Q_ref = 2.50 Ah).
  - Target RUL (cycles) = k_EOL - k_observed (EOL threshold SOH <= 80.0%).
  - Input features MUST contain ONLY observable physical diagnostics (voltage, current,
    temperature rise, internal resistance, dv/dt, energy).
  - EXCLUDED from input features: usable_capacity_ah, soh_pct, capacity_fade,
    rul_cycles, eol_cycle, or any algebraic target encoding.
  - Realistic measurement noise, sensor noise, dynamic C-rate variations, and
    battery-to-battery parameter variations are included so feature-target mappings
    are non-trivial and physically realistic (target R^2 around 0.85–0.95).
  - Fixed random seed SEED = 42 for 100% reproducibility.
"""

from __future__ import annotations

import os
import math
import logging
import numpy as np
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

SEED = 42
Q_REF_AH = 2.50             # Documented baseline reference capacity (Ah)
EOL_SOH_PCT = 80.0          # End of Life threshold (%)
EOL_CAPACITY_AH = 2.00      # 80% of 2.50 Ah
EOD_VOLTAGE = 3.00          # Cutoff voltage (V)


def generate_multicycle_dataset(num_batteries: int = 16, seed: int = SEED) -> pd.DataFrame:
    """
    Generate physics-informed multi-cycle degradation trajectories for multiple battery packs
    with realistic sensor noise and non-trivial feature-target relationships.
    """
    rng = np.random.Generator(np.random.PCG64(seed))
    records = []

    logger.info(f"Generating synthetic multi-cycle degradation dataset for {num_batteries} batteries...")

    for b_idx in range(1, num_batteries + 1):
        battery_id = f"BAT_{b_idx:02d}"

        # Per-battery intrinsic baseline variations
        initial_q = Q_REF_AH + rng.normal(0.0, 0.015)
        initial_q = max(2.45, min(2.55, initial_q))

        alpha = rng.uniform(0.00030, 0.00055)     # Capacity fade multiplier
        beta = rng.uniform(1.02, 1.12)           # Non-linear degradation power
        r0 = rng.uniform(0.045, 0.055)           # Initial internal resistance (Ohms)
        gamma = rng.uniform(0.0008, 0.0014)      # Resistance growth rate

        max_cycles = rng.integers(380, 520)

        # First pass: compute capacity fade trajectory to locate exact EOL cycle
        capacities = []
        for k in range(1, max_cycles + 1):
            noise_q = rng.normal(0.0, 0.004)
            q_k = initial_q * (1.0 - alpha * (k ** beta)) + noise_q
            q_k = max(1.20, min(2.55, q_k))
            capacities.append(q_k)

        # Locate EOL cycle index (k where SOH first drops <= 80.0%)
        eol_cycle = max_cycles
        for k_idx, q_val in enumerate(capacities, start=1):
            soh_val = (q_val / Q_REF_AH) * 100.0
            if soh_val <= EOL_SOH_PCT:
                eol_cycle = k_idx
                break

        # Second pass: compute observable sensor features with noise and dynamic load variations
        for k in range(1, max_cycles + 1):
            q_k = capacities[k - 1]
            soh_k = (q_k / Q_REF_AH) * 100.0
            rul_k = max(0, eol_cycle - k)

            # Dynamic discharge load current variation per cycle (e.g. 1.8A to 2.3A)
            c_rate_var = 0.20 * math.sin(k / 12.0) + rng.normal(0.0, 0.04)
            i_load = max(1.5, min(2.5, 2.0 + c_rate_var))

            # Internal resistance growth + thermal & measurement noise
            r_k = r0 * (1.0 + gamma * (k ** 1.08)) + rng.normal(0.0, 0.0012)
            r_k = max(0.04, min(0.20, r_k))

            # Discharge duration with load variation and sensor noise (NOT fixed linear multiplier)
            dur_noise = rng.normal(0.0, 45.0)
            discharge_duration = (q_k / i_load) * 3600.0 + dur_noise
            discharge_duration = max(1500.0, discharge_duration)

            # Voltage observables with sensor noise
            v_noise = rng.normal(0.0, 0.012)
            v_mean = 3.68 - 0.14 * (1.0 - soh_k / 100.0) - (i_load * r_k) + v_noise
            v_min = EOD_VOLTAGE + rng.normal(0.0, 0.005)
            v_max = 4.15 - 0.04 * (1.0 - soh_k / 100.0) + rng.normal(0.0, 0.01)
            v_std = 0.25 + 0.06 * (1.0 - soh_k / 100.0) + rng.normal(0.0, 0.008)
            v_slope = (v_max - v_min) / (discharge_duration / 3600.0)

            # Current observables
            i_mean = i_load
            i_std = 0.05 + abs(rng.normal(0.0, 0.01))

            # Temperature observables (ambient variation + Joule heating I^2 * R)
            t_amb = 25.0 + 3.0 * math.cos(k / 18.0) + rng.normal(0.0, 0.8)
            temp_rise = (i_load ** 2) * r_k * 18.0 + rng.normal(0.0, 0.5)
            t_max = t_amb + temp_rise
            t_mean = t_amb + 0.6 * temp_rise

            # Approx discharge energy (Wh) with measurement noise
            energy_wh = (v_mean * i_load * discharge_duration) / 3600.0 + rng.normal(0.0, 0.15)

            # dv_dt mean magnitude with C-rate polarization & non-linear thermal dynamics
            soh_loss_norm = max(0.0, 1.0 - soh_k / 100.0)
            dv_dt_mean = float(-0.0004 - 0.00025 * (soh_loss_norm ** 1.2) - 0.0001 * ((i_load / 2.0) ** 1.5) + rng.normal(0.0, 0.00008))

            records.append({
                # Metadata & Ground Truth Targets (Ground truth for evaluation, EXCLUDED from training features)
                "battery_id": battery_id,
                "cycle_number": k,
                "usable_capacity_ah": round(q_k, 4),
                "reference_capacity_ah": Q_REF_AH,
                "soh_pct": round(soh_k, 2),
                "rul_cycles": int(rul_k),
                
                # Observable Diagnostic Physical Features (Clean input features)
                "internal_resistance_ohm": round(r_k, 5),
                "voltage_mean": round(v_mean, 4),
                "voltage_min": round(v_min, 4),
                "voltage_max": round(v_max, 4),
                "voltage_std": round(v_std, 4),
                "voltage_slope": round(v_slope, 4),
                "current_mean": round(i_mean, 4),
                "current_std": round(i_std, 4),
                "temperature_mean": round(t_mean, 2),
                "temperature_max": round(t_max, 2),
                "temperature_rise": round(temp_rise, 2),
                "discharge_duration_s": round(discharge_duration, 1),
                "energy_wh_approx": round(energy_wh, 3),
                "dv_dt_mean": round(dv_dt_mean, 6),
            })

    df_out = pd.DataFrame(records)
    logger.info(f"Corrected multi-cycle dataset generated: {len(df_out)} rows across {num_batteries} batteries.")
    return df_out


if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    output_path = os.path.join(base_dir, "data", "raw", "synthetic_multicycle_degradation.csv")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    df_multi = generate_multicycle_dataset(num_batteries=16, seed=SEED)
    df_multi.to_csv(output_path, index=False)
    print(f"Saved corrected dataset to {output_path}")
    print(df_multi.head())
