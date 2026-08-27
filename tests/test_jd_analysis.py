import pytest
from services.jd_service import JDService

def test_extract_requirements():
    jd_text = """
    MANDATORY REQUIREMENTS:
    * MBBS or equivalent medical degree.
    * Full MDCN license required.

    REQUIRED:
    * Minimum 3 years clinical practice experience.
    * Emergency medicine experience.

    PREFERRED:
    * ACLS certification preferred.
    """
    reqs = JDService.extract_requirements(jd_text)
    assert len(reqs) >= 4
    categories = [r['category'] for r in reqs]
    assert 'KNOCKOUT' in categories or 'REQUIRED' in categories
    assert 'PREFERRED' in categories

def test_synonym_normalization():
    assert JDService.normalize_term("Facebook Ads") == "meta ads"
    assert JDService.normalize_term("GA4") == "google analytics 4"
    assert JDService.normalize_term("Excel") == "microsoft excel"
    assert JDService.normalize_term("Medical and Dental Council of Nigeria") == "mdcn"
