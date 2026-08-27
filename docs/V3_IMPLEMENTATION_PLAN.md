# Opportunity Hub CV Screener v3.0 - Implementation Plan

## Overview
This document outlines the execution roadmap for building Opportunity Hub CV Screener v3.0.0 (`v3-corporate-screening` branch).

## Key Implementation Phases

### Phase 1: Architecture & Documentation
- Define system architecture (`docs/V3_ARCHITECTURE.md`).
- Document implementation plan (`docs/V3_IMPLEMENTATION_PLAN.md`).
- Document scoring & evidence methodology (`docs/V3_METHODOLOGY.md`).
- Document known engine limitations (`docs/V3_LIMITATIONS.md`).

### Phase 2: Core Infrastructure & Persistence
- Configuration module (`config/settings.py`) with customizable weights and threshold tiers.
- Authentication service (`services/auth_service.py`) supporting bcrypt password hashing, session tokens, and admin setup (`ADMIN_USERNAME`, `ADMIN_PASSWORD`).
- SQLite Database service (`services/db_service.py`) for intermediate batch progress, candidate persistence, criteria tracking, and failure recovery.

### Phase 3: Extraction, Intelligence & Scoring Engines
- Document Extraction (`services/extraction_service.py`): PDF (PyMuPDF / pypdf), DOCX, TXT, ZIP with SHA-256 duplicate detection and scanned PDF detection.
- JD Intelligence (`services/jd_service.py`): Structured requirement extraction (Required, Preferred, Knockout), synonym dictionary (e.g. Meta Ads, GA4, Excel), and human review criteria state.
- CV Structuring & Anonymization (`services/cv_service.py`): Work history, skills, certifications, education extraction, and anonymized Candidate ID mapping (`CAND-001`).
- Experience Engine (`services/experience_engine.py`): Employment date range extraction, non-overlapping total experience calculation.
- Deterministic Matching Engine (`services/matching_engine.py`): Requirement-by-requirement evidence level mapping, knockout evaluation, confidence score, and deterministic weighted point calculation.
- Ranking Engine (`services/ranking_service.py`): Match tier assignment (Strong, Good, Review, Weak), strengths/gaps synthesis, and Candidate Audit table formatting.

### Phase 4: Corporate Report Generation & Security
- 7-Sheet Corporate Excel Generator (`reports/excel_report.py`) with openpyxl (Executive Ranking, Candidate Audit, JD Requirements, Diagnostics, Processing Issues, Methodology, Scoring Config).
- Responsive HTML Report Generator (`reports/html_report.py`) with print CSS and corporate design visual system.
- Professional PDF Report Generator (`reports/pdf_report.py`) with ReportLab, page numbering, repeated table headers, and headers/footers.
- Report Protection Layer (`reports/report_protector.py`) offering pypdf PDF encryption and pyzipper AES-256 encrypted ZIP report bundles.

### Phase 5: Synthetic Golden Dataset & Automated Test Suite
- Lagos General Medical Practitioner (GMP) Job Description fixture (`tests/fixtures/lagos_gmp_jd.txt`).
- 50 synthetic Lagos GMP candidate CVs (`tests/fixtures/cvs/`) in PDF, DOCX, TXT format with varied candidate profiles.
- Edge case fixtures: duplicate file, corrupt file, empty file, unsupported file type, password-protected PDF, scanned PDF, 50-CV ZIP batch.
- Comprehensive pytest test suite (`tests/`).

### Phase 6: Streamlit Corporate User Interface
- Login & Admin Setup interface (`app.py`).
- Human Criteria Review step before batch processing.
- Batch processing with real-time progress feedback and failure isolation.
- Interactive Ranking & Audit table with Anonymization Mode toggle.
- Secure report download controls.

### Phase 7: Verification & Quality Gate
- Full `pytest` execution.
- Code compilation (`python -m compileall .`).
- End-to-end 50-CV batch run & visual inspection of generated reports.
- Summary verification report.
