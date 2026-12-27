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
</head>
<body class="bg-slate-50 text-slate-900 min-h-screen p-6">
  <div class="max-w-5xl mx-auto">
    <div class="flex items-center justify-between mb-8">
      <div>
        <h1 class="text-2xl font-bold">Cloud Resource Monitoring Dashboard</h1>
        <p id="host-info" class="text-sm text-slate-500 mt-1">Loading system info...</p>
      </div>
      <span class="px-3 py-1 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-700">Live • 2s</span>
    </div>
    <div class="grid gap-6 md:grid-cols-3">
      <div class="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
        <p class="text-xs font-semibold uppercase text-slate-400">CPU Usage</p>
        <p id="cpu" class="text-3xl font-extrabold text-indigo-600 mt-2">--%</p>
        <p id="cores" class="text-xs text-slate-500 mt-1"></p>
      </div>
      <div class="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
        <p class="text-xs font-semibold uppercase text-slate-400">Memory Usage</p>
        <p id="mem" class="text-3xl font-extrabold text-violet-600 mt-2">--%</p>
        <p id="mem-detail" class="text-xs text-slate-500 mt-1"></p>
      </div>
      <div class="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
        <p class="text-xs font-semibold uppercase text-slate-400">Disk Usage</p>
        <p id="disk" class="text-3xl font-extrabold text-sky-600 mt-2">--%</p>
        <p id="disk-detail" class="text-xs text-slate-500 mt-1"></p>
      </div>
    </div>
  </div>
  <script>
    async function refresh() {
      const res = await fetch('/api/metrics');
      const d = await res.json();
      document.getElementById('host-info').textContent = `${d.hostname} (${d.os})`;
      document.getElementById('cpu').textContent = `${d.cpu_percent}%`;
      document.getElementById('cores').textContent = `${d.cpu_cores} logical cores`;
      document.getElementById('mem').textContent = `${d.memory_percent}%`;
      document.getElementById('mem-detail').textContent = `${d.memory_used_gb} / ${d.memory_total_gb} GB`;
      document.getElementById('disk').textContent = `${d.disk_percent}%`;
      document.getElementById('disk-detail').textContent = `${d.disk_used_gb} / ${d.disk_total_gb} GB`;
    }
    refresh();
    setInterval(refresh, 2000);
  </script>
</body>
</html>"""
