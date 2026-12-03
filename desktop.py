#!/usr/bin/env python3
"""Open the Linux System Health Monitor in a native desktop window."""

import threading

from app import create_server


def main():
    try:
        import webview
    except ImportError:
        print('Desktop mode needs pywebview. Install it with: python3 -m pip install -r requirements.txt')
        return 1

    server = create_server(port=0)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    address, port = server.server_address[:2]
    url = f'http://{address}:{port}'

    try:
        webview.create_window(
            'Linux System Health Monitor',
            url,
            width=1120,
            height=760,
            min_size=(760, 560),
        )
        webview.start()
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=2)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
