# CAMPUSPULSE AI — DATA LIMITATIONS

**Version:** 1.0  
**Date:** 2026-12-01  
**Project Root:** `F:\CampusPulse-AI`  

## 1. Fundamental Limitations

### 1.1 Cross-Sectional Survey Data
- **Limitation:** Dataset represents a single time-point snapshot; no longitudinal tracking of individual students
- **Impact:** Cannot establish temporal relationships or causal directions; observed correlations may be transient
- **Mitigation:** Acknowledge in all findings; avoid language implying "causes" or "results from over time"

### 1.2 Self-Reported Data
- **Limitation:** Stress_Level and Mental_Health_Score based on student self-reports, not clinical assessments
- **Impact:** Subjective measurement; different students may interpret scales differently; no clinical diagnosis validation
- **Mitigation:** Report as self-reported indicators; avoid clinical diagnosis claims; use descriptive language ("students reporting high stress" vs "patients with stress disorder")

### 1.3 Cross-Cultural Platform Confounding
- **Limitation:** "Most_Used_Platform" values have region-specific popularity (WeChat in China, LINE in Japan, etc.)
- **Impact:** Platform choice may correlate with cultural/regional factors that independently influence mental health outcomes, creating spurious associations
- **Mitigation:** Document as key limitation; avoid platform-specific causal claims; analyze with regional stratification where possible

### 1.4 No Exogenous Variables
- **Limitation:** No data on socioeconomic status, family environment, academic performance beyond study hours, sleep quality beyond duration, physical activity quality beyond duration
- **Impact:** Omitted variable bias; observed associations may be driven by unmeasured factors
- **Mitigation:** Restrict claims to observed variables only; explicitly note unmeasured confounders

### 1.5 No Clinical Validation
- **Limitation:** Mental_Health_Score and Stress_Level are not clinically validated instruments
- **Impact:** Scores should not be mapped to clinical diagnoses; no medical or therapeutic claims warranted
- **Mitigation:** Explicitly prohibit clinical diagnosis claims (see Responsible AI section); use "self-reported" and "indicative of" language only

## 2. Analytical Limitations

### 2.1 Correlation ≠ Causation
- **Limitation:** All observed relationships are correlational; no causal inference possible from this dataset alone
- **Impact:** Predictive models identify associations, not causes
- **Mitigation:** Never claim "X causes Y"; always "X is associated with Y"; use cautious language in all findings

### 2.2 Sample Representativeness
- **Limitation:** Sample collected by project owner Ryadul Islam Seam; may not represent all students globally
- **Impact:** Findings may not generalize to all student populations
- **Mitigation:** Acknowledge generalizability limitations; avoid overclaiming about "all students"

### 2.3 Small Number of Subgroups
- **Limitation:** Certain demographic subgroups (e.g., specific country/platform combinations) may have very few records
- **Impact:** Small-n analysis unreliable; aggregate carefully; suppress counts < 5
- **Mitigation:** Per governance policy, suppress or generalize subgroup sizes below threshold

### 2.4 Measurement Precision
- **Limitation:** Avg_Daily_Usage_Hours, Sleep_Hours_Per_Night, etc. are single-value self-reports, not objective measurements (e.g., screen time apps, actigraphy)
- **Impact:** Reporting bias; students may over/under-report usage
- **Mitigation:** Acknowledge self-report nature; avoid precise causal interpretations

## 3. Usage Restrictions (Mandatory)

### 3.1 Prohibited Claims
The following are **explicitly prohibited** and must not appear in any output, report, or publication:

- [ ] Clinical diagnosis of any student or student group
- [ ] Individual student mental-health screening results
- [ ] Institutional decisions about individual students based on model predictions
- [ ] Unsupported causal claims (e.g., "social media use causes depression")
- [ ] Public exposure of individual student records or identifiers
- [ ] Ranking or rating individual students based on Mental_Health_Score
- [ ] Predictive systems for student disciplinary action
- [ ] Claims of clinical validity or medical effectiveness

### 3.2 Permitted Usage
The following are **allowed** with appropriate caveats:

- [ ] Aggregate-level statistical insights (means, distributions, correlations)
- [ ] Exploratory data analysis at group level
- [ ] Predictive model development for research/educational insight (not deployment)
- [ ] Visualizations of aggregated data
- [ ] Documentation of dataset schema and quality metrics
- [ ] Reproducibility documentation for research purposes
- [ ] Responsible AI framework demonstration

### 3.3 Demographic Subgroup Evaluation
- **Policy:** Subgroup analysis is permitted at aggregate level only
- **Suppression Rule:** Any subgroup with fewer than 5 records must be suppressed or generalized (e.g., "students from several Asian countries" rather than "Chinese students")
- **Reporting:** When reporting subgroup findings, always include sample sizes
- **Privacy:** No identification of individual students through subgroup combinations

### 3.4 Proxy Variable Risks
- **Most_Used_Platform** may proxy for cultural background, socioeconomic status, or regional effects
- **Country** may proxy for educational system, language, or access patterns
- **Analysis:** Any platform or country-level findings must be qualified as associative and not causal
- **Documentation:** Proxy risks must be discussed in any publication or report

## 4. Reproducibility Limitations

### 4.1 Dataset Version
- **Limitation:** Exact Kaggle dataset version not tracked; only local CSV file available
- **Impact:** Different source version could yield slightly different results
- **Mitigation:** SHA256 checksum of local file documented; note in reproducibility section

### 4.2 Environment Portability
- **Limitation:** Dependencies installed in global Python 3.14.3; may not reproduce identically on other setups without replication
- **Impact:** Another machine may have different package versions or missing packages
- **Mitigation:** Dependency inventory documented in DEPENDENCY_AUDIT.md; requirements may be generated later

### 4.3 Random Seed Documentation
- **Limitation:** Not all prior experiments may have documented random seeds
- **Impact:** Non-reproducible results if seed not preserved
- **Mitigation:** All future experiments will document random_seed in experiment_registry.csv

## 5. Ethical Limitations

### 5.1 Student Privacy Priority
- **Core Principle:** Individual student privacy is paramount; no student-identifiable data in any output
- **Enforcement:** Aggregation threshold of n≥5 for any subgroup reporting; suppress smaller counts
- **Responsibility:** All project team members must adhere to privacy guidelines

### 5.2 Institutional Misuse Prevention
- **Core Principle:** Outputs must not be used for institutional decisions about individual students
- **Enforcement:** Clear documentation in all reports; governance review before any external dissemination
- **Responsibility:** Project lead responsible for ensuring compliance

### 5.3 No Clinical or Therapeutic Claims
- **Core Principle:** ML predictions do not substitute for clinical assessment or intervention
- **Enforcement:** Explicit prohibition in all documentation and publications
- **Responsibility:** All who reference findings must understand predictive models are for research insight only

## 6. Communications Guidance

### 6.1 Language Guidelines
- Use "students reporting" rather than "patients with"
- Use "associated with" rather than "causes"
- Use "indicative of" rather than "diagnostic of"
- Use "self-reported stress level" rather than "clinical stress diagnosis"
- Use "mental health score" rather than "mental health assessment"

### 6.2 Audience-Tailored Messaging
- **Researchers:** Acknowledge limitations; discuss generalizability threats; propose follow-up studies
- **Educators:** Focus on aggregate insights; avoid individual-level recommendations
- **Policy Makers:** Emphasize correlational findings; stress need for more research before policy decisions
- **General Public:** Use cautious language; no sensational claims; direct to original research for details

### 6.3 What Must NOT Be Said in Any Public Communication
- "This model predicts which students are depressed"
- "Students who use X platform have worse mental health"
- "Our algorithm can identify at-risk students"
- "Social media use causes poor mental health"
- "These students have mental health disorders"

### 6.3 What CAN Be Said
- "Our analysis found correlations between social media usage patterns and self-reported stress levels"
- "Students averaging >5 daily social media hours tended to report higher stress levels (aggregated data)"
- "Certain platforms are more commonly used by specific demographic groups (descriptive finding)"
- "This dataset provides a foundation for future research on student digital wellbeing"
- "Predictive models achieved X accuracy in cross-validation, but cannot diagnose clinical conditions"

## 7. Version History

| Version | Date | Author | Changes |
|---|---|---|---|
| 1.0 | 2026-12-01 | Project Initiation | Initial data limitations documentation for Phase 1A |

---