import io
import pyzipper
import pypdf
from typing import Dict, Any

class ReportProtector:
    @staticmethod
    def encrypt_pdf(pdf_bytes: bytes, password: str) -> bytes:
        if not password:
            return pdf_bytes
        try:
            reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
            writer = pypdf.PdfWriter()
            for page in reader.pages:
                writer.add_page(page)
            writer.encrypt(password)
            output = io.BytesIO()
            writer.write(output)
            return output.getvalue()
        except Exception as e:
            raise ValueError(f"Failed to encrypt PDF: {str(e)}")

    @staticmethod
    def create_encrypted_zip_package(files: Dict[str, bytes], password: str) -> bytes:
        """
        Creates a genuine AES-256 encrypted ZIP archive using pyzipper.
        files: dict mapping filename -> file_bytes
        password: str password for encryption
        """
        if not password:
            raise ValueError("Password is required for encrypted ZIP package export.")

        output = io.BytesIO()
        with pyzipper.AESZipFile(
            output,
            'w',
            compression=pyzipper.ZIP_DEFLATED,
            encryption=pyzipper.WZ_AES
        ) as zf:
            zf.setpassword(password.encode('utf-8'))
            for filename, file_bytes in files.items():
                zf.writestr(filename, file_bytes)

        return output.getvalue()
