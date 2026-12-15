"""Local-only PDF extraction server; no external network calls."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
from urllib.parse import urlsplit
import fitz
from semantic import rank
MAX_BYTES=10_000_000

def extract_pdf(raw):
    if len(raw)>MAX_BYTES or not raw.startswith(b'%PDF-'):
        raise ValueError('Invalid PDF or file exceeds 10 MB')
    with fitz.open(stream=raw,filetype='pdf') as doc:
        if doc.needs_pass: raise ValueError('Password-protected PDF is unsupported')
        if len(doc)>200: raise ValueError('PDF exceeds 200 pages')
        pages=[]
        for i,p in enumerate(doc,1):
            t=p.get_text(sort=True).strip()
            if t: pages.append({'page':i,'text':t})
        if not pages: raise ValueError('No extractable text; scanned PDFs require OCR')
        if sum(len(p['text']) for p in pages)>500000: raise ValueError('Extracted text exceeds 500,000 characters')
        return {'pages':pages,'skipped':len(doc)-len(pages)}

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw): super().__init__(*a,directory=str(Path(__file__).parent),**kw)
    PUBLIC_PATHS = frozenset({"/", "/index.html", "/style.css", "/engine.js", "/evidence.js", "/app.js", "/verify-evidence.js", "/audit.js", "/audit-ui.js"})
    def send_head(self):
        if urlsplit(self.path).path not in self.PUBLIC_PATHS:
            self.send_error(404)
            return None
        return super().send_head()
    def reply(self,status,data):
        b=json.dumps(data).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
    def do_POST(self):
        if self.path=='/api/semantic':
            try:
                if self.headers.get('Content-Type')!='application/json': return self.reply(415,{'error':'Expected JSON'})
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=2_000_000: raise ValueError('Invalid request size')
                data=json.loads(self.rfile.read(n))
                if not isinstance(data,dict): raise ValueError('Expected object')
                return self.reply(200,{'hits':rank(data.get('query'),data.get('passages'))})
            except ValueError as e: return self.reply(400,{'error':str(e)})
            except Exception: return self.reply(503,{'error':'Local embedding model unavailable. See README for installation.'})
        if self.path!='/api/pdf': return self.reply(404,{'error':'Not found'})
        if self.headers.get('Content-Type')!='application/pdf': return self.reply(415,{'error':'Expected PDF'})
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=MAX_BYTES: raise ValueError('Invalid size or PDF exceeds 10 MB')
            result=extract_pdf(self.rfile.read(n))
        except (ValueError,RuntimeError) as e: return self.reply(400,{'error':str(e)})
        except Exception: return self.reply(400,{'error':'Could not parse PDF'})
        self.reply(200,result)

if __name__=='__main__':
    print('Folio: http://127.0.0.1:8765');ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()
