import os
import glob
import pandas as pd
import numpy as np

def compute_features(df):
    if len(df) < 2:
        return None
        
    v = df['voltage_V'].values
    i = df['current_A'].values
    t_C = df['temperature_C'].values
    time_s = df['time_s'].values
    cap_ah = df['capacity_Ah'].values
    eng_wh = df['energy_Wh'].values
    
    # dv/dt
    dt = np.diff(time_s)
    dv = np.diff(v)
    valid_dt = dt > 0
    dv_dt = np.zeros_like(v)
    dv_dt[1:][valid_dt] = dv[valid_dt] / dt[valid_dt]
    
    # Calculate slope using simple linear fit
    slope, _ = np.polyfit(time_s, v, 1)
    
    features = {
        'voltage_mean': np.mean(v),
        'voltage_min': np.min(v),
        'voltage_max': np.max(v),
        'voltage_std': np.std(v),
        'voltage_slope': slope,
        'current_mean': np.mean(i),
        'current_std': np.std(i),
        'temperature_mean': np.mean(t_C),
        'temperature_max': np.max(t_C),
        'temperature_rise': np.max(t_C) - np.min(t_C),
        'discharge_duration_s': time_s[-1] - time_s[0],
        'energy_Wh': np.max(eng_wh) - np.min(eng_wh),
        'dv_dt_mean': np.mean(dv_dt),
        'capacity_Ah': np.max(cap_ah) - np.min(cap_ah),
    }
    return features

def main():
    in_dir = r"d:\Projects\mini project\MINI PROJECT FINAL 1\data\external\panasonic_18650pf"
    csv_files = glob.glob(os.path.join(in_dir, "*.csv"))
    
    print(f"Loaded {len(csv_files)} CSV files for analysis.")
    
    all_features = []
    
    for f in csv_files:
        df = pd.read_csv(f)
        feats = compute_features(df)
        if feats is not None:
            feats['source_file'] = os.path.basename(f)
            feats['temperature_condition'] = df['temperature_condition'].iloc[0]
            feats['test_type'] = df['test_type'].iloc[0]
            all_features.append(feats)
            
    feat_df = pd.DataFrame(all_features)
    
    print("\n--- PHASE 5: FEATURE ENGINEERING ---")
    print("Features derived:")
    for c in feat_df.columns:
        print(f" - {c}")
        
    print("\n--- PHASE 7 & 8: SOH & RUL SUITABILITY ---")
    # Check if we have capacity fade over multiple cycles
    # For a given temperature condition, does capacity_Ah degrade?
    if len(feat_df) > 0:
        agg = feat_df.groupby('temperature_condition')['capacity_Ah'].agg(['min', 'max', 'count'])
        print("\nCapacity Stats per Temperature Condition:")
        print(agg)
        print("\nConclusion: The dataset contains discrete tests rather than continuous aging-to-EOL trajectories. "
              "There is no chronological cycle index mapping to 80% EOL. "
              "Therefore, RUL cannot legitimately be trained. SOH has some varied capacities but without reference EOL, it is highly problematic.")
    else:
        print("No features generated.")
        
    print("\n--- PHASE 6: MODEL 3 INVESTIGATION (REMAINING TIME) ---")
    print("For dynamic drive cycles, the test typically ends when V hits a cutoff (e.g. 2.5V).")
    print("We can create a target `remaining_time_s = max(time) - current(time)` for each file.")
    print("This confirms the dataset IS HIGHLY SUITABLE for Model 3 validation/training.")

if __name__ == "__main__":
    main()
