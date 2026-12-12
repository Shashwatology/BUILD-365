"""Release smoke tests against an actual loopback HTTP server."""
import unittest
from threading import Thread
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from server import Handler

class HTTPTests(unittest.TestCase):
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

    def request(self, method, path, body=None, headers=None):
        conn = HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        try:
            conn.request(method, path, body, headers or {})
            response = conn.getresponse()
            return response.status, response.read()
        finally:
            conn.close()

    def test_home(self):
        status, body = self.request('GET', '/')
        self.assertEqual(status, 200)
        self.assertIn(b'auditFile', body)

    def test_assets(self):
        for asset in ('engine.js','evidence.js','app.js','verify-evidence.js','audit.js','audit-ui.js','style.css'):
            with self.subTest(asset=asset):
                self.assertEqual(self.request('GET', '/'+asset)[0], 200)

    def test_wrong_media(self):
        self.assertEqual(self.request('POST','/api/pdf',b'x',{'Content-Type':'text/plain'})[0],415)

    def test_invalid_pdf(self):
        self.assertEqual(self.request('POST','/api/pdf',b'x',{'Content-Type':'application/pdf'})[0],400)

    def test_unknown_api(self):
        self.assertEqual(self.request('POST','/api/unknown')[0],404)

    def test_invalid_semantic(self):
        self.assertEqual(self.request('POST','/api/semantic',b'[]',{'Content-Type':'application/json'})[0],400)

if __name__ == '__main__':
    unittest.main()
