import os
import unittest
import subprocess

class TestCandidateCompatibilityChecker(unittest.TestCase):
    def test_production_model_passes_checker(self):
        """
        The production Model 3 must trivially pass the candidate checker.
        """
        checker_script = os.path.join("scripts", "check_model3_candidate_compatibility.py")
        prod_model = os.path.join("models", "battery_remaining_time_model.pkl")
        
        self.assertTrue(os.path.exists(checker_script), "Checker script missing")
        self.assertTrue(os.path.exists(prod_model), "Production model missing")
        
        result = subprocess.run(["python", checker_script, prod_model], capture_output=True, text=True)
        
        # Verify exit code is 0 (Success)
        self.assertEqual(result.returncode, 0, f"Checker failed on production model:\n{result.stdout}\n{result.stderr}")
        
        # Verify the raw vs post-processing output distinction exists
        self.assertIn("Raw Predictions vs Post-Processed Output", result.stdout)
        self.assertIn("Raw prediction type: <class 'numpy.ndarray'>", result.stdout)

if __name__ == '__main__':
    unittest.main()
