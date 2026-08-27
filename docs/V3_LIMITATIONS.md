# Opportunity Hub CV Screener v3.0 - System Limitations & Scope Boundary

## Executive Disclaimer
**FINAL HIRING DECISIONS MUST REMAIN WITH THE EMPLOYER / HUMAN RECRUITER.**

The Opportunity Hub CV Screener v3.0 is a decision-support and candidate ranking tool. It does not perform autonomous hiring, candidate selection, or candidate rejection.

## Technical & Engine Limitations

### 1. Absence of Evidence vs. Lack of Capability
Candidate scoring is strictly based on text extracted from submitted CV documents. If a candidate possesses a skill or credential but omits it from their CV, the system will mark the requirement as **Not Demonstrated**. Recruiters must independently verify candidate qualifications.

### 2. Scanned / Image-Only PDFs
The primary deterministic PDF extraction engine relies on text layer extraction via PyMuPDF/pypdf. While image/scanned PDFs are detected and flagged with appropriate warnings, text extraction from non-OCR scanned images is limited unless an OCR preprocessing pipeline or vision LLM is enabled.

### 3. Date Ambiguity in Experience Calculation
When employment dates on a CV list only years (e.g. `2020 - 2022`) rather than months, experience calculations assume standard calendar ranges but flag the confidence rating as lower (`0.6-0.8`).

### 4. Deterministic Synonym Dictionary Scope
In pure offline/deterministic mode, synonym matching relies on built-in domain dictionaries (e.g., medical, tech, general business synonyms). Contextual nuances outside the dictionary require recruiter review or optional LLM extraction.

### 5. Tested Batch Size & Performance Capacity
- **Tested & Verified Capacity**: 50–100 CVs per batch in local single-process execution.
- **Architectural Scalability**: The system decouples processing logic from UI using SQLite intermediate storage. However, batch sizes above 1,000 CVs require multi-threaded background queues (such as Celery/Redis) in production enterprise deployments.

### 6. Non-Discrimination Safeguard
The screening system explicitly ignores protected characteristics including ethnicity, race, religion, gender, age, marital status, and political affiliation. Anonymized Screening Mode (`CAND-XXX`) is available to eliminate identity bias.
