
import http.server
import socketserver
import threading
import webbrowser

from tools import PROJECT_ROOT

PORT = 8001

class PreviewServer(socketserver.TCPServer):
    allow_reuse_address = True


def start_preview():

    if not PROJECT_ROOT.exists():
        raise FileNotFoundError("Generated project directory does not exist.")

    handler = lambda *args, **kwargs: http.server.SimpleHTTPRequestHandler(
        *args,
        directory=str(PROJECT_ROOT),
        **kwargs
    )

    server = PreviewServer(
        ("127.0.0.1", PORT),
        handler
    )

    server_thread = threading.Thread(
        target=server.serve_forever,
        daemon=False
    )

    server_thread.start()

    preview_url = f"http://127.0.0.1:{PORT}/"

    webbrowser.open(preview_url)

    print(f"Preview available at: {preview_url}")

    return server
