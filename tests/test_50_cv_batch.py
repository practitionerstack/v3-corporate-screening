import os
import glob
import pytest
from services.extraction_service import ExtractionService
from services.jd_service import JDService
from services.cv_service import CVService
from services.matching_engine import MatchingEngine
from services.ranking_service import RankingService
from services.db_service import DatabaseService

def test_full_50_cv_batch_screening(tmp_path):
    jd_path = "tests/fixtures/lagos_gmp_jd.txt"
    with open(jd_path, "r", encoding="utf-8") as f:
        jd_text = f.read()

    requirements = JDService.extract_requirements(jd_text)
    assert len(requirements) >= 5

    cv_dir = "tests/fixtures/cvs"
    files = sorted(glob.glob(os.path.join(cv_dir, "*")))
    primary_files = [f for f in files if "CAND_" in os.path.basename(f) and not os.path.basename(f).startswith("EDGE_")]

    assert len(primary_files) == 50

    processed_candidates = []
    hashes = set()
    duplicates_count = 0

    for idx, filepath in enumerate(primary_files, start=1):
        filename = os.path.basename(filepath)
        with open(filepath, "rb") as f:
            content = f.read()

        extracted = ExtractionService.extract_document(filename, content)
        if extracted["file_hash"] in hashes:
            duplicates_count += 1
            continue
        hashes.add(extracted["file_hash"])

        assert extracted["extraction_status"] == "SUCCESS"

        parsed_cv = CVService.parse_cv(extracted["extracted_text"])
        eval_res = MatchingEngine.evaluate_candidate(parsed_cv, requirements)

        processed_candidates.append({
            "candidate_id": f"CAND-{idx:03d}",
            "filename": filename,
            "file_hash": extracted["file_hash"],
            "file_type": extracted["file_type"],
            "extraction_status": extracted["extraction_status"],
            "overall_score": eval_res["overall_score"],
            "knockout_failed": eval_res["knockout_failed"],
            "parsed_data": parsed_cv,
            "evaluation_data": eval_res,
            "is_duplicate": False
        })

    assert len(processed_candidates) == 50
    assert duplicates_count == 0

    ranked = RankingService.rank_candidates(processed_candidates)
    assert len(ranked) == 50

    # Top candidate check (Dr. Babatunde / Dr. Chioma / Dr. Olumide should rank highly)
    top_cand = ranked[0]
    assert top_cand["overall_score"] >= 80.0
    assert not top_cand["knockout_failed"]

    # Bottom candidates check (Non-medical / Knockout failures should rank low with knockout status)
    bottom_cands = [c for c in ranked if c["knockout_failed"]]
    assert len(bottom_cands) >= 5
