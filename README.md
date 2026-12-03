# Linux System Health Monitor

A lightweight Linux monitoring project for project demonstrations. It combines the existing Bash report with a local dashboard for CPU, memory, disk, network, and top-process information. Run it in a browser with Python alone, or optionally open it in a desktop window with pywebview.

## Run the dashboard

Requires Python 3 and standard Linux utilities (`ps`). No Python packages or build step are needed.

```sh
cd Linux-System-Health-Monitor
python3 app.py
```

Open <http://127.0.0.1:8000>. The server binds to loopback, so the dashboard is available only on this computer. It refreshes metrics every three seconds. Stop it with **Ctrl+C**.

The dashboard includes CPU, memory, and disk thresholds, a live health status, and small in-browser history charts. Alerts start at 85% CPU, 88% memory, or 90% disk; critical status starts at 95% CPU/memory or 97% disk. History is kept only in the open browser tab and resets when the page is closed.

## Run in a desktop window (optional)

Desktop mode uses pywebview and your Linux system's GTK/WebKit webview runtime. Include system packages in the environment so pywebview can access the GTK bindings, then install the Python dependency and launch the window:

```sh
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python desktop.py
```

If pywebview reports missing GTK or WebKit libraries, install the GTK 3 and WebKit2GTK runtime packages for your Linux distribution. The browser-based command above remains available without pywebview.

On Debian/Ubuntu, if creating the virtual environment fails because `ensurepip` is missing, install the matching venv package first (for example, `sudo apt install python3-venv`), then rerun the setup commands above.

## Run the terminal report

```sh
bash monitor.sh
```

The script prints system information, resource usage, network interfaces and traffic, and the top processes by CPU and memory.

## Project structure

- `app.py` — lightweight standard-library HTTP server and Linux metrics API
- `desktop.py` — optional pywebview desktop window
- `requirements.txt` — optional desktop dependency
- `index.html`, `styles.css`, `app.js` — responsive dashboard, health alerts, and short-lived visual history
- `monitor.sh` — terminal-based system health report

The dashboard reads Linux procfs files and uses `ps` for process details. It stores no data and makes no external network requests.
