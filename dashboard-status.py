#!/usr/bin/env python3
"""
OpenClaw Dashboard — Status Collector
======================================
Collects system metrics, cron job status, and service health,
then writes them to status.json for the dashboard UI.

Usage:
    python3 dashboard-status.py

Setup (auto-refresh every minute via cron):
    * * * * * /usr/bin/python3 /path/to/openclaw-dashboard/dashboard-status.py
"""

import json
import subprocess
import datetime
import os
import sys
from pathlib import Path

# ── Configuration ──────────────────────────────────────────────────────────────
DASHBOARD_DIR = Path.home() / "openclaw-dashboard"   # Change this to your repo path
OPENCLAW_BIN  = Path.home() / ".npm-global/bin/openclaw"
OPENCLAW_JOBS = Path.home() / ".openclaw/cron/jobs.json"
HISTORY_MAX   = 200   # Max cron history entries to keep

# ── Helpers ────────────────────────────────────────────────────────────────────
def now_vn() -> str:
    import time
    ts = time.time() + 7 * 3600  # UTC+7
    return datetime.datetime.utcfromtimestamp(ts).strftime("%Y-%m-%d %H:%M GMT+7")


# ── System Info ────────────────────────────────────────────────────────────────
def get_system_info() -> dict:
    try:
        import psutil
        cpu    = psutil.cpu_percent(interval=1)
        cpu_c  = psutil.cpu_count()
        ram    = psutil.virtual_memory()
        disk   = psutil.disk_usage('/')
        boot   = psutil.boot_time()
        import time
        up_sec = int(time.time() - boot)
        days   = up_sec // 86400
        hours  = (up_sec % 86400) // 3600
        mins   = (up_sec % 3600) // 60
        uptime = f"{days}d {hours}h {mins}m" if days else f"{hours}h {mins}m"
        return {
            "cpu":    {"percent": round(cpu, 1), "count": cpu_c},
            "ram":    {"used_gb": round(ram.used/1e9, 1), "total_gb": round(ram.total/1e9, 1), "percent": round(ram.percent, 1)},
            "disk":   {"used_gb": round(disk.used/1e9, 1), "total_gb": round(disk.total/1e9, 1), "percent": round(disk.percent, 1)},
            "uptime": uptime,
            "hostname": os.uname().nodename,
        }
    except ImportError:
        return {"error": "psutil not installed — run: pip install psutil"}
    except Exception as e:
        return {"error": str(e)}


# ── OpenClaw Cron ──────────────────────────────────────────────────────────────
def get_cron_models() -> dict:
    """Load model per job from OpenClaw jobs.json."""
    model_map = {}
    try:
        if not OPENCLAW_JOBS.exists():
            return model_map
        data = json.loads(OPENCLAW_JOBS.read_text())
        for job in data.get("jobs", []):
            jid   = job.get("id", "")
            name  = job.get("name", "")
            model = job.get("payload", {}).get("model") or job.get("model") or ""
            if jid:  model_map[jid]  = model
            if name: model_map[name] = model
    except Exception:
        pass
    return model_map


def get_openclaw_cron() -> list:
    """Parse `openclaw cron list` output into structured data."""
    try:
        result = subprocess.run(
            [str(OPENCLAW_BIN), "cron", "list"],
            capture_output=True, text=True, timeout=15
        )
        output = result.stdout.strip()
        cron_models = get_cron_models()
        jobs = []

        for line in output.split("\n"):
            line = line.strip()
            if not line or line.startswith("ID"):
                continue
            parts = line.split()
            if len(parts) < 6:
                continue

            job_id = parts[0]
            if len(job_id) != 36 or job_id.count("-") != 4:
                continue

            status = "idle"
            status_idx = -1
            for i, p in enumerate(parts):
                if p in ("ok", "error", "idle"):
                    status = p; status_idx = i; break
            if status_idx == -1:
                continue

            cron_idx = next((i for i, p in enumerate(parts) if p == "cron" and i > 1), -1)
            name = " ".join(parts[1:cron_idx]) if cron_idx > 1 else parts[1]

            exact_idx = next((i for i, p in enumerate(parts) if "(exact)" in p), -1)
            schedule = " ".join(parts[cron_idx:exact_idx + 1]) if exact_idx > cron_idx else "unknown"

            next_run = last_run = "-"
            if exact_idx >= 0 and exact_idx + 1 < len(parts):
                remaining = parts[exact_idx + 1:status_idx]
                if len(remaining) >= 2 and remaining[0] == "in":
                    next_run = f"in {remaining[1]}"
                    if len(remaining) >= 4 and remaining[-1] == "ago":
                        last_run = f"{remaining[2]} ago"

            jobs.append({
                "id":       job_id,
                "name":     name,
                "schedule": schedule,
                "next_run": next_run,
                "last_run": last_run,
                "status":   status,
                "model":    cron_models.get(job_id) or cron_models.get(name) or "unknown",
            })

        return jobs
    except Exception as e:
        return [{"error": str(e)}]


# ── Cron History ───────────────────────────────────────────────────────────────
def get_cron_history() -> list:
    history_file = DASHBOARD_DIR / "cron-history.json"
    try:
        if history_file.exists():
            return json.loads(history_file.read_text())
    except Exception:
        pass
    return []


def write_cron_history(current_jobs: list) -> list:
    """Append current cron run states to history (keeps last HISTORY_MAX entries)."""
    import time
    history = get_cron_history()
    ts = int(time.time())
    for job in current_jobs:
        if isinstance(job, dict) and "error" not in job:
            history.append({
                "job_id": job["id"],
                "ts":     ts,
                "status": job["status"],
            })
    history = history[-HISTORY_MAX:]
    try:
        (DASHBOARD_DIR / "cron-history.json").write_text(json.dumps(history))
    except Exception:
        pass
    return history


# ── Services ───────────────────────────────────────────────────────────────────
def get_services() -> dict:
    """Check running status of key services."""
    services = {}

    # OpenClaw daemon
    r = subprocess.run(["pgrep", "-f", "openclaw.*gateway"], capture_output=True)
    services["openclaw"] = {"running": r.returncode == 0}

    # Chrome / browser relay
    r = subprocess.run(["pgrep", "-f", "google-chrome|chromium"], capture_output=True)
    services["chrome"] = {"running": r.returncode == 0}

    # Website (optional — checks if your site is reachable)
    try:
        import urllib.request
        urllib.request.urlopen("https://example.com", timeout=5)
        services["website"] = {"online": True}
    except Exception:
        services["website"] = {"online": False}

    return services


# ── Recent Logs ────────────────────────────────────────────────────────────────
def get_recent_logs(n: int = 30) -> list:
    """Tail the dashboard log file."""
    log_file = DASHBOARD_DIR / "logs" / "dashboard.log"
    entries = []
    try:
        if log_file.exists():
            lines = log_file.read_text().splitlines()[-n:]
            for line in lines:
                entries.append({"label": "DASH", "text": line})
    except Exception:
        pass
    return entries


# ── Main ───────────────────────────────────────────────────────────────────────
def main():
    print(f"[{now_vn()}] Collecting dashboard status...")
    DASHBOARD_DIR.mkdir(parents=True, exist_ok=True)

    cron_jobs = get_openclaw_cron()
    history   = write_cron_history(cron_jobs)

    status = {
        "generated_at_vn": now_vn(),
        "system":          get_system_info(),
        "services":        get_services(),
        "openclaw_cron":   cron_jobs,
        "cron_history":    history[-50:],   # last 50 in payload
        "recent_logs":     get_recent_logs(),
    }

    out_path = DASHBOARD_DIR / "status.json"
    out_path.write_text(json.dumps(status, ensure_ascii=False, indent=2))
    print(f"✅ Status written to {out_path}")
    print(f"   System: {status['system'].get('hostname','?')} | "
          f"Cron jobs: {len(cron_jobs)}")


if __name__ == "__main__":
    main()
