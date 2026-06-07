"""Tests for demo mode."""

import json
import subprocess
import sys
from pathlib import Path

from cost_platform.config import Config
from cost_platform.runner import run_scan

ROOT = Path(__file__).resolve().parents[1]


def test_demo_scan_generates_recommendations():
    config = Config(mode="demo-seeded")
    result = run_scan(config, persist_s3=False)
    assert result.mode == "demo-seeded"
    assert result.cost_data["source"] == "demo-seeded"
    assert len(result.recommendations) > 0


def test_demo_script_writes_report(tmp_path, monkeypatch):
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "run_demo.py")],
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )
    assert result.returncode == 0
    report = reports / "recommendations.md"
    assert report.exists()
    content = report.read_text()
    assert "Demo Mode" in content or "demo" in content.lower()
    assert "Synthetic" in content


def test_demo_scan_result_json_schema():
    config = Config(mode="demo-seeded")
    result = run_scan(config, persist_s3=False)
    data = result.to_dict()
    assert "cost_data" in data
    assert "metrics_data" in data
    assert "resources_data" in data
    assert isinstance(data["recommendations"], list)
