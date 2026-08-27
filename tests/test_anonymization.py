import pytest
from services.cv_service import CVService

def test_cv_anonymization():
    cand_data = {
        "candidate_id": "CAND-001",
        "candidate_name": "Dr. Babatunde Adebayo",
        "email": "babatunde@example.com",
        "phone": "+2348031234567",
        "parsed_data": {
            "candidate_name": "Dr. Babatunde Adebayo",
            "email": "babatunde@example.com",
            "phone": "+2348031234567"
        }
    }

    anon = CVService.anonymize_cv_data(cand_data, 1)
    assert anon["display_name"] == "CAND-001"
    assert anon["email"] == "[ANONYMIZED]"
    assert anon["phone"] == "[ANONYMIZED]"
    assert anon["parsed_data"]["candidate_name"] == "CAND-001"
