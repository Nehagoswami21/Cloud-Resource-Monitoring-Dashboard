from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import psutil
import platform
import time

app = FastAPI(title="Cloud Resource Monitoring Dashboard")


@app.get("/api/metrics")
def get_metrics():
    cpu_percent = psutil.cpu_percent(interval=0.2)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    net = psutil.net_io_counters()
    uptime_sec = int(time.time() - psutil.boot_time())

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
  <title>Cloud Resource Monitoring Dashboard</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
</head>
<body class="bg-slate-50 text-slate-900 min-h-screen p-6">
  <div class="max-w-6xl mx-auto space-y-6">
    <div class="flex flex-wrap items-center justify-between gap-4">
      <div>
        <h1 class="text-2xl font-bold tracking-tight">Cloud Resource Monitoring Dashboard</h1>
        <p id="host-info" class="text-sm text-slate-500 mt-1">Connecting to node...</p>
      </div>
      <div class="flex items-center gap-3">
        <span id="uptime" class="px-3 py-1 rounded-full text-xs font-medium bg-slate-200 text-slate-700">Uptime: --</span>
        <span class="px-3 py-1 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-700">Live • 2s</span>
      </div>
    </div>

    <div id="alert-box" class="hidden rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-800 font-medium"></div>

    <div class="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
      <div class="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
        <p class="text-xs font-semibold uppercase text-slate-400">CPU Usage</p>
        <p id="cpu" class="text-3xl font-extrabold text-indigo-600 mt-2">--%</p>
        <p id="cores" class="text-xs text-slate-500 mt-1"></p>
      </div>
      <div class="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
        <p class="text-xs font-semibold uppercase text-slate-400">Memory Usage</p>
        <p id="mem" class="text-3xl font-extrabold text-violet-600 mt-2">--%</p>
        <p id="mem-detail" class="text-xs text-slate-500 mt-1"></p>
      </div>
      <div class="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
        <p class="text-xs font-semibold uppercase text-slate-400">Disk Usage</p>
        <p id="disk" class="text-3xl font-extrabold text-sky-600 mt-2">--%</p>
        <p id="disk-detail" class="text-xs text-slate-500 mt-1"></p>
      </div>
      <div class="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
        <p class="text-xs font-semibold uppercase text-slate-400">Network I/O</p>
        <p id="net" class="text-xl font-bold text-emerald-600 mt-2">-- MB</p>
        <p id="net-detail" class="text-xs text-slate-500 mt-1"></p>
      </div>
    </div>

    <div class="grid gap-6 lg:grid-cols-3">
      <div class="lg:col-span-2 bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
        <h2 class="text-sm font-bold text-slate-700 mb-3">Real-Time CPU &amp; Memory (%)</h2>
        <canvas id="metricsChart" height="120"></canvas>
      </div>

      <div class="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
        <h2 class="text-sm font-bold text-slate-700 mb-3">Top Processes</h2>
        <table class="w-full text-xs text-left">
          <thead class="text-slate-400 border-b border-slate-100">
            <tr><th class="py-2">Process</th><th class="py-2">PID</th><th class="py-2 text-right">MEM%</th></tr>
          </thead>
          <tbody id="proc-body" class="divide-y divide-slate-100"></tbody>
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
          { label: 'CPU %', data: cpuData, borderColor: '#4f46e5', tension: 0.3, fill: false },
          { label: 'Memory %', data: memData, borderColor: '#7c3aed', tension: 0.3, fill: false }
        ]
      },
      options: { animation: false, scales: { y: { min: 0, max: 100 } } }
    });

    async function refresh() {
      const res = await fetch('/api/metrics');
      const d = await res.json();
      document.getElementById('host-info').textContent = `${d.hostname} (${d.os})`;
      document.getElementById('uptime').textContent = `Uptime: ${d.uptime_hours}h`;
      document.getElementById('cpu').textContent = `${d.cpu_percent}%`;
      document.getElementById('cores').textContent = `${d.cpu_cores} logical cores`;
      document.getElementById('mem').textContent = `${d.memory_percent}%`;
      document.getElementById('mem-detail').textContent = `${d.memory_used_gb} / ${d.memory_total_gb} GB`;
      document.getElementById('disk').textContent = `${d.disk_percent}%`;
      document.getElementById('disk-detail').textContent = `${d.disk_used_gb} / ${d.disk_total_gb} GB`;
      document.getElementById('net').textContent = `${d.net_recv_mb} MB ↓`;
      document.getElementById('net-detail').textContent = `Sent: ${d.net_sent_mb} MB ↑`;

      const alerts = [];
      if (d.cpu_percent > 80) alerts.push(`High CPU (${d.cpu_percent}%)`);
      if (d.memory_percent > 80) alerts.push(`High Memory (${d.memory_percent}%)`);
      if (d.disk_percent > 80) alerts.push(`High Disk Usage (${d.disk_percent}%)`);
      const alertBox = document.getElementById('alert-box');
      if (alerts.length) {
        alertBox.textContent = '⚠️ Alert: ' + alerts.join(' • ');
        alertBox.classList.remove('hidden');
      } else {
        alertBox.classList.add('hidden');
      }

      const now = new Date().toLocaleTimeString();
      labels.push(now); cpuData.push(d.cpu_percent); memData.push(d.memory_percent);
      if (labels.length > 20) { labels.shift(); cpuData.shift(); memData.shift(); }
      chart.update();

      document.getElementById('proc-body').innerHTML = d.top_processes.map(p =>
        `<tr><td class="py-2 font-medium text-slate-700 truncate max-w-[110px]">${p.name}</td><td class="py-2 text-slate-400">${p.pid}</td><td class="py-2 text-right font-semibold">${p.mem}%</td></tr>`
      ).join('');
    }
    refresh();
    setInterval(refresh, 2000);
  </script>
</body>
</html>"""
