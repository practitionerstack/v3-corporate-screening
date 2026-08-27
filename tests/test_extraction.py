import os
import pytest
from services.extraction_service import ExtractionService

def test_extract_txt():
    content = b"Candidate Name: Dr. John Doe\nEducation: MBBS\nExperience: 5 years in Lagos."
    res = ExtractionService.extract_document("test.txt", content)
    assert res["extraction_status"] == "SUCCESS"
    assert "Dr. John Doe" in res["extracted_text"]

def test_extract_pdf(tmp_path):
    import fitz
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), "PDF Test Candidate MBBS MDCN Lagos")
    pdf_bytes = doc.tobytes()
    doc.close()

    res = ExtractionService.extract_document("test.pdf", pdf_bytes)
    assert res["extraction_status"] == "SUCCESS"
    assert "PDF Test Candidate" in res["extracted_text"]

def test_extract_docx():
    import docx, io
    doc = docx.Document()
    doc.add_paragraph("DOCX Test Candidate MBBS MDCN")
    stream = io.BytesIO()
    doc.save(stream)

    res = ExtractionService.extract_document("test.docx", stream.getvalue())
    assert res["extraction_status"] == "SUCCESS"
    assert "DOCX Test Candidate" in res["extracted_text"]

def test_empty_file():
    res = ExtractionService.extract_document("empty.pdf", b"")
    assert res["extraction_status"] == "FAILED"
    assert "Empty file" in res["error_reason"]

def test_sha256_duplicate_detection():
    data = b"Exact duplicate candidate CV content"
    hash1 = ExtractionService.calculate_sha256(data)
    hash2 = ExtractionService.calculate_sha256(data)
    assert hash1 == hash2
