#!/usr/bin/env python
"""
CAMPUSPULSE AI — STAGE 4: ADVANCED ML & VALIDATION ORCHESTRATOR
Runs the complete machine learning validation pipeline.
"""

import pathlib
import subprocess
import sys
import time

PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[1]
PYTHON_EXE = sys.executable

def run_script(script_path):
    print(f"\n>>> Running {script_path}...")
    start_time = time.time()
    try:
        subprocess.run(
            [PYTHON_EXE, str(PROJECT_ROOT / script_path)],
            capture_output=False,
            text=True,
            check=True,
        )
        elapsed = time.time() - start_time
        print(f"\n>>> {script_path} completed in {elapsed:.2f}s")
        return True
    except subprocess.CalledProcessError as e:
        print(f"\n>>> ERROR in {script_path}: {e}")
        return False

def main():
    print("=" * 80)
    print("CAMPUSPULSE AI — STAGE 4 MODEL VALIDATION PIPELINE")
    print("=" * 80)

    scripts = [
        "scripts/run_regression_validation.py",
        "scripts/run_classification_validation.py",
        "scripts/run_optimization.py",
        "scripts/run_robustness.py"
    ]

    success_count = 0
    for script in scripts:
        if run_script(script):
            success_count += 1
        else:
            print(f"\nPipeline halted due to error in {script}")
            sys.exit(1)

    print("\n" + "=" * 80)
    print(f"PIPELINE COMPLETED SUCCESSFULLY ({success_count}/{len(scripts)} scripts)")
    print("=" * 80)

if __name__ == "__main__":
    main()
