"""Offline QA adapter when Django cannot be installed. Production uses config.wsgi."""
import json
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from domain.service import handle_plan

ROOT = Path(__file__).resolve().parent.parent / 'dist'

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,directory=str(ROOT),**kwargs)

    def do_GET(self):
        if self.path == '/api/health':
            self.respond({'status':'ok','framework':'stdlib-preview-only'},200)
        else:
            super().do_GET()

    def do_POST(self):
        if self.path != '/api/plan':
            self.respond({'error':'Not found'},404)
            return
        try:
            size = int(self.headers.get('Content-Length','0'))
        except ValueError:
            self.respond({'error':'Invalid content length'},400)
            return
        if not 0 < size <= 16384:
            self.respond({'error':'Invalid request size'},413)
            return
        self.respond(*handle_plan(self.rfile.read(size)))

    def respond(self,data,status):
        encoded = json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

if __name__ == '__main__':
    print('Spotter QA preview: http://127.0.0.1:8000 (not Django)',flush=True)
    ThreadingHTTPServer(('127.0.0.1',8000),Handler).serve_forever()
