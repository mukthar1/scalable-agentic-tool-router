"""Single-user browser demo. Keep all state in memory and bind only to loopback."""
import json
import secrets
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from agent import Agent


def serve():
    agent = Agent()
    token = secrets.token_urlsafe()
    html = Path(__file__).with_name('demo.html').read_text(encoding='utf8')
    page = html.replace('SESSION_TOKEN', token).encode()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != '/' or self.headers.get('Host') != address:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type','text/html; charset=utf-8')
            self.send_header('X-Frame-Options','DENY')
            self.send_header('Cache-Control','no-store')
            self.end_headers()
            self.wfile.write(page)

        def do_POST(self):
            if (self.path != '/chat' or self.headers.get('Host') != address
                    or self.headers.get('X-Session') != token
                    or self.headers.get('Origin') != origin):
                self.send_error(403)
                return
            try:
                size = int(self.headers.get('Content-Length','0'))
                if not 0 < size <= 2048:
                    raise ValueError
                text = self.rfile.read(size).decode()
            except ValueError:
                self.send_error(400)
                return
            start = time.perf_counter()
            reply = agent.chat(text)
            data = dict(reply=reply, trace=agent.trace, ms=round((time.perf_counter()-start)*1000,2))
            self.send_response(200)
            self.send_header('Content-Type','application/json')
            self.end_headers()
            self.wfile.write(json.dumps(data).encode())

    with HTTPServer(('127.0.0.1',0),Handler) as server:
        address = f'127.0.0.1:{server.server_port}'
        origin = 'http://' + address
        print(origin, flush=True)
        webbrowser.open(origin)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            agent.db.close()


if __name__ == '__main__':
    serve()
