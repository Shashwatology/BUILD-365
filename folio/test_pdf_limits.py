"""Synthetic PDF boundary tests; no external files or credentials."""
import unittest
import fitz
from server import extract_pdf

class PDFLimits(unittest.TestCase):
    def test_encrypted_pdf(self):
        with fitz.open() as doc:
            doc.new_page().insert_text((72, 72), 'Synthetic finding')
            raw = doc.tobytes(encryption=fitz.PDF_ENCRYPT_AES_256,
                              owner_pw='fixture-owner', user_pw='fixture-user')
        with self.assertRaisesRegex(ValueError, 'Password-protected'):
            extract_pdf(raw)

    def test_page_limit(self):
        with fitz.open() as doc:
            for _ in range(201):
                doc.new_page()
            raw = doc.tobytes()
        with self.assertRaisesRegex(ValueError, '200 pages'):
            extract_pdf(raw)

    def test_byte_limit(self):
        with self.assertRaisesRegex(ValueError, '10 MB'):
            extract_pdf(b'%PDF-' + b'x' * 10_000_000)
