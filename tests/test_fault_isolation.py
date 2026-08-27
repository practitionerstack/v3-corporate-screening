import os
import tempfile
import pytest

from services.db_service import DatabaseService
from services.batch_processing_service import BatchProcessingService

def test_per_candidate_fault_isolation():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "fault_isolation.db")
        db = DatabaseService(db_path)
        batch_service = BatchProcessingService(db)

        # Batch with 5 candidates
        files = [
            {"filename": f"candidate_{i}.txt", "file_bytes": f"Dr. Candidate {i} MBBS MDCN Lagos".encode()}
            for i in range(1, 6)
        ]

        batch_id = "BATCH-FAULT-TEST"
        batch_service.initialize_batch(batch_id, "Lagos GMP Job Description", [], [], files)

        # Monkeypatch CVService.parse_cv to raise unexpected exception for candidate 3
        from services import cv_service
        original_parse_cv = cv_service.CVService.parse_cv

        def faulty_parse_cv(text):
            if "Candidate 3" in text:
                raise RuntimeError("Simulated unexpected parsing crash on candidate 3!")
            return original_parse_cv(text)

        cv_service.CVService.parse_cv = faulty_parse_cv

        try:
            summary = batch_service.process_entire_batch(batch_id, chunk_size=10)
        finally:
            cv_service.CVService.parse_cv = original_parse_cv

        # RECONCILIATION & FAULT ISOLATION ASSERTIONS
        assert summary["status"] == "COMPLETED"
        assert summary["total_submitted"] == 5
        assert summary["completed"] == 4
        assert summary["failed"] == 1
        assert summary["pending"] == 0

        # Verify candidate 3 is marked FAILED in database and issues recorded
        candidates = db.get_batch_candidates(batch_id, include_duplicates=True)
        cand3 = next(c for c in candidates if "candidate_3" in c["filename"])
        assert cand3["extraction_status"] == "FAILED"
        assert "Simulated unexpected parsing crash" in cand3["error_reason"]

        issues = db.get_processing_issues(batch_id)
        assert len(issues) == 1
        assert issues[0]["issue_type"] == "UNEXPECTED_EXCEPTION"
        assert "candidate_3" in issues[0]["filename"]
