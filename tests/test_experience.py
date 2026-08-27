import pytest
from services.experience_engine import ExperienceEngine

def test_experience_engine_date_parsing():
    cv_text = "Medical Officer at Clinic A from Jan 2018 - Dec 2020. Senior Practitioner from Jan 2021 - Present."
    ranges = ExperienceEngine.extract_date_ranges(cv_text)
    assert len(ranges) >= 2
    years, excerpts, conf = ExperienceEngine.calculate_total_experience_years(ranges)
    assert years >= 5.0

def test_overlapping_dates_deduplication():
    cv_text = "Work A: Jan 2020 - Dec 2022. Work B: Jan 2021 - Dec 2023."
    ranges = ExperienceEngine.extract_date_ranges(cv_text)
    years, excerpts, conf = ExperienceEngine.calculate_total_experience_years(ranges)
    assert 3.8 <= years <= 4.2

# TEST A: 5 years General Medical Practice requirement satisfied
def test_requirement_specific_experience_test_a():
    cv_text = "General Medical Practitioner at XYZ Clinic from Jan 2018 - Dec 2023 (6 years experience)."
    res = ExperienceEngine.evaluate_requirement_specific_experience("5 years General Medical Practice", cv_text)
    assert res["relevant_years"] >= 5.8
    assert any(a["relevance_classification"] == "DIRECT" for a in res["record_audits"])

# TEST B: 2 years GP + 5 years unrelated software engineering
def test_requirement_specific_experience_test_b():
    cv_text = "General Medical Practitioner from Jan 2022 - Dec 2023.\nSoftware Developer from Jan 2017 - Dec 2021."
    res = ExperienceEngine.evaluate_requirement_specific_experience("5 years General Medical Practice", cv_text)
    assert 1.8 <= res["relevant_years"] <= 2.2

# TEST C: 5 years Medical Officer with explicit primary care responsibilities
def test_requirement_specific_experience_test_c():
    cv_text = "Medical Officer conducting primary care outpatient consultation from Jan 2019 - Dec 2023."
    res = ExperienceEngine.evaluate_requirement_specific_experience("5 years General Medical Practice", cv_text)
    assert res["relevant_years"] >= 4.8
    assert any(a["relevance_classification"] == "HIGHLY_RELEVANT" for a in res["record_audits"])

# TEST D: 5 years Hospital Administration (Unrelated)
def test_requirement_specific_experience_test_d():
    cv_text = "Hospital Administrator managing HR operations from Jan 2019 - Dec 2023."
    res = ExperienceEngine.evaluate_requirement_specific_experience("5 years General Medical Practice", cv_text)
    assert res["relevant_years"] == 0.0

# TEST E: Overlapping relevant jobs
def test_requirement_specific_experience_test_e():
    cv_text = "GP Clinic A from Jan 2020 - Dec 2022.\nPrimary Care Clinic B from Jan 2021 - Dec 2023."
    res = ExperienceEngine.evaluate_requirement_specific_experience("5 years General Medical Practice", cv_text)
    assert 3.8 <= res["relevant_years"] <= 4.2

# TEST F: Ambiguous employment dates
def test_requirement_specific_experience_test_f():
    cv_text = "General Practitioner from 2020 - 2022."
    res = ExperienceEngine.evaluate_requirement_specific_experience("5 years General Medical Practice", cv_text)
    assert res["confidence"] == 0.75
