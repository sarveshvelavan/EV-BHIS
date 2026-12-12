import pandas as pd
import numpy as np
from scipy.signal import savgol_filter
import glob
import re


def natural_sort_key(s):
    return [int(text) if text.isdigit() else text.lower() for text in re.split('([0-9]+)', s)]


def final_refinement_and_merge():
    # 1. Locate your 30 refined files
    file_pattern = "refined_battery_discharge_log_*.csv"
    files = sorted(glob.glob(file_pattern), key=natural_sort_key)

    if not files:
        print("No 'refined_' files found. Please check your folder.")
        return

    master_list = []
    print(f"Applying SavGol to dV_dt and merging {len(files)} files...")

    for file in files:
        df = pd.read_csv(file)

        # --- THE MISSING STEP: SavGol on dV_dt ---
        # Window 31/51 is good; Polyorder 2 prevents 'wiggles'
        # This turns the 'noisy' slope into a clean trajectory
        df['dV_dt'] = savgol_filter(df['dV_dt'], window_length=31, polyorder=2)

        # --- THE FORGOTTEN PHYSICS (For <120s RMSE) ---

        # 1. DoD (Depth of Discharge) - Normalized 0 to 1
        # Fixes the 'Cycle 25 is twice as long as Cycle 1' contradiction
        df['DoD'] = df['capacity_Ah'] / df['capacity_Ah'].max() if df['capacity_Ah'].max() > 0 else 0

        # 2. V_drop (Relative Voltage)
        # Fixes the 'Cycles start at different voltages' problem
        df['v_drop'] = df['v_smooth'].iloc[0] - df['v_smooth']

        # 3. Time Fraction (Percentage of the total session duration)
        # This is the 'Plateau Solver'
        total_time = df['TTF_s'].iloc[0]  # The max TTF at the start
        df['time_fraction'] = (total_time - df['TTF_s']) / total_time

        # 4. Clipping
        # Ensure dV_dt is physically realistic (voltage only goes down)
        df['dV_dt'] = df['dV_dt'].clip(upper=0, lower=-0.01)

        master_list.append(df)
        print(f"Processed: {file}")

    # --- FINAL MERGE ---
    combined_df = pd.concat(master_list, ignore_index=True)

    # Save as the new master file
    output_filename = "combined_reading.csv"
    combined_df.to_csv(output_filename, index=False)

    print("\n" + "=" * 30)
    print(f"SUCCESS: {output_filename} created!")
    print(f"Total Rows: {len(combined_df)}")
    print(f"Columns: {list(combined_df.columns)}")
    print("=" * 30)


if __name__ == "__main__":
    final_refinement_and_merge()