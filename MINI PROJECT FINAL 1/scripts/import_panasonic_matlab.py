import os
import glob
import pandas as pd
import scipy.io as sio

def main():
    data_dir = r"d:\Projects\mini project\MINI PROJECT FINAL 1\panasonic battery dataset\Panasonic 18650PF Data"
    out_dir = r"d:\Projects\mini project\MINI PROJECT FINAL 1\data\external\panasonic_18650pf"
    
    os.makedirs(out_dir, exist_ok=True)
    
    all_mats = glob.glob(os.path.join(data_dir, "**", "*.mat"), recursive=True)
    print(f"Found {len(all_mats)} files. Starting conversion...")
    
    # Process only relevant drive cycle files to keep data volume manageable and relevant for Model 3
    target_files = [f for f in all_mats if "Cycle" in f or "HWFET" in f or "UDDS" in f or "LA92" in f]
    if len(target_files) == 0:
        target_files = all_mats[:10]
        
    print(f"Processing {len(target_files)} relevant discharge/drive-cycle files...")
    
    for f in target_files:
        try:
            mat = sio.loadmat(f)
            if 'meas' not in mat:
                continue
            
            meas = mat['meas'][0, 0]
            
            df = pd.DataFrame()
            if 'Time' in meas.dtype.names:
                df['time_s'] = meas['Time'].ravel()
            if 'Voltage' in meas.dtype.names:
                df['voltage_V'] = meas['Voltage'].ravel()
            if 'Current' in meas.dtype.names:
                df['current_A'] = meas['Current'].ravel()
            if 'Battery_Temp_degC' in meas.dtype.names:
                df['temperature_C'] = meas['Battery_Temp_degC'].ravel()
            if 'Ah' in meas.dtype.names:
                df['capacity_Ah'] = meas['Ah'].ravel()
            if 'Wh' in meas.dtype.names:
                df['energy_Wh'] = meas['Wh'].ravel()
                
            # Add metadata based on path
            rel_path = os.path.relpath(f, data_dir)
            parts = rel_path.split(os.sep)
            
            df['temperature_condition'] = parts[0] if len(parts) > 0 else "unknown"
            df['test_type'] = parts[1] if len(parts) > 1 else "unknown"
            df['source_file'] = os.path.basename(f)
            
            # Save to CSV
            out_name = os.path.basename(f).replace('.mat', '.csv')
            out_path = os.path.join(out_dir, out_name)
            df.to_csv(out_path, index=False)
            print(f"Saved {out_name} | {len(df)} rows")
            
        except Exception as e:
            print(f"Error on {os.path.basename(f)}: {e}")

if __name__ == "__main__":
    main()
