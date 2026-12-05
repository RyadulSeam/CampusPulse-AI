# Dataset Provenance and Governance

## 1. Dataset Overview & Publication Scope

**Dataset File:** `data/raw/Student Social Media And Mental Health Impact.csv`
- **Size & Checksum:** `398,996` bytes, SHA-256 `32b542a497c39389735710fb4e2f43bdf444af5d9bacde6289801d201b6bebd3`
- **Dimensions:** `5,000` rows × `13` columns (`0` nulls; no student name, email, phone, or ID columns)
- **Repository Inclusion:** Preserved and tracked directly in standard Git (**not** Git LFS) for inclusion in the project's public release per explicit owner decision.

## 2. Provenance Evidence & Documentation Limits

- **Documented Conflicting Notes:** Prior historical project notes contain differing descriptions of dataset origin:
  - Early Phase 0/1 notes attributed dataset collection locally to the repository owner;
  - `docs/data/DATA_LIMITATIONS.md` (§4.1) records *"Exact Kaggle dataset version not tracked; only local CSV file available"*;
  - `docs/responsible_ai/MODEL_CARD.md` describes the records as anonymized/synthetic student survey data.
- **Unverified Metadata Excluded from Claims:** No standalone third-party license file, upstream Kaggle URL, participant consent artifact, or IRB protocol document is attached inside this repository. Accordingly, this documentation states only verifiable file characteristics and refrains from claiming IRB oversight, participant consent records, or third-party licensing terms without external evidence.

## 3. Code & Dataset Licensing Distinction

- **Software & Documentation:** Provided under the MIT License (`pyproject.toml`).
- **Raw CSV Dataset:** Retained as tracked project data for reproducible analytics, testing, and research demonstrations alongside the codebase. Because third-party license metadata is not attached in-repo, no synthetic or external license warranty is fabricated here.

## 4. Privacy & Responsible AI Controls

- **Aggregate-Only Analytics:** API (`/aggregate/stats`) and Streamlit dashboard pages expose aggregate cohort statistics only (`docs/governance/RESPONSIBLE_AI.md`).
- **Privacy Suppression:** Cohort suppression (`MIN_COHORT_SIZE = 5`) and complementary suppression apply across API responses and demographic fairness evaluations.
- **Prohibited Uses:** Individual student screening, ranking, clinical diagnosis, or causal attribution from observational correlations remain strictly prohibited.
