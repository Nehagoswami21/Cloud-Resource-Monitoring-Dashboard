import os
import platform
import time
import psutil
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

app = FastAPI(title="Cloud Resource Monitoring Dashboard", version="2.0.0")


@app.get("/health")
def health():
    return {"status": "ok", "service": "cloud-resource-monitor"}


@app.get("/api/metrics")
def get_metrics():
    cpu_percent = psutil.cpu_percent(interval=0.2)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage(os.path.abspath(os.sep))
    net = psutil.net_io_counters()
    uptime_sec = max(0, int(time.time() - psutil.boot_time()))

    processes = []
    for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"]):
        try:
            info = p.info
            processes.append({
                "pid": info["pid"],
                "name": info["name"] or "unknown",
                "cpu": round(info["cpu_percent"] or 0.0, 1),
                "mem": round(info["memory_percent"] or 0.0, 1),
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    processes.sort(key=lambda x: (x["mem"], x["cpu"]), reverse=True)

    return {
        "hostname": platform.node(),
        "os": f"{platform.system()} {platform.release()}",
        "cpu_percent": cpu_percent,
        "cpu_cores": psutil.cpu_count(logical=True),
        "memory_percent": memory.percent,
        "memory_used_gb": round(memory.used / (1024 ** 3), 2),
        "memory_total_gb": round(memory.total / (1024 ** 3), 2),
        "disk_percent": disk.percent,
        "disk_used_gb": round(disk.used / (1024 ** 3), 2),
        "disk_total_gb": round(disk.total / (1024 ** 3), 2),
        "net_sent_mb": round(net.bytes_sent / (1024 ** 2), 2),
        "net_recv_mb": round(net.bytes_recv / (1024 ** 2), 2),
        "uptime_hours": round(uptime_sec / 3600, 1),
        "top_processes": processes[:6],
        "timestamp": int(time.time()),
    }


@app.get("/", response_class=HTMLResponse)
def dashboard():
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Cloud Resource Telemetry Studio</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <style>
    body {
      background: radial-gradient(circle at 78% 14%, rgba(29, 78, 216, 0.24), transparent 44%),
                  radial-gradient(circle at 18% 84%, rgba(14, 165, 233, 0.16), transparent 42%),
                  linear-gradient(160deg, #090d16 0%, #0f1626 55%, #0a1120 100%);
    }
    .spatial-glass {
      background: rgba(15, 23, 42, 0.5);
      backdrop-filter: blur(20px) saturate(140%);
      -webkit-backdrop-filter: blur(20px) saturate(140%);
      border: 1px solid rgba(255, 255, 255, 0.12);
      box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.14), 0 18px 42px -12px rgba(0, 0, 0, 0.6);
    }
  </style>
</head>
<body class="text-slate-100 min-h-screen p-4 sm:p-6">
  <div class="max-w-7xl mx-auto space-y-5">
    <header class="spatial-glass rounded-2xl px-5 py-4 flex flex-wrap items-center justify-between gap-4">
      <div class="flex items-center gap-3">
        <span class="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-sky-400 via-blue-500 to-indigo-600 text-xs font-extrabold text-white border border-white/30 shadow-[0_0_18px_rgba(56,189,248,0.65)]">
          OPS
        </span>
        <div>
          <h1 class="text-lg sm:text-xl font-bold tracking-tight text-white">Cloud Resource Telemetry Studio</h1>
          <p id="host-info" class="text-xs text-slate-400 mt-0.5">Connecting to host node...</p>
        </div>
      </div>
      <div class="flex flex-wrap items-center gap-2.5">
        <span id="uptime" class="rounded-full border border-white/15 bg-white/[0.06] px-3 py-1 text-xs font-medium text-slate-200">Uptime: --</span>
        <select id="poll-rate" class="rounded-xl border border-white/15 bg-slate-900 px-3 py-1 text-xs font-semibold text-sky-300 outline-none">
          <option value="2000">Stream: 2s</option>
          <option value="5000">Stream: 5s</option>
          <option value="0">Paused</option>
        </select>
        <span id="live-pill" class="inline-flex items-center gap-1.5 rounded-full border border-emerald-400/40 bg-emerald-500/15 px-3 py-1 text-xs font-semibold text-emerald-300">
          <span class="h-2 w-2 rounded-full bg-emerald-400"></span> Live
        </span>
      </div>
    </header>

    <div id="alert-box" class="hidden rounded-xl border border-amber-400/40 bg-amber-500/15 px-4 py-3 text-xs font-semibold text-amber-200"></div>

    <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <div class="spatial-glass rounded-2xl p-5">
        <p class="text-xs font-semibold text-slate-300">CPU Utilization</p>
        <p id="cpu" class="text-3xl font-extrabold text-sky-300 mt-2">--%</p>
        <div class="h-1.5 w-full rounded-full bg-white/10 overflow-hidden mt-2.5">
          <div id="cpu-bar" class="h-full rounded-full bg-sky-400 transition-all duration-300" style="width: 0%"></div>
        </div>
        <p id="cores" class="text-xs text-slate-400 mt-1.5">-- cores</p>
      </div>
      <div class="spatial-glass rounded-2xl p-5">
        <p class="text-xs font-semibold text-slate-300">Memory Allocation</p>
        <p id="mem" class="text-3xl font-extrabold text-indigo-300 mt-2">--%</p>
        <div class="h-1.5 w-full rounded-full bg-white/10 overflow-hidden mt-2.5">
          <div id="mem-bar" class="h-full rounded-full bg-indigo-400 transition-all duration-300" style="width: 0%"></div>
        </div>
        <p id="mem-detail" class="text-xs text-slate-400 mt-1.5">-- GB</p>
      </div>
      <div class="spatial-glass rounded-2xl p-5">
        <p class="text-xs font-semibold text-slate-300">Disk Capacity</p>
        <p id="disk" class="text-3xl font-extrabold text-amber-300 mt-2">--%</p>
        <div class="h-1.5 w-full rounded-full bg-white/10 overflow-hidden mt-2.5">
          <div id="disk-bar" class="h-full rounded-full bg-amber-400 transition-all duration-300" style="width: 0%"></div>
        </div>
        <p id="disk-detail" class="text-xs text-slate-400 mt-1.5">-- GB</p>
      </div>
      <div class="spatial-glass rounded-2xl p-5">
        <p class="text-xs font-semibold text-slate-300">Network Throughput</p>
        <p id="net" class="text-2xl font-extrabold text-emerald-300 mt-2">-- MB</p>
        <p id="net-detail" class="text-xs text-slate-400 mt-1">Sent: -- MB</p>
      </div>
    </div>

    <div class="grid gap-5 lg:grid-cols-3">
      <div class="lg:col-span-2 spatial-glass rounded-2xl p-5">
        <div class="flex items-center justify-between mb-3">
          <h2 class="text-sm font-bold text-white">Real-Time CPU &amp; Memory Stream (%)</h2>
          <span class="text-[11px] text-slate-400">Rolling 20 samples</span>
        </div>
        <canvas id="metricsChart" height="120"></canvas>
      </div>

      <div class="spatial-glass rounded-2xl p-5">
        <div class="flex items-center justify-between gap-2 mb-3">
          <h2 class="text-sm font-bold text-white">Top Processes</h2>
          <input id="proc-filter" type="text" placeholder="Filter..." class="w-28 rounded-lg border border-white/15 bg-white/[0.06] px-2.5 py-1 text-xs text-white placeholder-slate-400 outline-none focus:border-sky-400/60" />
        </div>
        <table class="w-full text-xs text-left">
          <thead class="text-slate-400 border-b border-white/10">
            <tr><th class="py-2">Process</th><th class="py-2">PID</th><th class="py-2 text-right">MEM%</th></tr>
          </thead>
          <tbody id="proc-body" class="divide-y divide-white/10"></tbody>
        </table>
      </div>
    </div>
  </div>

  <script>
    const labels = [], cpuData = [], memData = [];
    const chart = new Chart(document.getElementById('metricsChart'), {
      type: 'line',
      data: {
        labels,
        datasets: [
          { label: 'CPU %', data: cpuData, borderColor: '#38bdf8', backgroundColor: 'rgba(56, 189, 248, 0.14)', tension: 0.35, fill: true },
          { label: 'Memory %', data: memData, borderColor: '#a78bfa', backgroundColor: 'rgba(167, 139, 250, 0.12)', tension: 0.35, fill: true }
        ]
      },
      options: {
        animation: false,
        plugins: { legend: { labels: { color: '#cbd5e1' } } },
        scales: {
          x: { ticks: { color: '#94a3b8' }, grid: { color: 'rgba(255,255,255,0.06)' } },
          y: { min: 0, max: 100, ticks: { color: '#94a3b8' }, grid: { color: 'rgba(255,255,255,0.08)' } }
        }
      }
    });

    let timerId = null;
    let lastProcesses = [];

    function renderProcesses() {
      const q = (document.getElementById('proc-filter').value || '').trim().toLowerCase();
      const filtered = q
        ? lastProcesses.filter(p => (p.name || '').toLowerCase().includes(q) || String(p.pid).includes(q))
        : lastProcesses;
      const tbody = document.getElementById('proc-body');
      tbody.replaceChildren();
      for (const p of filtered) {
        const tr = document.createElement('tr');
        const tdName = document.createElement('td');
        tdName.className = 'py-2 font-medium text-slate-200 truncate max-w-[130px]';
        tdName.textContent = p.name;
        const tdPid = document.createElement('td');
        tdPid.className = 'py-2 font-mono text-slate-400';
        tdPid.textContent = p.pid;
        const tdMem = document.createElement('td');
        tdMem.className = 'py-2 text-right font-semibold text-sky-300';
        tdMem.textContent = `${p.mem}%`;
        tr.append(tdName, tdPid, tdMem);
        tbody.appendChild(tr);
      }
    }

    async function refresh() {
      const res = await fetch('/api/metrics');
      const d = await res.json();
      document.getElementById('host-info').textContent = `${d.hostname} (${d.os})`;
      document.getElementById('uptime').textContent = `Uptime: ${d.uptime_hours}h`;
      document.getElementById('cpu').textContent = `${d.cpu_percent}%`;
      document.getElementById('cpu-bar').style.width = `${Math.min(100, d.cpu_percent)}%`;
      document.getElementById('cores').textContent = `${d.cpu_cores} logical cores`;
      document.getElementById('mem').textContent = `${d.memory_percent}%`;
      document.getElementById('mem-bar').style.width = `${Math.min(100, d.memory_percent)}%`;
      document.getElementById('mem-detail').textContent = `${d.memory_used_gb} / ${d.memory_total_gb} GB`;
      document.getElementById('disk').textContent = `${d.disk_percent}%`;
      document.getElementById('disk-bar').style.width = `${Math.min(100, d.disk_percent)}%`;
      document.getElementById('disk-detail').textContent = `${d.disk_used_gb} / ${d.disk_total_gb} GB`;
      document.getElementById('net').textContent = `${d.net_recv_mb} MB ↓`;
      document.getElementById('net-detail').textContent = `Sent: ${d.net_sent_mb} MB ↑`;

      const alerts = [];
      if (d.cpu_percent > 80) alerts.push(`High CPU (${d.cpu_percent}%)`);
      if (d.memory_percent > 80) alerts.push(`High Memory (${d.memory_percent}%)`);
      if (d.disk_percent > 80) alerts.push(`High Disk Usage (${d.disk_percent}%)`);
      const alertBox = document.getElementById('alert-box');
      if (alerts.length) {
        alertBox.textContent = 'Alert: ' + alerts.join(' • ');
        alertBox.classList.remove('hidden');
      } else {
        alertBox.classList.add('hidden');
      }

      const now = new Date().toLocaleTimeString();
      labels.push(now); cpuData.push(d.cpu_percent); memData.push(d.memory_percent);
      if (labels.length > 20) { labels.shift(); cpuData.shift(); memData.shift(); }
      chart.update();

      lastProcesses = d.top_processes || [];
      renderProcesses();
    }

    document.getElementById('proc-filter').addEventListener('input', renderProcesses);

    function resetPolling() {
      if (timerId) clearInterval(timerId);
      const ms = Number(document.getElementById('poll-rate').value);
      const pill = document.getElementById('live-pill');
      if (ms > 0) {
        timerId = setInterval(refresh, ms);
        pill.textContent = 'Live';
      } else {
        timerId = null;
        pill.textContent = 'Paused';
      }
    }

    document.getElementById('poll-rate').addEventListener('change', resetPolling);
    refresh();
    resetPolling();
  </script>
</body>
</html>"""
