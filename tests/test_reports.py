import pytest
import io
import pyzipper
import pypdf
from reports.excel_report import ExcelReportGenerator
from reports.html_report import HTMLReportGenerator
from reports.pdf_report import PDFReportGenerator
from reports.report_protector import ReportProtector

def test_reports_generation():
    batch_info = {"batch_id": "BATCH-001", "jd_requirements": [{"id": "REQ-001", "name": "MBBS", "category": "REQUIRED", "weight": 4.0}]}
    candidates = [{
        "rank_order": 1,
        "filename": "cand1.pdf",
        "overall_score": 90.0,
        "knockout_failed": False,
        "tier": "STRONG MATCH",
        "tier_color": "green",
        "recommendation": "RECOMMENDED",
        "parsed_data": {"candidate_name": "Dr. Test"},
        "evaluation_data": {"mandatory_score": 90.0, "preferred_score": 80.0, "audit_items": []}
    }]

    excel_bytes = ExcelReportGenerator.generate_report(batch_info, candidates)
    assert len(excel_bytes) > 1000

    html_str = HTMLReportGenerator.generate_report(batch_info, candidates)
    assert "Opportunity Hub" in html_str

    pdf_bytes = PDFReportGenerator.generate_report(batch_info, candidates)
    assert len(pdf_bytes) > 1000

def test_report_pdf_encryption():
    batch_info = {"batch_id": "BATCH-001", "jd_requirements": []}
    candidates = []
    pdf_bytes = PDFReportGenerator.generate_report(batch_info, candidates)

    enc_pdf = ReportProtector.encrypt_pdf(pdf_bytes, "ReportSecret123")
    reader = pypdf.PdfReader(io.BytesIO(enc_pdf))
    assert reader.is_encrypted

def test_report_aes_zip_protection():
    files = {"report.pdf": b"PDF CONTENT", "report.xlsx": b"EXCEL CONTENT"}
    zip_bytes = ReportProtector.create_encrypted_zip_package(files, "ZipSecret123")
    assert len(zip_bytes) > 100

    with pyzipper.AESZipFile(io.BytesIO(zip_bytes)) as zf:
        zf.setpassword(b"ZipSecret123")
        assert "report.pdf" in zf.namelist()
