# Linux System Health Monitor

A Linux system monitor built around Bash and Linux tools. The main `monitor.sh` command prints a terminal report, and can also start the Bash-backed local dashboard for CPU, memory, disk, network, and top-process information. The browser dashboard uses small JavaScript and CSS files; a Python pywebview launcher is available as an optional desktop convenience.

## Run the terminal monitor

```sh
./monitor.sh
```

This prints system information, CPU and memory use, disk space, network traffic, and the top processes.

## Run the browser dashboard

Requires Bash and Linux utilities (`ps`, `df`, `awk`, `jq`, and `socat`). The browser dashboard does not need Python or a build step.

```sh
./monitor.sh --serve
```

Open <http://127.0.0.1:8000>. The server binds to loopback, so the dashboard is available only on this computer. It refreshes metrics every three seconds. Stop it with **Ctrl+C**.

The dashboard includes CPU, memory, and disk thresholds, a live health status, and small in-browser history charts. Alerts start at 85% CPU, 88% memory, or 90% disk; critical status starts at 95% CPU/memory or 97% disk. History is kept only in the open browser tab and resets when the page is closed.

## Run in a desktop window (optional)

Desktop mode uses a small Python pywebview launcher around the same Bash dashboard service. It also requires `socat` and `jq`, plus your Linux system's GTK/WebKit webview runtime. Include system packages in the environment so pywebview can access the GTK bindings, then install the Python dependency and launch the window:

```sh
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python desktop.py
```

If pywebview reports missing GTK or WebKit libraries, install the GTK 3 and WebKit2GTK runtime packages for your Linux distribution. The browser-based command above remains available without pywebview.

On Debian/Ubuntu, if creating the virtual environment fails because `ensurepip` is missing, install the matching venv package first (for example, `sudo apt install python3-venv`), then rerun the setup commands above.

## Project structure

- `monitor.sh` — main Bash command for the terminal report and dashboard launcher
- `app.sh` — Bash metrics collector and local dashboard HTTP service (uses `socat` and `jq`)
- `desktop.py` and `requirements.txt` — optional pywebview desktop launcher and its Python dependency
- `index.html`, `styles.css`, `app.js` — responsive dashboard, health alerts, and short-lived visual history

The dashboard reads Linux procfs files and uses `ps` for process details. It stores no data and makes no external network requests. The browser service binds to `127.0.0.1` by default.
