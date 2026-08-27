import pytest
from services.matching_engine import MatchingEngine
from services.ranking_service import RankingService

def test_matching_engine_scoring():
    parsed_cv = {
        "candidate_name": "Dr. Test Candidate",
        "raw_text": "Dr. Test Candidate MBBS MDCN NYSC Lagos. Jan 2018 - Present General Medical Practitioner (6 years General Medical Practice experience). Emergency medicine, paediatric care, EMR."
    }
    reqs = [
        {"id": "REQ-001", "name": "MBBS Degree", "normalized_name": "mbbs", "category": "REQUIRED", "weight": 4.0, "type": "education"},
        {"id": "REQ-002", "name": "3 years General Medical Practice experience", "normalized_name": "3 years general medical practice experience", "category": "REQUIRED", "weight": 4.0, "type": "experience"}
    ]
    res = MatchingEngine.evaluate_candidate(parsed_cv, reqs)
    assert res["overall_score"] >= 80.0
    assert not res["knockout_failed"]

def test_knockout_failure():
    parsed_cv = {
        "candidate_name": "Unregistered Applicant",
        "raw_text": "Non-medical background. No MBBS degree. No MDCN registration."
    }
    reqs = [
        {"id": "REQ-001", "name": "MBBS Degree", "normalized_name": "mbbs", "category": "KNOCKOUT", "weight": 4.0, "type": "education"}
    ]
    res = MatchingEngine.evaluate_candidate(parsed_cv, reqs)
    assert res["knockout_failed"]

# TEST A: Explicit negative evidence
def test_knockout_explicit_negative_evidence():
    parsed_cv = {
        "candidate_name": "Applicant Disclaimed Licence",
        "raw_text": "Medical graduate. No MDCN registration or medical license."
    }
    reqs = [
        {"id": "REQ-001", "name": "MDCN Practicing License", "normalized_name": "mdcn", "category": "KNOCKOUT", "weight": 5.0, "type": "certification"}
    ]
    res = MatchingEngine.evaluate_candidate(parsed_cv, reqs)
    assert res["knockout_failed"]
    item = res["audit_items"][0]
    assert item["evidence_type"] == "Explicit Negative Evidence"
    assert item["status"] == "NOT_DEMONSTRATED"

# TEST B: No / Insufficient evidence
def test_knockout_insufficient_evidence():
    parsed_cv = {
        "candidate_name": "Applicant Omitted Licence",
        "raw_text": "Medical graduate with clinical experience in Lagos."
    }
    reqs = [
        {"id": "REQ-001", "name": "MDCN Practicing License", "normalized_name": "mdcn", "category": "KNOCKOUT", "weight": 5.0, "type": "certification"}
    ]
    res = MatchingEngine.evaluate_candidate(parsed_cv, reqs)
    assert res["knockout_failed"]
    item = res["audit_items"][0]
    assert item["status"] == "NOT_DEMONSTRATED"
    assert "No valid medical council registration" in item["cv_evidence"]

# TEST C & D: Ranking decision support language
def test_knockout_decision_support_language():
    candidates = [{
        "candidate_id": "CAND-001",
        "filename": "cand.pdf",
        "overall_score": 95.0, # High aggregate score
        "knockout_failed": True,
        "is_duplicate": False,
        "evaluation_data": {
            "mandatory_score": 95.0,
            "knockout_reasons": ["Failed knockout requirement: 'MDCN Practicing License'"]
        }
    }]
    ranked = RankingService.rank_candidates(candidates)
    top = ranked[0]
    assert top["tier"] == "KNOCKOUT FAILED"
    assert "KNOCKOUT REQUIREMENT NOT SATISFIED — HUMAN REVIEW REQUIRED" in top["recommendation"]
