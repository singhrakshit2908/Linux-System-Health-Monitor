#!/usr/bin/env python3
"""Open the Bash-backed Linux System Health Monitor in a native window."""

import os
import socket
import subprocess
import time
from pathlib import Path


def main():
    try:
        import webview
    except ImportError:
        print('Desktop mode needs pywebview. Install it with: python3 -m pip install -r requirements.txt')
        return 1

    root = Path(__file__).resolve().parent
    host, port = '127.0.0.1', 8000
    environment = os.environ.copy()
    environment.update(HOST=host, PORT=str(port))
    server = subprocess.Popen([str(root / 'monitor.sh'), '--serve'], cwd=root, env=environment)
    url = f'http://{host}:{port}'

    try:
        for _ in range(50):
            if server.poll() is not None:
                raise RuntimeError('Bash dashboard server failed to start; check that socat and jq are installed.')
            try:
                with socket.create_connection((host, port), timeout=0.2):
                    break
            except OSError:
                time.sleep(0.1)
        webview.create_window(
            'Linux System Health Monitor',
            url,
            width=1120,
            height=760,
            min_size=(760, 560),
        )
        webview.start()
    finally:
        server.terminate()
        try:
            server.wait(timeout=2)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
