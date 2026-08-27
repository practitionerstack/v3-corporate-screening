import os
import glob
import tempfile
import pytest

from services.db_service import DatabaseService
from services.jd_service import JDService
from services.batch_processing_service import BatchProcessingService

def test_sqlite_restart_resume_chunking():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "restart_resume_test.db")

        # STEP 1: Initialize batch
        db1 = DatabaseService(db_path)
        batch_service1 = BatchProcessingService(db1)

        jd_path = "tests/fixtures/lagos_gmp_jd.txt"
        with open(jd_path, "r", encoding="utf-8") as f:
            jd_text = f.read()

        reqs = JDService.extract_requirements(jd_text)

        cv_dir = "tests/fixtures/cvs"
        all_filepaths = sorted(glob.glob(os.path.join(cv_dir, "*")))
        files_payload = []
        for fp in all_filepaths:
            with open(fp, "rb") as f:
                files_payload.append({"filename": os.path.basename(fp), "file_bytes": f.read()})

        batch_id = "BATCH-RESTART-TEST"
        batch_service1.initialize_batch(batch_id, jd_text, reqs, reqs, files_payload)

        counts_init = db1.get_batch_item_counts(batch_id)
        total_items = sum(counts_init.values())
        assert total_items == len(files_payload)
        assert counts_init.get("PENDING", 0) + counts_init.get("DUPLICATE", 0) == len(files_payload)

        # STEP 2: Process Chunk 1 (Chunk size 20)
        chunk1_summary = batch_service1.process_next_chunk(batch_id, chunk_size=20)
        counts_c1 = db1.get_batch_item_counts(batch_id)
        assert counts_c1.get("COMPLETED", 0) == 20
        assert counts_c1.get("PENDING", 0) == total_items - 21 # 20 completed + 1 duplicate pre-flagged

        # STEP 3: Destroy service/database connection (Simulate Application Restart)
        del batch_service1
        del db1

        # STEP 4: Re-instantiate NEW database and service against same SQLite file
        db2 = DatabaseService(db_path)
        batch_service2 = BatchProcessingService(db2)

        # Process Chunk 2 (Chunk size 20)
        chunk2_summary = batch_service2.process_next_chunk(batch_id, chunk_size=20)
        counts_c2 = db2.get_batch_item_counts(batch_id)
        assert counts_c2.get("COMPLETED", 0) == 40

        # STEP 5: Destroy again & Restart again
        del batch_service2
        del db2

        db3 = DatabaseService(db_path)
        batch_service3 = BatchProcessingService(db3)

        # Process remaining until completed
        final_summary = batch_service3.process_entire_batch(batch_id, chunk_size=20)
        counts_final = db3.get_batch_item_counts(batch_id)

        # FINAL RECONCILIATION ASSERTIONS
        assert counts_final.get("PENDING", 0) == 0
        assert counts_final.get("PROCESSING", 0) == 0

        completed = counts_final.get("COMPLETED", 0)
        failed = counts_final.get("FAILED", 0)
        duplicates = counts_final.get("DUPLICATE", 0)
        skipped = counts_final.get("SKIPPED", 0)

        assert completed + failed + duplicates + skipped == total_items
