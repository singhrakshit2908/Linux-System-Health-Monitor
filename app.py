#!/usr/bin/env python3
"""Small, dependency-free local dashboard for Linux system health."""

import json
import os
import shutil
import socket
import subprocess
import time
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read_cpu_times():
    with open('/proc/stat', encoding='utf-8') as proc:
        values = list(map(int, proc.readline().split()[1:]))
    idle = values[3] + (values[4] if len(values) > 4 else 0)
    return sum(values), idle


def cpu_usage():
    start_total, start_idle = read_cpu_times()
    time.sleep(0.12)
    end_total, end_idle = read_cpu_times()
    total_delta = end_total - start_total
    idle_delta = end_idle - start_idle
    percent = 0 if total_delta <= 0 else (total_delta - idle_delta) * 100 / total_delta
    try:
        load = [round(float(item), 2) for item in open('/proc/loadavg', encoding='utf-8').read().split()[:3]]
    except (OSError, ValueError):
        load = [0, 0, 0]
    return {'percent': round(percent, 1), 'cores': os.cpu_count() or 1, 'load': load}


def memory_usage():
    values = {}
    with open('/proc/meminfo', encoding='utf-8') as proc:
        for line in proc:
            key, raw = line.split(':', 1)
            if key in {'MemTotal', 'MemAvailable'}:
                values[key] = int(raw.split()[0]) * 1024
    total = values.get('MemTotal', 0)
    available = values.get('MemAvailable', 0)
    used = max(0, total - available)
    return {'total': total, 'available': available, 'used': used,
            'percent': round(used * 100 / total, 1) if total else 0}


def network_usage():
    received = transmitted = 0
    interfaces = []
    with open('/proc/net/dev', encoding='utf-8') as proc:
        for line in proc.readlines()[2:]:
            name, stats = line.split(':', 1)
            name = name.strip()
            fields = stats.split()
            if name == 'lo' or len(fields) < 9:
                continue
            received += int(fields[0])
            transmitted += int(fields[8])
            state = Path('/sys/class/net', name, 'operstate')
            try:
                if state.read_text(encoding='utf-8').strip() == 'up':
                    interfaces.append(name)
            except OSError:
                pass
    return {'received': received, 'transmitted': transmitted, 'interfaces': interfaces}


def top_processes():
    try:
        result = subprocess.run(
            ['ps', '-eo', 'comm=,pcpu=,pmem=', '--sort=-pcpu'],
            check=True, capture_output=True, text=True, timeout=2,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    processes = []
    for line in result.stdout.splitlines():
        fields = line.split()
        if len(fields) < 3:
            continue
        try:
            processes.append({'name': fields[0][:24], 'cpu': float(fields[-2]), 'memory': float(fields[-1])})
        except ValueError:
            continue
        if len(processes) == 5:
            break
    return processes


def snapshot():
    disk = shutil.disk_usage('/')
    try:
        uptime_seconds = float(Path('/proc/uptime').read_text(encoding='utf-8').split()[0])
    except (OSError, ValueError):
        uptime_seconds = 0
    days, remainder = divmod(int(uptime_seconds), 86400)
    hours, remainder = divmod(remainder, 3600)
    minutes = remainder // 60
    uptime = (f'{days}d ' if days else '') + f'{hours}h {minutes}m'
    return {
        'hostname': socket.gethostname(),
        'uptime': uptime,
        'cpu': cpu_usage(),
        'memory': memory_usage(),
        'disk': {'total': disk.total, 'used': disk.used, 'available': disk.free,
                 'percent': round(disk.used * 100 / disk.total, 1) if disk.total else 0, 'mount': '/'},
        'network': network_usage(),
        'processes': top_processes(),
        'timestamp': datetime.now(timezone.utc).isoformat(),
    }


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        if self.path.partition('?')[0] == '/api/health':
            try:
                body = json.dumps(snapshot()).encode('utf-8')
            except (OSError, ValueError) as error:
                body = json.dumps({'error': str(error)}).encode('utf-8')
                self.send_response(500)
            else:
                self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def log_message(self, _format, *_args):
        pass


def create_server(host='127.0.0.1', port=8000):
    """Create the local dashboard server; port 0 asks the OS for a free port."""
    return ThreadingHTTPServer((host, port), Handler)


if __name__ == '__main__':
    server = create_server()
    print('Linux System Health Monitor: http://127.0.0.1:8000')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nMonitor stopped.')
    finally:
        server.server_close()
