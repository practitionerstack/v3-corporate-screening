import sys
import os
import tempfile

from tests.test_extraction import test_extract_txt, test_extract_pdf, test_extract_docx, test_empty_file, test_sha256_duplicate_detection
from tests.test_jd_analysis import test_extract_requirements, test_synonym_normalization
from tests.test_experience import test_experience_engine_date_parsing, test_overlapping_dates_deduplication
from tests.test_matching import test_matching_engine_scoring, test_knockout_failure
from tests.test_auth import test_auth_workflow
from tests.test_reports import test_reports_generation, test_report_pdf_encryption, test_report_aes_zip_protection
from tests.test_anonymization import test_cv_anonymization
from tests.test_50_cv_batch import test_full_50_cv_batch_screening
from tests.test_end_to_end_batch import test_genuine_end_to_end_batch

class TestTmpPath:
    def __init__(self, path):
        self.path = path
    def __truediv__(self, other):
        return os.path.join(self.path, other)

def run():
    print("=== RUNNING ALL V3.1 HARDENING UNIT & END-TO-END TESTS ===")
    test_extract_txt()
    print("✓ test_extract_txt passed")
    test_extract_pdf(None)
    print("✓ test_extract_pdf passed")
    test_extract_docx()
    print("✓ test_extract_docx passed")
    test_empty_file()
    print("✓ test_empty_file passed")
    test_sha256_duplicate_detection()
    print("✓ test_sha256_duplicate_detection passed")

    test_extract_requirements()
    print("✓ test_extract_requirements passed")
    test_synonym_normalization()
    print("✓ test_synonym_normalization passed")

    test_experience_engine_date_parsing()
    print("✓ test_experience_engine_date_parsing passed")
    test_overlapping_dates_deduplication()
    print("✓ test_overlapping_dates_deduplication passed")

    test_matching_engine_scoring()
    print("✓ test_matching_engine_scoring passed")
    test_knockout_failure()
    print("✓ test_knockout_failure passed")

    with tempfile.TemporaryDirectory() as tmpdir:
        test_auth_workflow(TestTmpPath(tmpdir))
    print("✓ test_auth_workflow passed")

    test_reports_generation()
    print("✓ test_reports_generation passed")
    test_report_pdf_encryption()
    print("✓ test_report_pdf_encryption passed")
    test_report_aes_zip_protection()
    print("✓ test_report_aes_zip_protection passed")

    test_cv_anonymization()
    print("✓ test_cv_anonymization passed")

    with tempfile.TemporaryDirectory() as tmpdir:
        test_full_50_cv_batch_screening(TestTmpPath(tmpdir))
    print("✓ test_full_50_cv_batch_screening passed")

    with tempfile.TemporaryDirectory() as tmpdir:
        test_genuine_end_to_end_batch(TestTmpPath(tmpdir))
    print("✓ test_genuine_end_to_end_batch passed")

    print("\nALL 18 TEST CASES PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    run()
