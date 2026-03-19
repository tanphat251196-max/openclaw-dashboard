#!/bin/bash
# ─────────────────────────────────────────────
#  OpenClaw Dashboard — Deploy Script
#  Collects status then pushes to GitHub Pages
# ─────────────────────────────────────────────

DASHBOARD_DIR="$HOME/openclaw-dashboard"

# 1. Collect fresh status data
python3 "$DASHBOARD_DIR/dashboard-status.py"

# 2. Commit and push
cd "$DASHBOARD_DIR" || exit 1
git add status.json cron-history.json
git commit -m "update: $(date '+%Y-%m-%d %H:%M')" --allow-empty
git push origin main

echo "✅ Dashboard deployed!"
