import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from chat import Chat, MODEL, ROOT

HOST = '127.0.0.1:8501'


class Handler(BaseHTTPRequestHandler):
    def reply(self, body, mime):
        self.send_response(200)
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path != '/' or self.headers.get('Host') != HOST:
            return self.send_error(404)
        self.reply((ROOT / 'index.html').read_bytes(), 'text/html')

    def do_POST(self):
        if (self.path != '/ask' or self.headers.get('Host') != HOST or
                self.headers.get('Origin') != 'http://' + HOST):
            return self.send_error(403)
        try:
            size = int(self.headers['Content-Length'])
            if not 0 < size <= 24000:
                raise ValueError
            data = json.loads(self.rfile.read(size))
            chat = Chat()
            chat.previous = str(data.get('previous', ''))[:4500]
            chat.pending = str(data.get('pending', ''))[:1200]
            result = chat.ask(str(data['question'])[:500])
            self.reply(json.dumps(dict(result, model=MODEL, previous=chat.previous,
                                       pending=chat.pending)).encode(), 'application/json')
        except (TypeError, KeyError, ValueError):
            self.send_error(400)


if __name__ == '__main__':
    print('http://' + HOST, flush=True)
    ThreadingHTTPServer(('127.0.0.1', 8501), Handler).serve_forever()
