"""Regression checks for the static HTTP asset boundary."""
import unittest
from threading import Thread
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from server import Handler

class StaticSecurity(unittest.TestCase):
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

    def status(self, method, path):
        conn = HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        try:
            conn.request(method, path)
            response = conn.getresponse()
            response.read()
            return response.status
        finally:
            conn.close()

    def test_private_paths(self):
        for path in ('/server.py', '/README.md', '/.gitignore', '/test_http.py', '/%73erver.py', '/foo/../server.py'):
            with self.subTest(path=path):
                self.assertEqual(self.status('GET', path), 404)

    def test_head_private(self):
        self.assertEqual(self.status('HEAD', '/server.py'), 404)

    def test_public_assets(self):
        for path in ('/', '/index.html', '/app.js?v=1', '/style.css'):
            with self.subTest(path=path):
                self.assertEqual(self.status('GET', path), 200)
