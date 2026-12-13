"""Positive PDF ingestion and page provenance acceptance tests."""
import json
import unittest
from threading import Thread
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import fitz
from server import Handler

class PDFWorkflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        cls.thread = Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def upload(self, texts):
        with fitz.open() as doc:
            for text in texts:
                page = doc.new_page()
                if text:
                    page.insert_text((72, 72), text)
            raw = doc.tobytes()
        conn = HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        try:
            conn.request('POST', '/api/pdf', raw, {'Content-Type': 'application/pdf'})
            response = conn.getresponse()
            return response.status, json.loads(response.read())
        finally:
            conn.close()

    def test_valid_pdf(self):
        status, data = self.upload(['Synthetic research finding.'])
        self.assertEqual(status, 200)
        self.assertEqual(data, {'pages': [{'page': 1, 'text': 'Synthetic research finding.'}], 'skipped': 0})

    def test_blank_page_preserves_provenance(self):
        status, data = self.upload(['First finding.', '', 'Third finding.'])
        self.assertEqual(status, 200)
        self.assertEqual(data['pages'], [{'page': 1, 'text': 'First finding.'}, {'page': 3, 'text': 'Third finding.'}])
        self.assertEqual(data['skipped'], 1)

    def test_blank_document_rejected(self):
        status, data = self.upload([''])
        self.assertEqual(status, 400)
        self.assertIn('No extractable text', data['error'])

if __name__ == '__main__':
    unittest.main()
