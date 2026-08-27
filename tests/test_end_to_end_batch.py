import os
import glob
import pytest
from services.extraction_service import ExtractionService
from services.jd_service import JDService
from services.cv_service import CVService
from services.matching_engine import MatchingEngine
from services.ranking_service import RankingService
from services.db_service import DatabaseService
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
    all_files = sorted(glob.glob(os.path.join(cv_dir, "*")))
    assert len(all_files) >= 54 # 50 primary + 4 edge cases

    batch_id = "BATCH-E2E-TEST"
    db.create_batch(batch_id, jd_text, orig_reqs, approved_reqs, len(all_files))

    seen_hashes = {}
    processed_candidates = []
    unique_successful_count = 0
    failed_count = 0
    duplicate_count = 0

    # 2. Run Batch Processing Engine
    for i, filepath in enumerate(all_files, start=1):
        filename = os.path.basename(filepath)
        with open(filepath, "rb") as f:
            content = f.read()

        ext_res = ExtractionService.extract_document(filename, content)
        f_hash = ext_res["file_hash"]

        is_dup = False
        orig_filename = None
        if f_hash in seen_hashes:
            is_dup = True
            orig_filename = seen_hashes[f_hash]
            duplicate_count += 1
            db.add_processing_issue(batch_id, filename, "DUPLICATE_FILE", f"Exact SHA-256 duplicate of original file '{orig_filename}'")
        else:
            seen_hashes[f_hash] = filename

        if ext_res["extraction_status"] == "FAILED":
            failed_count += 1
            db.add_processing_issue(batch_id, filename, "EXTRACTION_FAILURE", ext_res.get("error_reason", "Failed"))
            cand_entry = {
                "candidate_id": f"CAND-{i:03d}",
                "batch_id": batch_id,
                "filename": filename,
                "file_hash": f_hash,
                "file_type": ext_res["file_type"],
                "extraction_status": "FAILED",
                "error_reason": ext_res.get("error_reason"),
                "overall_score": 0.0,
                "knockout_failed": True,
                "is_duplicate": is_dup,
                "duplicate_of": orig_filename
            }
        elif is_dup:
            cand_entry = {
                "candidate_id": f"CAND-{i:03d}",
                "batch_id": batch_id,
                "filename": filename,
                "file_hash": f_hash,
                "file_type": ext_res["file_type"],
                "extraction_status": "DUPLICATE",
                "error_reason": f"Exact duplicate of '{orig_filename}'",
                "overall_score": 0.0,
                "knockout_failed": False,
                "is_duplicate": True,
                "duplicate_of": orig_filename
            }
        else:
            unique_successful_count += 1
            parsed_cv = CVService.parse_cv(ext_res["extracted_text"])
            eval_res = MatchingEngine.evaluate_candidate(parsed_cv, approved_reqs)
            cand_entry = {
                "candidate_id": f"CAND-{i:03d}",
                "batch_id": batch_id,
                "filename": filename,
                "file_hash": f_hash,
                "file_type": ext_res["file_type"],
                "extraction_status": ext_res["extraction_status"],
                "error_reason": ext_res.get("error_reason"),
                "parsed_data": parsed_cv,
                "evaluation_data": eval_res,
                "overall_score": eval_res["overall_score"],
                "knockout_failed": eval_res["knockout_failed"],
                "is_duplicate": False,
                "duplicate_of": None
            }

        db.save_candidate_result(cand_entry)
        processed_candidates.append(cand_entry)

    # 3. Final Candidate Ranking
    ranked_cands = RankingService.rank_candidates(processed_candidates)
    for c in ranked_cands:
        db.save_candidate_result(c)

    db.update_batch_progress(batch_id, unique_successful_count, failed_count, duplicate_count, 0, 'COMPLETED')

    # 4. Reconciliation Assertions
    batch_info = db.get_batch(batch_id)
    retrieved_cands = db.get_batch_candidates(batch_id, include_duplicates=False)
    all_retrieved_cands = db.get_batch_candidates(batch_id, include_duplicates=True)
    issues = db.get_processing_issues(batch_id)

    assert batch_info["total_files"] == len(all_files)
    assert len(retrieved_cands) == unique_successful_count + failed_count
    assert duplicate_count >= 1
    assert failed_count >= 2 # Corrupt & unsupported files
    assert len(issues) >= 3

    # Total Reconciliation check: All candidates recorded = Total Submitted
    assert len(all_retrieved_cands) == len(all_files)

    # 5. Report Generation Check
    excel_bytes = ExcelReportGenerator.generate_report(batch_info, retrieved_cands)
    html_str = HTMLReportGenerator.generate_report(batch_info, retrieved_cands)
    pdf_bytes = PDFReportGenerator.generate_report(batch_info, retrieved_cands)

    assert len(excel_bytes) > 2000
    assert "Opportunity Hub" in html_str
    assert len(pdf_bytes) > 2000
