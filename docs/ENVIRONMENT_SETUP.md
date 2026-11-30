# CampusPulse AI — Environment Setup Guide

**Project:** CampusPulse AI  
**Version:** 1.0  
**Date:** 2026-12-01  
**Project Root:** `F:\CampusPulse-AI`

---

## 1. Supported Python Version

- **Python 3.14.3** (verified compatible with all project dependencies)
- Minimum required: Python 3.10 (per `pyproject.toml`)

---

## 2. Virtual Environment Creation

```bash
# From the project root directory
python -m venv .venv
```

This creates an isolated `.venv/` directory in the project root.

---

## 3. Virtual Environment Activation (Windows PowerShell)

```powershell
# From the project root directory
.venv\Scripts\Activate.ps1
```

**Alternative (Command Prompt / Git Bash):**
```cmd
.venv\Scripts\activate.bat
```
```bash
source .venv/Scripts/activate
```

**Verification:** The prompt should show `(.venv)` prefix.

---

## 4. Dependency Installation

### Option A: Install from `pyproject.toml` (recommended)

```bash
python -m pip install --upgrade pip setuptools wheel
python -m pip install -e .
```

### Option B: Install from `requirements.txt` (pinned versions)

```bash
python -m pip install --upgrade pip setuptools wheel
python -m pip install -r requirements.txt
```

---

## 5. Dependency Verification

```bash
# Check for broken dependencies
python -m pip check

# List installed packages with versions
python -m pip list

# Verify core imports
python -c "
import numpy as np
import pandas as pd
import sklearn
import xgboost as xgb
import scipy
import matplotlib
import seaborn as sns
import joblib
import pydantic
print('All core imports successful')
print(f'numpy: {np.__version__}')
print(f'pandas: {pd.__version__}')
print(f'sklearn: {sklearn.__version__}')
print(f'xgboost: {xgb.__version__}')
print(f'scipy: {scipy.__version__}')
print(f'matplotlib: {matplotlib.__version__}')
print(f'seaborn: {sns.__version__}')
print(f'joblib: {joblib.__version__}')
print(f'pydantic: {pydantic.__version__}')
"
```

---

## 6. Baseline Execution

```bash
python scripts/run_baselines.py
```

**Expected Output:** The script runs 7 baseline models (4 regression, 3 classification) with 5-fold cross-validation and train/test evaluation.

**Reference Metrics (Historical):**
- Random Forest Regression R²: 0.9160
- Random Forest Classification Accuracy: 0.9140

---

## 7. Troubleshooting Notes

### Python Version Issues
- If `python -m venv .venv` fails, ensure Python 3.10+ is installed and in PATH.
- On Windows, use `py -3.14 -m venv .venv` if multiple Python versions exist.

### XGBoost Installation
- XGBoost 3.x requires compatible Visual C++ Redistributable on Windows.
- If import fails, install Microsoft Visual C++ Redistributable.

### pip Version Conflicts
- Always run `python -m pip install --upgrade pip setuptools wheel` before installing project dependencies.
- Avoid using global `pip freeze` to generate requirements.

### Environment Activation
- If `.venv\Scripts\Activate.ps1` fails in PowerShell, run: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`
- Ensure you are in the project root directory.

### Dependency Conflicts
- Run `python -m pip check` to detect broken requirements.
- If conflicts exist, recreate the environment: `rm -rf .venv && python -m venv .venv`

---

## 8. Recreate Environment from Scratch

```bash
# 1. Remove existing environment
rm -rf .venv

# 2. Create fresh environment
python -m venv .venv

# 3. Activate
.venv\Scripts\Activate.ps1

# 4. Upgrade tooling
python -m pip install --upgrade pip setuptools wheel

# 5. Install dependencies (pinned versions)
python -m pip install -r requirements.txt

# 6. Verify
python -m pip check
python scripts/run_baselines.py
```

---

## 9. Environment Files Summary

| File | Purpose |
|------|---------|
| `pyproject.toml` | Authoritative project metadata and dependency ranges |
| `requirements.txt` | Pinned versions from the verified virtual environment |
| `.venv/` | Local virtual environment (excluded from Git) |
| `.gitignore` | Excludes `.venv/`, `__pycache__/`, `.pytest_cache/`, etc. |

---

## 10. Version History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-12-01 | Ryadul Islam Seam | Initial environment setup documentation |

---

*All commands validated on Windows 11 with Python 3.14.3*