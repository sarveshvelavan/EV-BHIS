import os
import sys
import argparse
import joblib
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--test-data", required=True, help="Path to test CSV telemetry")
    parser.add_argument("--candidate", required=True, help="Path to candidate .pkl")
    args = parser.parse_args()

    prod_path = "models/battery_remaining_time_model.pkl"
    if not os.path.exists(prod_path):
        print(f"Production model not found at {prod_path}")
        sys.exit(1)
        
    if not os.path.exists(args.candidate):
        print(f"Candidate model not found at {args.candidate}")
        sys.exit(1)

    print("Loading models...")
    prod_model = joblib.load(prod_path)
    cand_model = joblib.load(args.candidate)

    print(f"Loading test data from {args.test_data}...")
    df = pd.read_csv(args.test_data)
    
    # Needs to extract expected features
    # Assuming the input test-data is already engineered or we run build_feature_dataframe
    from feature_engineering import build_feature_dataframe, EXPECTED_FEATURES
    
    try:
        feat_df = build_feature_dataframe(df)
        X = feat_df[EXPECTED_FEATURES].values
    except Exception as e:
        print(f"Failed to extract features: {e}")
        print("Falling back to raw columns if they match EXPECTED_FEATURES")
        X = df[EXPECTED_FEATURES].values

    print(f"Running inference on {len(X)} samples...")
    prod_preds = prod_model.predict(X)
    cand_preds = cand_model.predict(X)

    # Note: Using production clipping logic for the final comparison
    import numpy as np
    prod_final = np.maximum(0.0, prod_preds)
    cand_final = np.maximum(0.0, cand_preds)
    
    print("\n--- COMPARISON RESULTS ---")
    diff = np.abs(prod_final - cand_final)
    print(f"Mean Absolute Difference: {np.mean(diff):.2f} s")
    print(f"Max Absolute Difference:  {np.max(diff):.2f} s")
    
    if "remaining_time_s" in df.columns:
        y_true = df["remaining_time_s"].values
        print("\n--- PERFORMANCE VS TRUE LABELS ---")
        print("PRODUCTION MODEL:")
        print(f"  MAE:  {mean_absolute_error(y_true, prod_final):.2f} s")
        print(f"  RMSE: {np.sqrt(mean_squared_error(y_true, prod_final)):.2f} s")
        print("\nCANDIDATE MODEL:")
        print(f"  MAE:  {mean_absolute_error(y_true, cand_final):.2f} s")
        print(f"  RMSE: {np.sqrt(mean_squared_error(y_true, cand_final)):.2f} s")
    else:
        print("\n(No true 'remaining_time_s' labels found in test data to compute error metrics.)")

if __name__ == "__main__":
    main()
