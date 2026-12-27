# Cloud Resource Monitoring Dashboard

A lightweight, real-time system and cloud resource monitoring dashboard built with **FastAPI**, **psutil**, and **Tailwind CSS**.

## Features
- Real-time CPU, Memory, Disk, and Network I/O metrics (`/api/metrics`)
- Auto-refreshing web dashboard (`/`)

## Getting Started

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000` in your browser.
