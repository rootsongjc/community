"""Loopback static preview of one default build. No directories or remote bind."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
import os

class Preview(SimpleHTTPRequestHandler):
    def list_directory(self, path):
        self.send_error(404)

    def send_error(self, code, message=None, explain=None):
        if code != 404:
            return super().send_error(code, message, explain)
        page = (Path(self.directory)/'404.html').read_bytes()
        self.send_response(404)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Length",str(len(page)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(page)

    def end_headers(self):
        self.send_header("X-Robots-Tag","noindex, nofollow, noarchive")
        self.send_header("Cache-Control","no-store")
        super().end_headers()

    def log_message(self, fmt, *args):
        pass  # do not retain visited paths

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--port',type=int,default=0)
    args=parser.parse_args()
    root=args.directory.resolve(strict=True)
    if not all((root/n).is_file() for n in ('index.html','404.html','robots.txt','brand/mark.svg')):
        parser.error('Expected a fresh Hugo output directory')
    if any(p.is_symlink() for p in root.rglob('*')):
        parser.error('Symlinks are not permitted')
    with ThreadingHTTPServer(('127.0.0.1',args.port),partial(Preview,directory=str(root))) as server:
        print(f'http://127.0.0.1:{server.server_port}/ PID {os.getpid()}', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
