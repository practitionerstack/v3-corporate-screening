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
