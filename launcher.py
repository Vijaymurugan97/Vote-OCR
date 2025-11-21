"""
Desktop launcher for the OCR web app.

Starts the FastAPI server via uvicorn and opens the default browser to /webui.
Designed to be bundled with PyInstaller into a single executable.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

import uvicorn
from app import app as fastapi_app

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000


def wait_for_healthcheck(host: str, port: int, timeout: int = 30) -> bool:
    """Poll the /health endpoint until the server comes up."""
    url = f"http://{host}:{port}/health"
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url) as resp:
                if resp.status == 200:
                    return True
        except urllib.error.URLError:
            time.sleep(0.5)
    return False


def start_server(host: str, port: int, log_level: str = "info") -> None:
    """Blocking uvicorn runner."""
    config = uvicorn.Config(fastapi_app, host=host, port=port, log_level=log_level, reload=False)
    server = uvicorn.Server(config)
    server.run()


def open_browser(host: str, port: int, path: str = "/webui") -> None:
    url = f"http://{host}:{port}{path}"
    webbrowser.open(url, new=2)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Launch OCR web UI.")
    parser.add_argument("--host", default=DEFAULT_HOST, help="Host to bind the server to.")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Port for the server.")
    parser.add_argument(
        "--no-browser", action="store_true", help="Do not open a browser automatically."
    )
    parser.add_argument(
        "--log-level",
        choices=["critical", "error", "warning", "info", "debug", "trace"],
        default="info",
        help="Uvicorn log level.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    server_thread = threading.Thread(
        target=start_server, kwargs={"host": args.host, "port": args.port, "log_level": args.log_level}, daemon=True
    )
    server_thread.start()

    if wait_for_healthcheck(args.host, args.port):
        print(f"Server ready at http://{args.host}:{args.port}")
        if not args.no_browser:
            open_browser(args.host, args.port)
            print("Opened default browser to /webui.")
    else:
        print("Server did not respond in time. Check logs for details.", file=sys.stderr)
        sys.exit(1)

    # Keep launcher process alive while server thread runs.
    try:
        while server_thread.is_alive():
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("Shutting down...")


if __name__ == "__main__":
    main()
