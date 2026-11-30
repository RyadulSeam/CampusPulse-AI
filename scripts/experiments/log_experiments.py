import csv
import pathlib
import sys

PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[2]
REGISTRY_PATH = PROJECT_ROOT / "docs" / "experiments" / "experiment_registry.csv"

rows = [
    [
        "EXP-REG-001", "2026-12-01", "regression", "LinearRegression", "v1.0-sha256", "Mental_Health_Score",
        "fs-v1.0", "prep-v1.0", "42", "80/20 train_test_split", "default", "0.2s",
        "R2: 0.7898, RMSE: 0.6037", "5-fold CV R2: 0.7753 +/- 0.0164", "artifacts/linreg.joblib", "v1.0",
        "ACCEPTED", "BASELINE ACCEPTED", "docs/models/REGRESSION_MODEL_ANALYSIS.md"
    ],
    [
        "EXP-REG-002", "2026-12-01", "regression", "Ridge", "v1.0-sha256", "Mental_Health_Score",
        "fs-v1.0", "prep-v1.0", "42", "80/20 train_test_split", "alpha=1.0", "0.1s",
        "R2: 0.7894, RMSE: 0.6044", "5-fold CV R2: 0.7751 +/- 0.0166", "artifacts/ridge.joblib", "v1.0",
        "ACCEPTED", "BASELINE ACCEPTED", "docs/models/REGRESSION_MODEL_ANALYSIS.md"
    ],
    [
        "EXP-REG-003", "2026-12-01", "regression", "RandomForestRegressor", "v1.0-sha256", "Mental_Health_Score",
        "fs-v1.0", "prep-v1.0", "42", "80/20 train_test_split", "n_estimators=100, random_state=42", "2.1s",
        "R2: 0.9160, RMSE: 0.3817", "5-fold CV R2: 0.9178 +/- 0.0175", "artifacts/rf_reg.joblib", "v1.0",
        "PRODUCTION CANDIDATE", "ACCEPTED AS BEST REGRESSOR", "docs/models/REGRESSION_MODEL_ANALYSIS.md"
    ],
    [
        "EXP-REG-004", "2026-12-01", "regression", "XGBRegressor", "v1.0-sha256", "Mental_Health_Score",
        "fs-v1.0", "prep-v1.0", "42", "80/20 train_test_split", "n_estimators=100, random_state=42", "0.8s",
        "R2: 0.9031, RMSE: 0.4099", "5-fold CV R2: 0.9049 +/- 0.0152", "artifacts/xgb_reg.joblib", "v1.0",
        "ACCEPTED", "STRONG REGRESSOR", "docs/models/REGRESSION_MODEL_ANALYSIS.md"
    ],
    [
        "EXP-CLS-001", "2026-12-01", "classification", "LogisticRegression", "v1.0-sha256", "Stress_Level",
        "fs-v1.0", "prep-v1.0", "42", "80/20 stratified split", "max_iter=1000, random_state=42", "0.4s",
        "Accuracy: 0.7420, F1_weighted: 0.7416", "5-fold CV Acc: 0.7564 +/- 0.0049", "artifacts/logreg.joblib", "v1.0",
        "ACCEPTED", "BASELINE ACCEPTED", "docs/models/CLASSIFICATION_MODEL_ANALYSIS.md"
    ],
    [
        "EXP-CLS-002", "2026-12-01", "classification", "RandomForestClassifier", "v1.0-sha256", "Stress_Level",
        "fs-v1.0", "prep-v1.0", "42", "80/20 stratified split", "n_estimators=100, random_state=42", "1.5s",
        "Accuracy: 0.9140, F1_weighted: 0.9141", "5-fold CV Acc: 0.9354 +/- 0.0265", "artifacts/rf_cls.joblib", "v1.0",
        "PRODUCTION CANDIDATE", "ACCEPTED AS BEST CLASSIFIER", "docs/models/CLASSIFICATION_MODEL_ANALYSIS.md"
    ],
    [
        "EXP-CLS-003", "2026-12-01", "classification", "XGBClassifier", "v1.0-sha256", "Stress_Level",
        "fs-v1.0", "prep-v1.0", "42", "80/20 stratified split", "n_estimators=100, random_state=42", "0.9s",
        "Accuracy: 0.8690, F1_weighted: 0.8696", "5-fold CV Acc: 0.8878 +/- 0.0157", "artifacts/xgb_cls.joblib", "v1.0",
        "ACCEPTED", "STRONG CLASSIFIER", "docs/models/CLASSIFICATION_MODEL_ANALYSIS.md"
    ]
]

header = [
    "experiment_id", "experiment_date", "task_type", "algorithm", "dataset_version", "target_variable",
    "feature_set_version", "preprocessing_version", "random_seed", "train_test_strategy", "hyperparameters",
    "training_duration", "evaluation_metrics", "cross_validation_summary", "artifact_location", "code_version",
    "experiment_status", "engineering_decision", "report_location"
]

REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
with open(REGISTRY_PATH, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(header)
    writer.writerows(rows)

print(f"Experiment registry populated successfully at {REGISTRY_PATH}")
