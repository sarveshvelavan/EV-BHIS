import os
import sys
import numpy as np
import pandas as pd
import joblib
import pickle
import argparse
import traceback

EXPECTED_FEATURES = [
    "voltage_smooth",
    "dv_dt",
    "current_A",
    "power_W",
    "capacity_Ah",
]

def check_compatibility(model_path: str):
    print(f"\n--- Model 3 Compatibility Check: {os.path.basename(model_path)} ---\n")
    
    if not os.path.exists(model_path):
        print(f"[FAIL] Model file not found at {model_path}")
        return False
        
    # 1. Load Model
    model = None
    try:
        model = joblib.load(model_path)
        print("[PASS] Model loaded successfully using joblib.")
    except Exception as e:
        print(f"[INFO] joblib load failed ({e}), falling back to pickle.")
        try:
            with open(model_path, "rb") as f:
                model = pickle.load(f)
            print("[PASS] Model loaded successfully using pickle.")
        except Exception as e2:
            print(f"[FAIL] Failed to load model using joblib and pickle.\nError: {e2}")
            return False

    # 2. Check feature names in estimator if available
    has_feature_names = hasattr(model, "feature_names_in_")
    if has_feature_names:
        actual_features = list(model.feature_names_in_)
        print(f"[INFO] Model exposed feature_names_in_ with {len(actual_features)} features.")
        if actual_features == EXPECTED_FEATURES:
            print("[PASS] Feature names and order exactly match EV-BHIS interface.")
        else:
            print(f"[FAIL] Feature mismatch.\nExpected: {EXPECTED_FEATURES}\nFound:    {actual_features}")
            return False
    else:
        print("[WARN] Model does not expose feature_names_in_. We will test by inferring with 5 inputs.")

    # Check n_features_in_
    if hasattr(model, "n_features_in_"):
        n_features = model.n_features_in_
        if n_features == len(EXPECTED_FEATURES):
            print(f"[PASS] Model expects exactly {n_features} features.")
        else:
            print(f"[FAIL] Model expects {n_features} features, but EV-BHIS provides {len(EXPECTED_FEATURES)}.")
            return False

    # 3. Test Inference
    print("\n--- Inference Interface Validation ---")
    
    # Generate synthetic mock test data mimicking EV-BHIS pipeline
    # Shape: (5 samples, 5 features)
    mock_data = np.array([
        [4.10, -0.0001, -2.0, -8.20, 0.05],
        [3.80, -0.0005, -2.0, -7.60, 1.00],
        [3.50, -0.0010, -2.0, -7.00, 1.80],
        [3.20, -0.0050, -2.0, -6.40, 2.20],
        [3.00, -0.0100, -2.0, -6.00, 2.45],
    ])
    
    try:
        raw_preds = model.predict(mock_data)
        print("[PASS] Model inference executed without errors.")
    except Exception as e:
        print(f"[FAIL] Model prediction failed on standard EV-BHIS mock data.\nError:")
        traceback.print_exc()
        return False
        
    # 4. Check Raw Output Shape and Type
    if not isinstance(raw_preds, np.ndarray):
        print(f"[FAIL] Model returned {type(raw_preds)} instead of np.ndarray.")
        return False
        
    print(f"[PASS] Raw prediction type: {type(raw_preds)}")
    
    if raw_preds.shape != (len(mock_data),):
        print(f"[FAIL] Output shape mismatch. Expected {(len(mock_data),)}, got {raw_preds.shape}.")
        return False
        
    print(f"[PASS] Raw prediction shape matches input length.")
    
    # 5. Check numeric and finite
    if not np.issubdtype(raw_preds.dtype, np.number):
        print(f"[FAIL] Predictions are not numeric. dtype: {raw_preds.dtype}")
        return False
        
    if not np.all(np.isfinite(raw_preds)):
        print(f"[FAIL] Predictions contain NaN or Infinity.")
        return False
        
    print("[PASS] Raw predictions are numeric and finite.")
    
    # 6. Report Raw Output vs Production Post-Processing
    print("\n--- Raw Predictions vs Post-Processed Output ---")
    print("Raw predictions (seconds):")
    for i, p in enumerate(raw_preds):
        print(f"  Sample {i+1}: {p:8.2f} s")
        
    negatives = np.sum(raw_preds < 0)
    if negatives > 0:
        print(f"\n[WARN] Model returned {negatives} negative raw predictions.")
        print("EV-BHIS production pipeline applies np.maximum(0.0, preds) as post-processing.")
        print("Candidate model relying heavily on post-processing clip is sub-optimal.")
    else:
        print("\n[PASS] All raw predictions are non-negative. Production clip will be a no-op.")
        
    processed_preds = np.maximum(0.0, raw_preds)
    print("Post-processed predictions (seconds) [What API will return]:")
    for i, p in enumerate(processed_preds):
        print(f"  Sample {i+1}: {p:8.2f} s")

    print("\n[PASS] Candidate model satisfies EV-BHIS Model 3 structural contract.")
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Check EV-BHIS Model 3 Candidate Compatibility")
    parser.add_argument("model_path", help="Path to candidate .pkl file")
    args = parser.add_argument_args() if hasattr(parser, 'add_argument_args') else parser.parse_args()
    
    success = check_compatibility(args.model_path)
    sys.exit(0 if success else 1)
