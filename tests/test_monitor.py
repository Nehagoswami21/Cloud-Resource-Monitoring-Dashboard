from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_dashboard_html():
    res = client.get("/")
    assert res.status_code == 200
    assert "Cloud Resource Telemetry Studio" in res.text


def test_metrics_schema():
    res = client.get("/api/metrics")
    assert res.status_code == 200
    data = res.json()
    for key in (
        "hostname",
        "cpu_percent",
        "cpu_cores",
        "memory_percent",
        "disk_percent",
        "net_sent_mb",
        "net_recv_mb",
        "top_processes",
    ):
        assert key in data
    assert isinstance(data["top_processes"], list)
