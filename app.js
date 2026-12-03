(() => {
  const $ = (id) => document.getElementById(id);
  const history = { cpu: [], memory: [], disk: [] };
  const limits = { cpu: { warning: 85, critical: 95 }, memory: { warning: 88, critical: 95 }, disk: { warning: 90, critical: 97 } };
  const number = (value) => Math.max(0, Math.min(100, Number(value) || 0));
  const size = (bytes) => {
    const units = ['B', 'KB', 'MB', 'GB', 'TB'];
    let value = bytes;
    let unit = 0;
    while (value >= 1024 && unit < units.length - 1) { value /= 1024; unit += 1; }
    return `${value.toFixed(unit > 1 ? 1 : 0)} ${units[unit]}`;
  };
  const setMeter = (id, value) => { $(id).style.width = `${number(value)}%`; };
  const safeText = (value) => String(value ?? '—');

  function updateHistory(key, value) {
    const points = history[key];
    points.push(number(value));
    if (points.length > 20) points.shift();
    const coordinates = points.map((point, index) => {
      const x = points.length === 1 ? 140 : index * 140 / (points.length - 1);
      const y = 27 - point * 0.23;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    });
    $(`${key}History`).setAttribute('points', coordinates.join(' '));
  }

  function updateHealth(metrics) {
    const alerts = Object.entries(metrics).flatMap(([key, value]) => {
      const limit = limits[key];
      if (value >= limit.critical) return [{ key, level: 'critical', value }];
      if (value >= limit.warning) return [{ key, level: 'warning', value }];
      return [];
    });
    const critical = alerts.some((alert) => alert.level === 'critical');
    const banner = $('healthBanner');
    banner.classList.toggle('warning', alerts.length > 0);
    banner.classList.toggle('critical', critical);
    $('healthMark').textContent = critical ? '!' : alerts.length ? '!' : '✓';
    $('healthBadge').textContent = critical ? 'ACTION NEEDED' : alerts.length ? 'CHECK RESOURCES' : 'ALL CLEAR';
    $('healthTitle').textContent = critical ? 'A resource is critically high' : alerts.length ? 'Resource usage needs attention' : 'All monitored resources look healthy';
    $('healthDetail').textContent = alerts.length
      ? alerts.map(({ key, value, level }) => `${key.toUpperCase()} ${Math.round(value)}% (${level})`).join(' · ')
      : 'CPU, memory, and disk are below their alert thresholds.';
  }

  function render(data) {
    $('hostname').textContent = safeText(data.hostname);
    $('uptime').textContent = `Up ${safeText(data.uptime)}`;
    $('cpuValue').textContent = Math.round(data.cpu.percent);
    $('cpuCores').textContent = `${data.cpu.cores} cores`;
    $('loadAverage').textContent = `Load average · ${data.cpu.load.join(' / ')}`;
    setMeter('cpuMeter', data.cpu.percent);
    updateHistory('cpu', data.cpu.percent);
    $('memoryValue').textContent = Math.round(data.memory.percent);
    $('memoryUsed').textContent = `${size(data.memory.used)} used`;
    $('memoryTotal').textContent = `${size(data.memory.total)} total`;
    $('memoryAvailable').textContent = `${size(data.memory.available)} available`;
    setMeter('memoryMeter', data.memory.percent);
    updateHistory('memory', data.memory.percent);
    $('diskValue').textContent = Math.round(data.disk.percent);
    $('diskUsed').textContent = `${size(data.disk.used)} used`;
    $('diskTotal').textContent = `${size(data.disk.total)} total`;
    $('diskMount').textContent = `Root filesystem · ${data.disk.mount}`;
    setMeter('diskMeter', data.disk.percent);
    updateHistory('disk', data.disk.percent);
    updateHealth({ cpu: data.cpu.percent, memory: data.memory.percent, disk: data.disk.percent });
    $('received').textContent = size(data.network.received);
    $('transmitted').textContent = size(data.network.transmitted);
    $('interfaces').textContent = data.network.interfaces.length ? data.network.interfaces.join(', ') : 'No active interface';
    const list = $('processList');
    list.replaceChildren();
    data.processes.forEach((process) => {
      const row = document.createElement('div');
      row.className = 'process-row';
      const name = document.createElement('span');
      name.className = 'process-name';
      name.textContent = process.name;
      const cpu = document.createElement('span');
      cpu.textContent = `${Number(process.cpu).toFixed(1)}%`;
      const memory = document.createElement('span');
      memory.textContent = `${Number(process.memory).toFixed(1)}%`;
      row.append(name, cpu, memory);
      list.append(row);
    });
    $('lastUpdated').textContent = `UPDATED ${new Date(data.timestamp).toLocaleTimeString()}`;
    $('statusText').textContent = 'SYSTEM ONLINE';
    $('statusDot').classList.add('online');
    $('errorMessage').hidden = true;
  }

  async function refresh() {
    try {
      const response = await fetch('/api/health', { cache: 'no-store' });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      render(await response.json());
    } catch (_) {
      $('statusText').textContent = 'SERVICE OFFLINE';
      $('statusDot').classList.remove('online');
      $('errorMessage').hidden = false;
    }
  }

  refresh();
  window.setInterval(refresh, 3000);
})();
