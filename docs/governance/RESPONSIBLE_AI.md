# CAMPUSPULSE AI — RESPONSIBLE AI FRAMEWORK

**Version:** 1.0  
**Date:** 2026-12-01  
**Project Root:** `F:\CampusPulse-AI`  

## 1. Core Principles

CampusPulse AI is a Student Digital Wellbeing Intelligence Platform designed for aggregate exploratory analysis and educational research. Because this project deals with student mental health and social media usage, adherence to rigorous ethical, privacy, and responsible AI standards is mandatory.

## 2. Explicit Prohibitions

The following actions and claims are **strictly prohibited** across all phases of the project, including code, documentation, reports, visualizations, and communications:

1. **Clinical Diagnosis Claims:** Never claim or imply that any model, prediction, or analysis constitutes a clinical diagnosis of mental health conditions (e.g., depression, anxiety disorders).
2. **Individual Student Screening:** Never use models to screen, flag, or evaluate individual students for mental health interventions or risk assessment.
3. **Institutional Decisions:** Never use model outputs to inform institutional decisions about individual students (e.g., admissions, disciplinary action, academic tracking, counseling assignment).
4. **Unsupported Causal Claims:** Never claim causal relationships from observational correlational data (e.g., "social media usage causes depression"). Always use associative language ("usage is correlated with reported stress").
5. **Individual Record Exposure:** Never expose individual student records, identifiers, or unaggregated row data in any report, dashboard, or publication.
6. **Student Ranking / Rating:** Never rank or rate individual students based on `Mental_Health_Score` or `Stress_Level`.
7. **Medical Effectiveness Claims:** Never claim clinical validity, medical efficacy, or therapeutic benefit for predictive models.

## 3. Permitted Uses

The following uses are **authorized and encouraged**:

1. **Aggregate Statistical Insights:** Analyzing population-level correlations between social media usage patterns and self-reported mental health metrics.
2. **Exploratory Data Analysis:** Investigating demographic distributions, usage trends, and lifestyle factors at an aggregate group level.
3. **Research-Only Predictive Modeling:** Developing regression and classification models to understand feature importance and predictive capability, strictly for academic/educational research.
4. **Educational Visualizations:** Displaying aggregated charts and summary statistics to inform digital wellbeing awareness.
5. **Methodological Documentation:** Documenting ML engineering practices, reproducibility standards, and data quality frameworks.

## 4. Demographic Subgroup Evaluation and Fairness

- **Subgroup Analysis:** When evaluating model performance across demographic groups (Gender, Academic_Level, Country), analyses must be conducted at an aggregate level.
- **Suppression Threshold:** Any demographic subgroup with fewer than `n = 5` records must be suppressed or generalized to prevent re-identification and unreliable statistics.
- **Bias Monitoring:** Evaluate models for disparate error rates across demographic subgroups to ensure predictive models do not exhibit systemic bias against protected or minority groups.

## 5. Proxy Variable Awareness

- **Platform Confounding:** Features such as `Most_Used_Platform` and `Country` may act as proxies for cultural background, socioeconomic status, or regional infrastructure.
- **Mitigation:** Document proxy risks in `DATA_LIMITATIONS.md`. Ensure that platform-level findings are qualified as associative rather than cultural or biological imperatives.

## 6. Model Card and Transparency Requirements

- Every experimental model must be accompanied by a model documentation record following `MODEL_DOCUMENTATION_TEMPLATE.md`.
- Model cards and reports must explicitly state model limitations, training data provenance, evaluation metrics, and failure modes.

## 7. Version History

| Version | Date | Author | Changes |
|---|---|---|---|
| 1.0 | 2026-12-01 | Project Initiation | Initial Responsible AI framework for Phase 1A |

---
