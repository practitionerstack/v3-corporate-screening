import os
import glob
import pytest
from services.db_service import DatabaseService
from services.jd_service import JDService
from services.batch_processing_service import BatchProcessingService
from reports.excel_report import ExcelReportGenerator
from reports.html_report import HTMLReportGenerator
from reports.pdf_report import PDFReportGenerator

def test_genuine_end_to_end_batch(tmp_path):
    if hasattr(tmp_path, "path"):
        db_path = os.path.join(tmp_path.path, "e2e_batch.db")
    elif isinstance(tmp_path, str):
        db_path = os.path.join(tmp_path, "e2e_batch.db")
    else:
        db_path = str(tmp_path / "e2e_batch.db")

    db = DatabaseService(db_path)
    batch_service = BatchProcessingService(db)

    # 1. Create Batch with JD
    jd_path = "tests/fixtures/lagos_gmp_jd.txt"
    with open(jd_path, "r", encoding="utf-8") as f:
        jd_text = f.read()

    orig_reqs = JDService.extract_requirements(jd_text)
    approved_reqs = list(orig_reqs)

    # Promote MDCN requirement to KNOCKOUT
    for r in approved_reqs:
        if "mdcn" in r["name"].lower() or "license" in r["name"].lower():
            r["category"] = "KNOCKOUT"
            r["weight"] = 5.0

    cv_dir = "tests/fixtures/cvs"
    all_filepaths = sorted(glob.glob(os.path.join(cv_dir, "*")))
    assert len(all_filepaths) >= 54 # 50 primary + 4 edge cases

    files_payload = []
    for fp in all_filepaths:
        with open(fp, "rb") as f:
            files_payload.append({"filename": os.path.basename(fp), "file_bytes": f.read()})

    batch_id = "BATCH-E2E-TEST"
    batch_service.initialize_batch(batch_id, jd_text, orig_reqs, approved_reqs, files_payload)

    # 2. Run Batch Processing Engine via Central Service in true chunks of 20
    chunk1_res = batch_service.process_next_chunk(batch_id, chunk_size=20)
    assert chunk1_res["completed"] == 20
    assert chunk1_res["pending"] == len(all_filepaths) - 21 # 20 completed + 1 duplicate pre-flagged
    assert chunk1_res["status"] == "PROCESSING"

    # Process remaining chunks until completed
    summary = batch_service.process_entire_batch(batch_id, chunk_size=20)
    assert summary["status"] == "COMPLETED"
    assert summary["pending"] == 0

    # 3. Reconciliation Assertions
    batch_info = db.get_batch(batch_id)
    retrieved_cands = db.get_batch_candidates(batch_id, include_duplicates=False)
    all_retrieved_cands = db.get_batch_candidates(batch_id, include_duplicates=True)
    issues = db.get_processing_issues(batch_id)

    assert summary["total_submitted"] == len(all_filepaths)
    assert summary["duplicates"] >= 1
    assert summary["failed"] >= 2 # Corrupt & unsupported files
    assert len(issues) >= 3

    # Total Reconciliation check: All candidates recorded = Total Submitted
    assert len(all_retrieved_cands) == len(all_filepaths)

    # 4. Report Generation Check
    excel_bytes = ExcelReportGenerator.generate_report(batch_info, retrieved_cands)
    html_str = HTMLReportGenerator.generate_report(batch_info, retrieved_cands)
    pdf_bytes = PDFReportGenerator.generate_report(batch_info, retrieved_cands)

    assert len(excel_bytes) > 2000
    assert "Opportunity Hub" in html_str
    assert len(pdf_bytes) > 2000
