"""
main.py

Entry point for the HTML-based Student Performance Dashboard.
This script launches a lightweight local web server that serves the
browser-based interface from the project folder.
"""

from __future__ import annotations

import http.server
import os
import socketserver
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
PORT = int(os.environ.get("PORT", "8000"))


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PROJECT_ROOT), **kwargs)

    def log_message(self, format: str, *args) -> None:  # noqa: A003
        return


def main() -> None:
    try:
        with socketserver.TCPServer(("0.0.0.0", PORT), QuietHandler) as httpd:
            print(f"Serving HTML dashboard at http://localhost:{PORT}")
            print("Press Ctrl+C to stop the server.")
            httpd.serve_forever()
    except OSError as exc:
        print(f"Unable to start the web server: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()