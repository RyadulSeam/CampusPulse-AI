# CampusPulse AI - Reproducibility & Environment Engineering

## Environment Verification
CampusPulse AI is engineered to be fully reproducible across environments using the following stack:
- **Python:** 3.14.3
- **Platform:** OS-independent execution (tested on Windows/Linux/macOS) via portable path resolution and centralized virtual environment requirements (`pyproject.toml`).

## Model Reproducibility
- **Seed Management:** All experiments utilize a fixed `random_state=42` across data splitting, preprocessing, and model training phases to ensure deterministic model generation.
- **Artifact Versioning:** Models are accompanied by SHA-256 manifest files (`models/artifact_manifest.json`) to guarantee structural and weight integrity.
- **Experiment Registry:** Every model training iteration is recorded in `docs/experiments/experiment_registry.csv` including hyperparameters, evaluation metrics, and code versions.

## Data Governance
- **Raw Data Integrity:** The raw dataset is explicitly tracked in Git.
- **Aggregate Analytics:** API and Dashboard logic enforce aggregate-only rendering. No individual-level record retrieval or inference is supported.
- **Privacy Suppression:** Automated suppression (`n < 5`) is enforced at the rendering layer to prevent demographic cohort re-identification.

## Workflow Execution
To reproduce all experiment and validation results:
```bash
# Execute full validation pipeline
python scripts/run_model_validation.py

# Re-run visual QA audit
# (Requires browser-automation environment; see visual_qa.py)
```

## Documentation Inventory
- **README.md:** Project high-level documentation.
- **docs/dashboard/README.md:** Dashboard architecture and rendering logic.
- **docs/dashboard/KPI_DICTIONARY.md:** Definitions for all dashboard metrics.
- **docs/dashboard/EXPLAINABILITY_AND_RAI.md:** Responsible AI framework and explainability disclosures.
- **docs/experiments/experiment_registry.csv:** Definitive log of all ML training runs.
