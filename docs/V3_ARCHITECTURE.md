# Opportunity Hub CV Screener v3.0 - Architecture

## System Overview
Opportunity Hub CV Screener v3.0.0 is an enterprise-grade Corporate CV Screening, Candidate Ranking, and Evidence Audit System. It provides evidence-based, traceable, deterministic CV analysis for high-volume recruitment engagements.

## Core Architectural Principles
1. **Traceable & Auditable**: Every candidate score is explicitly linked from JD Requirement -> Category -> Weight -> CV Evidence -> Evidence Strength -> Earned Points -> Aggregate Score.
2. **Deterministic Baseline**: Base screening pipeline operates 100% offline without requiring paid third-party AI APIs. Optional LLM integrations serve strictly as supplementary structured extractions.
3. **Decoupled UI & Engine**: The core processing and matching engine operates independently from Streamlit, using an intermediate SQLite persistence store.
4. **Privacy & Anonymization**: Built-in candidate identity masking (Identified Mode vs Anonymized Mode `CAND-XXX`) to eliminate unconscious bias during evaluation.
5. **Secure Authentication & Export Protection**: Session-based bcrypt authentication for application access, coupled with genuine PDF encryption and pyzipper AES-256 encrypted ZIP report bundling.

## System Pipeline Architecture

```
[ Upload JD & CVs ]
         │
         ▼
[ Document Extraction Service ] (PyMuPDF / pypdf / python-docx / UTF-8 TXT / SHA-256 Duplicate Check)
         │
         ▼
[ JD Intelligence Engine ] (Deterministic Clause Extraction, Requirement Categorization & Synonym Normalization)
         │
         ▼
[ Human Criteria Review UI ] (Recruiter edits/approves weights, knockouts, and requirement categories)
         │
         ▼
[ CV Intelligence & Experience Engine ] (Work history extraction, Non-overlapping date range calculation)
         │
         ▼
[ Evidence & Matching Engine ] (Requirement-by-requirement evidence extraction, Level & Points assignment)
         │
         ▼
[ Knockout & Ranking Engine ] (Knockout enforcement, Tier classification: Strong/Good/Review/Weak)
         │
         ▼
[ SQLite Intermediate Persistence ] (Incremental batch progress, status tracking & failure isolation)
         │
         ▼
[ Report Generation Engine ] (7-Sheet Corporate Excel via openpyxl, Responsive HTML, ReportLab PDF & AES ZIP)
```

## Module Structure
- `config/settings.py`: Global configuration, scoring weights, batch limits, and thresholds.
- `services/auth_service.py`: Authentication, bcrypt password hashing, session tokens, admin setup.
- `services/db_service.py`: SQLite database schema, batch status tracking, candidate audit persistence.
- `services/extraction_service.py`: Multi-format text extraction (PDF, DOCX, TXT, ZIP) with scanned PDF detection and file hashing.
- `services/jd_service.py`: Structured JD requirement parsing, taxonomy mapping, synonym dictionary, human review manager.
- `services/cv_service.py`: Candidate profile structuring, skill/cert/education extraction, anonymization masking.
- `services/experience_engine.py`: Date parsing, overlapping employment deduplication, net experience calculation.
- `services/matching_engine.py`: Deterministic evidence matcher, scoring rules, knockout evaluation.
- `services/ranking_service.py`: Candidate ranking, tier assignment, strengths & gaps synthesis.
- `reports/`: Excel, HTML, PDF report generators and AES export encryption wrappers.
- `app.py`: Streamlit corporate frontend interface.
