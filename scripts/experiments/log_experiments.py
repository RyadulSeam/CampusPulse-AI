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
    ],
    # Stage 4: Validation & Model Selection
    [
        "EXP-REG-005", "2026-12-01", "regression", "DummyRegressor", "v1.0-sha256", "Mental_Health_Score",
        "fs-v1.0", "prep-v1.0", "42", "80/20 train_test_split", "strategy=mean", "0.1s",
        "R2: -0.0000, RMSE: 1.3169", "5-fold CV R2: -0.0018 +/- 0.0010", "N/A (baseline)", "v1.0",
        "ACCEPTED", "DUMMY BASELINE", "reports/model_validation/validation_strategy.md"
    ],
    [
        "EXP-REG-006", "2026-12-01", "regression", "ExtraTreesRegressor", "v1.0-sha256", "Mental_Health_Score",
        "fs-v1.0", "prep-v1.0", "42", "80/20 train_test_split", "n_estimators=100, max_depth=None, random_state=42", "1.8s",
        "R2: 0.9435, RMSE: 0.3129", "5-fold CV R2: 0.9249 +/- 0.0071", "reports/model_validation/results/regression_results.json", "v1.0",
        "ACCEPTED", "STRONG REGRESSOR", "reports/model_validation/regression_model_card.md"
    ],
    [
        "EXP-REG-007", "2026-12-01", "regression", "HistGradientBoostingRegressor", "v1.0-sha256", "Mental_Health_Score",
        "fs-v1.0", "prep-v1.0", "42", "80/20 train_test_split", "max_iter=100, random_state=42", "0.7s",
        "R2: 0.8854, RMSE: 0.4458", "5-fold CV R2: 0.8694 +/- 0.0069", "reports/model_validation/results/regression_results.json", "v1.0",
        "ACCEPTED", "STRONG REGRESSOR", "reports/model_validation/regression_model_card.md"
    ],
    [
        "EXP-REG-008", "2026-12-01", "regression", "ExtraTreesRegressor (Optimized)", "v1.0-sha256", "Mental_Health_Score",
        "fs-v1.0", "prep-v1.0", "42", "80/20 train_test_split", "n_estimators=200, max_depth=None, min_samples_leaf=1, min_samples_split=2", "3.2s",
        "R2: 0.9437, RMSE: 0.3113", "5-fold CV R2: 0.9259 +/- 0.0051", "models/extra_trees_regressor.joblib", "v1.0",
        "PRODUCTION CANDIDATE", "ACCEPTED AS BEST REGRESSOR (OPTIMIZED)", "reports/model_validation/regression_model_card.md"
    ],
    [
        "EXP-CLS-004", "2026-12-01", "classification", "DummyClassifier", "v1.0-sha256", "Stress_Level",
        "fs-v1.0", "prep-v1.0", "42", "80/20 stratified split", "strategy=most_frequent", "0.1s",
        "Accuracy: 0.3240, F1_weighted: 0.1586", "5-fold CV Acc: 0.3243 +/- 0.0006", "N/A (baseline)", "v1.0",
        "ACCEPTED", "DUMMY BASELINE", "reports/model_validation/validation_strategy.md"
    ],
    [
        "EXP-CLS-005", "2026-12-01", "classification", "ExtraTreesClassifier", "v1.0-sha256", "Stress_Level",
        "fs-v1.0", "prep-v1.0", "42", "80/20 stratified split", "n_estimators=100, max_depth=None, random_state=42", "1.6s",
        "Accuracy: 0.9480, F1_weighted: 0.9481", "5-fold CV Acc: 0.9128 +/- 0.0065", "reports/model_validation/results/classification_results.json", "v1.0",
        "ACCEPTED", "STRONG CLASSIFIER", "reports/model_validation/classification_model_card.md"
    ],
    [
        "EXP-CLS-006", "2026-12-01", "classification", "HistGradientBoostingClassifier", "v1.0-sha256", "Stress_Level",
        "fs-v1.0", "prep-v1.0", "42", "80/20 stratified split", "max_iter=100, random_state=42", "0.6s",
        "Accuracy: 0.8840, F1_weighted: 0.8844", "5-fold CV Acc: 0.8580 +/- 0.0092", "reports/model_validation/results/classification_results.json", "v1.0",
        "ACCEPTED", "STRONG CLASSIFIER", "reports/model_validation/classification_model_card.md"
    ],
    [
        "EXP-CLS-007", "2026-12-01", "classification", "ExtraTreesClassifier (Optimized)", "v1.0-sha256", "Stress_Level",
        "fs-v1.0", "prep-v1.0", "42", "80/20 stratified split", "n_estimators=200, max_depth=None, min_samples_split=2, class_weight=balanced", "3.1s",
        "Accuracy: 0.9500, F1_weighted: 0.9481", "5-fold CV Acc: 0.9143 +/- 0.0072", "models/extra_trees_classifier.joblib", "v1.0",
        "PRODUCTION CANDIDATE", "ACCEPTED AS BEST CLASSIFIER (OPTIMIZED)", "reports/model_validation/classification_model_card.md"
    ],
    # Stage 5: Explainability & Responsible AI
    [
        "EXP-EXP-001", "2026-12-01", "explainability", "SHAP TreeExplainer", "v1.0-sha256",
        "Mental_Health_Score / Stress_Level", "fs-v1.0", "prep-v1.0", "42",
        "80/20 train_test_split", "feature_perturbation=interventional, model_output=all, background_samples=20, explanation_samples=200",
        "0.5s", "Global feature importance via mean(|SHAP|); 4 feature interaction pairs analyzed",
        "N/A (aggregate-only explainability)", "docs/responsible_ai/EXPLAINABILITY_REPORT.md", "v1.0",
        "ACCEPTED", "STAGE 5 EXPLAINABILITY INTEGRATED", "docs/responsible_ai/EXPLAINABILITY_REPORT.md"
    ],
    [
        "EXP-FAIR-001", "2026-12-01", "fairness", "Aggregate subgroup analysis", "v1.0-sha256",
        "Mental_Health_Score / Stress_Level", "fs-v1.0", "prep-v1.0", "42",
        "80/20 train_test_split", "suppression_threshold=5, complementary_suppression=L1",
        "0.3s", "R2/RMSE/MAE per demographic group; Accuracy/F1 per demographic group",
        "N/A (aggregate-only fairness)", "docs/responsible_ai/FAIRNESS_ASSESSMENT.md", "v1.0",
        "ACCEPTED", "STAGE 5 FAIRNESS ASSESSMENT COMPLETE", "docs/responsible_ai/FAIRNESS_ASSESSMENT.md"
    ],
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
