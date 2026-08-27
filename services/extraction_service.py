import hashlib
import os
import zipfile
import fitz  # PyMuPDF
import pypdf
import docx
from typing import Dict, Any, List, Tuple

class ExtractionService:
    @staticmethod
    def calculate_sha256(file_bytes: bytes) -> str:
        return hashlib.sha256(file_bytes).hexdigest()

    @classmethod
    def extract_document(cls, filename: str, file_bytes: bytes) -> Dict[str, Any]:
        file_hash = cls.calculate_sha256(file_bytes)
        ext = os.path.splitext(filename)[1].lower()
        file_size = len(file_bytes)

        result = {
            "filename": filename,
            "file_hash": file_hash,
            "file_type": ext,
            "file_size": file_size,
            "extracted_text": "",
            "extraction_status": "SUCCESS",
            "error_reason": None,
            "is_scanned_pdf": False,
            "is_encrypted": False,
            "page_count": 0
        }

        if file_size == 0:
            result["extraction_status"] = "FAILED"
            result["error_reason"] = "Empty file (0 bytes)"
            return result

        try:
            if ext == ".pdf":
                cls._extract_pdf(file_bytes, result)
            elif ext in [".docx", ".doc"]:
                cls._extract_docx(file_bytes, result)
            elif ext == ".txt":
                cls._extract_txt(file_bytes, result)
            else:
                result["extraction_status"] = "FAILED"
                result["error_reason"] = f"Unsupported file type: {ext}"
        except Exception as e:
            result["extraction_status"] = "FAILED"
            result["error_reason"] = f"Extraction error: {str(e)}"

        return result

    @classmethod
    def _extract_pdf(cls, file_bytes: bytes, result: Dict[str, Any]):
        try:
            doc = fitz.open(stream=file_bytes, filetype="pdf")
            if doc.is_encrypted:
                result["is_encrypted"] = True
                result["extraction_status"] = "FAILED"
                result["error_reason"] = "PDF is password-protected"
                return

            result["page_count"] = len(doc)
            text_parts = []
            for page in doc:
                text_parts.append(page.get_text())
            doc.close()

            extracted_text = "\n".join(text_parts).strip()

            if not extracted_text or len(extracted_text) < 30:
                # Fallback to pypdf
                try:
                    import io
                    reader = pypdf.PdfReader(io.BytesIO(file_bytes))
                    if reader.is_encrypted:
                        result["is_encrypted"] = True
                        result["extraction_status"] = "FAILED"
                        result["error_reason"] = "PDF is password-protected"
                        return

                    pypdf_text = []
                    for page in reader.pages:
                        txt = page.extract_text()
                        if txt:
                            pypdf_text.append(txt)
                    fallback_text = "\n".join(pypdf_text).strip()
                    if len(fallback_text) > len(extracted_text):
                        extracted_text = fallback_text
                except Exception:
                    pass

            result["extracted_text"] = extracted_text

            if not extracted_text or len(extracted_text) < 30:
                result["is_scanned_pdf"] = True
                result["extraction_status"] = "SUCCESS"  # Read successfully, but marked as scanned
                result["error_reason"] = "Likely scanned PDF or image-only PDF (near-zero text extracted)"

        except Exception as e:
            if "password" in str(e).lower() or "encrypted" in str(e).lower():
                result["is_encrypted"] = True
                result["extraction_status"] = "FAILED"
                result["error_reason"] = "PDF is password-protected"
            else:
                result["extraction_status"] = "FAILED"
                result["error_reason"] = f"PDF parsing error: {str(e)}"

    @classmethod
    def _extract_docx(cls, file_bytes: bytes, result: Dict[str, Any]):
        import io
        try:
            doc = docx.Document(io.BytesIO(file_bytes))
            text_parts = []
            for p in doc.paragraphs:
                if p.text:
                    text_parts.append(p.text)
            for table in doc.tables:
                for row in table.rows:
                    row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if row_text:
                        text_parts.append(" | ".join(row_text))

            full_text = "\n".join(text_parts).strip()
            result["extracted_text"] = full_text
            if not full_text:
                result["extraction_status"] = "FAILED"
                result["error_reason"] = "DOCX file contains no readable text"
        except Exception as e:
            result["extraction_status"] = "FAILED"
            result["error_reason"] = f"DOCX parsing error: {str(e)}"

    @classmethod
    def _extract_txt(cls, file_bytes: bytes, result: Dict[str, Any]):
        for encoding in ["utf-8", "utf-8-sig", "latin-1", "cp1252"]:
            try:
                text = file_bytes.decode(encoding).strip()
                result["extracted_text"] = text
                return
            except UnicodeDecodeError:
                continue
        result["extraction_status"] = "FAILED"
        result["error_reason"] = "Failed to decode TXT file with supported encodings"

    @classmethod
    def unpack_zip(cls, zip_bytes: bytes) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        import io
        extracted_files = []
        skipped_files = []

        try:
            with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
                for name in zf.namelist():
                    if name.endswith('/') or name.startswith('__MACOSX/') or os.path.basename(name).startswith('._'):
                        continue
                    bname = os.path.basename(name)
                    if not bname:
                        continue
                    ext = os.path.splitext(bname)[1].lower()
                    if ext in [".pdf", ".docx", ".doc", ".txt"]:
                        content = zf.read(name)
                        extracted_files.append({
                            "filename": bname,
                            "file_bytes": content
                        })
                    else:
                        skipped_files.append({
                            "filename": bname,
                            "reason": f"Unsupported file extension inside ZIP ({ext})"
                        })
        except Exception as e:
            skipped_files.append({
                "filename": "ARCHIVE.ZIP",
                "reason": f"Corrupt or invalid ZIP archive: {str(e)}"
            })

        return extracted_files, skipped_files
