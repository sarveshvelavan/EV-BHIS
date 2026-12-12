import pandas as pd
import numpy as np
from scipy.signal import savgol_filter
import os
import glob


def refine_battery_data(input_pattern="battery_discharge_log_*.csv", output_prefix="refined_"):
    # 1. Find all raw log files
    files = sorted(glob.glob(input_pattern), key=lambda x: int(''.join(filter(str.isdigit, x))))

    if not files:
        print("No files found! Check your naming convention.")
        return

    print(f"Starting refinement for {len(files)} cycles...")

    for i, file in enumerate(files, 1):
        try:
            # Load Raw Data
            df = pd.read_csv(file)

            # Ensure columns exist (adjust names if yours are different)
            # Assuming columns: timestamp_ms, voltage_V, current_A, capacity_Ah

            # --- STEP A: SMOOTHING ---
            # Using a wider window (51) to kill the 0.004V quantization jitter
            df['v_smooth'] = savgol_filter(df['voltage_V'], window_length=51, polyorder=3)

            # --- STEP B: RELATIVE PHYSICS (The RMSE Killers) ---
            # 1. Voltage Drop: Distance from the start of THIS specific cycle
            df['v_drop'] = df['v_smooth'].iloc[0] - df['v_smooth']

            # 2. DoD (Depth of Discharge): Normalize the 'Odometer' to 0.0-1.0
            max_cap = df['capacity_Ah'].max()
            if max_cap > 0:
                df['DoD'] = df['capacity_Ah'] / max_cap
            else:
                df['DoD'] = 0

            # 3. Energy Spent: Cumulative work done (Area under the curve)
            df['energy_spent'] = (df['v_smooth'] * df['capacity_Ah'].diff().fillna(0)).cumsum()

            # --- STEP C: DERIVATIVES (The Speedometer) ---
            # Using a 60-point window to get a stable slope despite sensor noise
            # (60 points ≈ 60 seconds if sampling at 1Hz)
            df['elapsed_time_s'] = (df['timestamp_ms'] - df['timestamp_ms'].iloc[0]) / 1000.0

            dt = df['elapsed_time_s'].diff(periods=60)
            dv = df['v_smooth'].diff(periods=60)
            df['dV_dt'] = (dv / dt).fillna(method='bfill')

            # --- STEP D: TARGET GENERATION ---
            # TTF (Time to Failure): Seconds remaining until the end of the file
            end_time = df['elapsed_time_s'].iloc[-1]
            df['TTF_s'] = end_time - df['elapsed_time_s']

            # Remaining Capacity (for secondary models)
            df['rem_cap_Ah'] = max_cap - df['capacity_Ah']

            # Add cycle_id metadata
            df['cycle_id'] = i

            # --- STEP E: SAVE REFINED FILE ---
            output_name = f"{output_prefix}{os.path.basename(file)}"

            # Keep only the high-signal columns for the AI
            final_cols = [
                'cycle_id', 'v_smooth', 'v_drop', 'DoD',
                'dV_dt', 'energy_spent', 'capacity_Ah',
                'current_A', 'TTF_s', 'rem_cap_Ah'
            ]

            df[final_cols].to_csv(output_name, index=False)
            print(f"Done: {output_name}")

        except Exception as e:
            print(f"Error processing {file}: {e}")

    print("\nRefinement Complete! You now have a high-precision dataset.")


# RUN THE REFINER
if __name__ == "__main__":
    refine_battery_data()