"""Shared helper: launch Chromium portably (env override -> Playwright default -> /usr/bin/chromium)."""
import functools, http.server, os, socketserver, threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def launch(pw):
    args = ['--no-sandbox']
    explicit = os.environ.get('CHROMIUM_PATH')
    if explicit:
        return pw.chromium.launch(executable_path=explicit, args=args)
    try:
        return pw.chromium.launch(args=args)
    except Exception:
        return pw.chromium.launch(executable_path='/usr/bin/chromium', args=args)

def serve(directory=ROOT):
    """Serve the repo on a free local port. Returns (server, base_url)."""
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(directory)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f'http://127.0.0.1:{srv.server_address[1]}'
