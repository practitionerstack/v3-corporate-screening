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
    # Total range 2020 to 2023 = 4 years continuous, not 6 years sum
    assert 3.8 <= years <= 4.2
