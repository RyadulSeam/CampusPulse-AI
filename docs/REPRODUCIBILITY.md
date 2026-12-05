# CampusPulse AI - Reproducibility & Environment Engineering

## Environment Verification
CampusPulse AI is engineered to be fully reproducible across environments using the following stack:
- **Python:** `>=3.10` per `pyproject.toml` (validated locally on Python `3.14.3`; targeted for `3.13` in CI and Render Blueprint).
- **Platform & Dependencies:** OS-independent execution via portable path resolution, runtime bounds in `pyproject.toml` (`[project.optional-dependencies].dev` separates test tooling), and exact tested runtime constraints in `requirements.txt` (including `scikit-learn==1.9.0`, `joblib==1.5.3`, `numpy==2.4.2` matching saved `.joblib` pipelines). Use `pip install -c requirements.txt -e .[dev]` when strict pickle version parity is desired.

## Model Reproducibility
- **Seed Management:** All experiments utilize a fixed `random_state=42` across data splitting, preprocessing, and model training phases to ensure deterministic model generation.
- **Artifact Versioning:** Models are accompanied by SHA-256 manifest files (`models/artifact_manifest.json`) to guarantee structural and weight integrity.
- **Experiment Registry:** Every model training iteration is recorded in `docs/experiments/experiment_registry.csv` including hyperparameters, evaluation metrics, and code versions.

## Data Governance
- **Raw Data Integrity:** The raw dataset is explicitly tracked in Git.
- **Aggregate Analytics:** API and Dashboard logic enforce aggregate-only rendering. No individual-level record retrieval or inference is supported.
- **Privacy Suppression:** Automated suppression (`n < 5`) is enforced at the rendering layer to prevent demographic cohort re-identification.

## Workflow Execution
To provision artifacts or reproduce all experiment and validation results:
```bash
# Provision & verify release model artifacts on a fresh clone
python scripts/provision_artifacts.py --verify-only

# Or execute full validation pipeline locally
python scripts/run_model_validation.py
```

## Documentation Inventory
- **README.md:** Project high-level documentation.
- **docs/dashboard/README.md:** Dashboard architecture and rendering logic.
- **docs/dashboard/KPI_DICTIONARY.md:** Definitions for all dashboard metrics.
- **docs/dashboard/EXPLAINABILITY_AND_RAI.md:** Responsible AI framework and explainability disclosures.
- **docs/experiments/experiment_registry.csv:** Definitive log of all ML training runs.
