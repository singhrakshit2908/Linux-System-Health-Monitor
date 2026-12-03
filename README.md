# Linux System Health Monitor

A small, dependency-free Linux monitoring dashboard for project demonstrations. It combines the existing Bash report with a live local web app for CPU, memory, disk, network, and top-process information.

## Run the dashboard

Requires Python 3 and standard Linux utilities (`ps`). No Python packages or build step are needed.

```sh
cd Linux-System-Health-Monitor
python3 app.py
```

Open <http://127.0.0.1:8000>. The server binds to loopback, so the dashboard is available only on this computer. It refreshes metrics every three seconds. Stop it with **Ctrl+C**.

The dashboard includes CPU, memory, and disk thresholds, a live health status, and small in-browser history charts. Alerts start at 85% CPU, 88% memory, or 90% disk; critical status starts at 95% CPU/memory or 97% disk. History is kept only in the open browser tab and resets when the page is closed.

## Run the terminal report

```sh
bash monitor.sh
```

The script prints system information, resource usage, network interfaces and traffic, and the top processes by CPU and memory.

## Project structure

- `app.py` — lightweight standard-library HTTP server and Linux metrics API
- `index.html`, `styles.css`, `app.js` — responsive dashboard, health alerts, and short-lived visual history
- `monitor.sh` — terminal-based system health report

The dashboard reads Linux procfs files and uses `ps` for process details. It stores no data and makes no external network requests.
