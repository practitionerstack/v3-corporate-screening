import os
import time
from typing import List, Dict, Any, Optional

from services.db_service import DatabaseService
from services.extraction_service import ExtractionService
from services.cv_service import CVService
from services.matching_engine import MatchingEngine
from services.ranking_service import RankingService

class BatchProcessingService:
    def __init__(self, db_service: DatabaseService):
        self.db = db_service

    def initialize_batch(
        self,
        batch_id: str,
        jd_text: str,
        original_reqs: List[Dict[str, Any]],
        approved_reqs: List[Dict[str, Any]],
        files: List[Dict[str, Any]] # [{"filename": ..., "file_bytes": b"..."}]
    ) -> Dict[str, Any]:
        """
        Creates batch record and initializes all files as batch_items with status PENDING.
        """
        self.db.create_batch(batch_id, jd_text, original_reqs, approved_reqs, len(files))

        seen_hashes = {}
        for idx, file_info in enumerate(files, start=1):
            filename = file_info["filename"]
            content = file_info["file_bytes"]
            f_hash = ExtractionService.calculate_sha256(content)
            ext = os.path.splitext(filename)[1].lower()

            item_id = f"{batch_id}_ITEM-{idx:03d}"
            is_dup = False
            orig_filename = None

            if f_hash in seen_hashes:
                is_dup = True
                orig_filename = seen_hashes[f_hash]
                status = "DUPLICATE"
                err_msg = f"Exact SHA-256 duplicate of original file '{orig_filename}'"
                self.db.add_processing_issue(batch_id, filename, "DUPLICATE_FILE", err_msg)
            else:
                seen_hashes[f_hash] = filename
                status = "PENDING"
                err_msg = None

            self.db.create_batch_item(
                item_id=item_id,
                batch_id=batch_id,
                filename=filename,
                file_hash=f_hash,
                file_type=ext,
                file_bytes=content,
                status=status,
                error_reason=err_msg,
                original_filename=orig_filename
            )

        return self.db.get_batch(batch_id)

    def process_next_chunk(self, batch_id: str, chunk_size: int = 50) -> Dict[str, Any]:
        """
        Fetches up to chunk_size PENDING items for the batch and processes them incrementally.
        Per-candidate exception boundaries ensure any individual file failure marks that item FAILED without interrupting the batch.
        """
        batch_info = self.db.get_batch(batch_id)
        if not batch_info:
            raise ValueError(f"Batch '{batch_id}' not found.")

        approved_reqs = batch_info.get("approved_requirements", [])
        pending_items = self.db.get_pending_batch_items(batch_id, limit=chunk_size)

        for item in pending_items:
            item_id = item["item_id"]
            filename = item["filename"]
            content = item["file_bytes"]
            f_hash = item["file_hash"]

            self.db.update_batch_item_status(item_id, "PROCESSING")

            if item["status"] == "DUPLICATE":
                cand_entry = {
                    "candidate_id": item_id,
                    "batch_id": batch_id,
                    "filename": filename,
                    "file_hash": f_hash,
                    "file_type": item["file_type"],
                    "extraction_status": "DUPLICATE",
                    "error_reason": item.get("error_reason"),
                    "overall_score": 0.0,
                    "knockout_failed": False,
                    "is_duplicate": True,
                    "duplicate_of": item.get("original_filename")
                }
                self.db.save_candidate_result(cand_entry)
                self.db.update_batch_item_status(item_id, "DUPLICATE")
                continue

            try:
                ext_res = ExtractionService.extract_document(filename, content)

                if ext_res["extraction_status"] == "FAILED":
                    self.db.update_batch_item_status(item_id, "FAILED", error_reason=ext_res.get("error_reason"))
                    self.db.add_processing_issue(batch_id, filename, "EXTRACTION_FAILURE", ext_res.get("error_reason", "Extraction failed"))
                    cand_entry = {
                        "candidate_id": item_id,
                        "batch_id": batch_id,
                        "filename": filename,
                        "file_hash": f_hash,
                        "file_type": ext_res["file_type"],
                        "extraction_status": "FAILED",
                        "error_reason": ext_res.get("error_reason"),
                        "overall_score": 0.0,
                        "knockout_failed": True,
                        "is_duplicate": False,
                        "duplicate_of": None
                    }
                    self.db.save_candidate_result(cand_entry)
                else:
                    parsed_cv = CVService.parse_cv(ext_res["extracted_text"])
                    eval_res = MatchingEngine.evaluate_candidate(parsed_cv, approved_reqs)

                    cand_entry = {
                        "candidate_id": item_id,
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
                    self.db.save_candidate_result(cand_entry)
                    self.db.update_batch_item_status(item_id, "COMPLETED")

            except Exception as e:
                # Per-candidate fault isolation
                err_msg = f"Unexpected processing exception ({type(e).__name__}): {str(e)}"
                self.db.update_batch_item_status(item_id, "FAILED", error_reason=err_msg)
                self.db.add_processing_issue(batch_id, filename, "UNEXPECTED_EXCEPTION", err_msg)
                cand_entry = {
                    "candidate_id": item_id,
                    "batch_id": batch_id,
                    "filename": filename,
                    "file_hash": f_hash,
                    "file_type": item.get("file_type", ".unk"),
                    "extraction_status": "FAILED",
                    "error_reason": err_msg,
                    "overall_score": 0.0,
                    "knockout_failed": True,
                    "is_duplicate": False,
                    "duplicate_of": None
                }
                self.db.save_candidate_result(cand_entry)

        # Update batch summary counts
        counts = self.db.get_batch_item_counts(batch_id)
        status = "COMPLETED" if counts.get("PENDING", 0) == 0 and counts.get("PROCESSING", 0) == 0 else "PROCESSING"

        self.db.update_batch_progress(
            batch_id,
            processed=counts.get("COMPLETED", 0),
            failed=counts.get("FAILED", 0),
            duplicates=counts.get("DUPLICATE", 0),
            skipped=counts.get("SKIPPED", 0),
            status=status
        )

        # Re-rank all unique candidates in the batch
        all_candidates = self.db.get_batch_candidates(batch_id, include_duplicates=True)
        ranked = RankingService.rank_candidates(all_candidates)
        for c in ranked:
            self.db.save_candidate_result(c)

        return self.get_batch_summary(batch_id)

    def process_entire_batch(self, batch_id: str, chunk_size: int = 50) -> Dict[str, Any]:
        """
        Loops through chunks until no PENDING items remain.
        """
        while True:
            counts = self.db.get_batch_item_counts(batch_id)
            if counts.get("PENDING", 0) == 0 and counts.get("PROCESSING", 0) == 0:
                break
            self.process_next_chunk(batch_id, chunk_size=chunk_size)
        return self.get_batch_summary(batch_id)

    def get_batch_summary(self, batch_id: str) -> Dict[str, Any]:
        batch_info = self.db.get_batch(batch_id)
        counts = self.db.get_batch_item_counts(batch_id)
        candidates = self.db.get_batch_candidates(batch_id, include_duplicates=False)
        issues = self.db.get_processing_issues(batch_id)

        return {
            "batch_id": batch_id,
            "status": batch_info.get("status"),
            "total_submitted": batch_info.get("total_files", 0),
            "completed": counts.get("COMPLETED", 0),
            "failed": counts.get("FAILED", 0),
            "duplicates": counts.get("DUPLICATE", 0),
            "skipped": counts.get("SKIPPED", 0),
            "pending": counts.get("PENDING", 0),
            "ranked_candidates_count": len(candidates),
            "candidates": candidates,
            "issues": issues,
            "batch_info": batch_info
        }
