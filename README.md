# OpenClaw Dashboard

A cyberpunk-themed PWA dashboard for monitoring your [OpenClaw](https://openclaw.ai) agent — real-time cron job status, system resources, service health, model configuration, and live logs.

![Dashboard Preview](https://img.shields.io/badge/UI-Cyberpunk%20Terminal-00ff00?style=for-the-badge&labelColor=000000)
![PWA](https://img.shields.io/badge/PWA-Installable-00ff00?style=for-the-badge&labelColor=000000)
![License](https://img.shields.io/badge/License-MIT-00ff00?style=for-the-badge&labelColor=000000)

---

## Features

- 📊 **System Monitor** — CPU, RAM, disk usage, uptime with progress bars
- ⏱ **Cron Job Status** — All OpenClaw cron jobs: schedule, last run, next run, status badge
- 🤖 **Model Config** — Which AI model each cron job uses, grouped by model tier
- 🗓 **Run History Heatmap** — Visual 24h run history for each job
- 📝 **Live Log Viewer** — Tail your dashboard log in real-time
- 🌙 **Cyberpunk UI** — Green-on-black terminal aesthetic with scanline effect
- 📱 **PWA** — Install on mobile or desktop like a native app
- 🔄 **Auto-refresh** — Updates every 60 seconds automatically

---

## How It Works

```
[Your Machine]                          [GitHub Pages]
    │                                        │
    ├── dashboard-status.py   ──push──►  status.json
    │   (runs every minute via cron)          │
    │                                         ▼
    └── openclaw cron list             index.html (UI)
        + psutil (system info)    ◄──fetch── browser / phone
```

`dashboard-status.py` collects data from your machine → writes `status.json` → pushes to GitHub → the web UI fetches and renders it. No server needed — GitHub Pages is free static hosting.

---

## Quick Start

### Prerequisites
- [OpenClaw](https://openclaw.ai) installed and running
- Python 3.8+ with `pip`
- Git configured with GitHub access
- A GitHub account

---

### Step 1 — Fork or clone this repo

```bash
# Option A: Use this as a template
git clone https://github.com/YOUR_USERNAME/openclaw-dashboard.git ~/openclaw-dashboard
cd ~/openclaw-dashboard

# Option B: Create a fresh repo
mkdir ~/openclaw-dashboard && cd ~/openclaw-dashboard
git init
# Copy all files from this template here
git remote add origin https://github.com/YOUR_USERNAME/openclaw-dashboard.git
```

---

### Step 2 — Install Python dependency

```bash
pip install psutil
```

---

### Step 3 — Configure paths

Open `dashboard-status.py` and update the config section at the top:

```python
# ── Configuration ──
DASHBOARD_DIR = Path.home() / "openclaw-dashboard"   # ← your repo path
OPENCLAW_BIN  = Path.home() / ".npm-global/bin/openclaw"  # ← openclaw binary
```

Find your OpenClaw binary path:
```bash
which openclaw
```

Optional — update the website check URL in `get_services()`:
```python
urllib.request.urlopen("https://your-website.com", timeout=5)
```
Or remove that block if you don't have a website to monitor.

---

### Step 4 — Enable GitHub Pages

1. Push this repo to GitHub:
```bash
git add -A
git commit -m "initial: openclaw dashboard"
git push origin main
```

2. Go to your repo on GitHub → **Settings** → **Pages**
3. Under **Source**, select `Deploy from a branch`
4. Choose branch: `main`, folder: `/ (root)`
5. Click **Save**

Your dashboard will be live at:
```
https://YOUR_USERNAME.github.io/openclaw-dashboard/
```

---

### Step 5 — Set up auto-update (cron)

Add this to your crontab to collect and push data every minute:

```bash
crontab -e
```

Add this line:
```bash
* * * * * cd $HOME/openclaw-dashboard && python3 dashboard-status.py && bash deploy.sh >> logs/dashboard.log 2>&1
```

Or if you prefer every 5 minutes (less GitHub API usage):
```bash
*/5 * * * * cd $HOME/openclaw-dashboard && python3 dashboard-status.py && bash deploy.sh >> logs/dashboard.log 2>&1
```

Create the logs folder:
```bash
mkdir -p ~/openclaw-dashboard/logs
```

---

### Step 6 — Install as PWA (optional)

**On mobile (Android/iOS):**
1. Open your dashboard URL in Chrome/Safari
2. Tap the **Share** button → **Add to Home Screen**
3. The dashboard installs as an app with the OpenClaw icon

**On desktop (Chrome/Edge):**
1. Open your dashboard URL
2. Click the **install icon** (⊕) in the address bar
3. Click **Install**

---

## File Structure

```
openclaw-dashboard/
├── index.html            ← Dashboard UI (single-file PWA)
├── manifest.json         ← PWA manifest (name, icon, colors)
├── sw.js                 ← Service worker (offline support)
├── icons/
│   ├── icon-192.png      ← PWA icon (192×192)
│   └── icon-512.png      ← PWA icon (512×512)
├── status.json           ← Live data (updated by script)
├── cron-history.json     ← 24h run history (updated by script)
├── dashboard-status.py   ← Data collector script
├── deploy.sh             ← Git push helper
├── .gitignore
└── README.md
```

---

## Customization

### Add a custom service to monitor

In `dashboard-status.py`, find `get_services()` and add your service:

```python
# Example: check if your Telegram bot is running
r = subprocess.run(["pgrep", "-f", "my-bot.py"], capture_output=True)
services["my_bot"] = {"running": r.returncode == 0}
```

Then in `index.html`, find the `renderServices()` function and add to the `items` array:

```javascript
{ key: 'my_bot', label: 'My Telegram Bot' },
```

---

### Add a custom tab

1. Add a nav item in the sidebar HTML:
```html
<div class="nav-item" onclick="switchTab('mytab', this)">
  <span class="arrow">▸</span> MY TAB
</div>
```

2. Add the tab content:
```html
<div class="tab-content" id="tab-mytab">
  <div class="section-header">// MY CUSTOM DATA</div>
  <div id="my-content">Loading...</div>
</div>
```

3. Add a render function in JavaScript:
```javascript
function renderMyTab(data) {
  document.getElementById('my-content').innerHTML = `<p>${data.my_field}</p>`;
}
```

4. Call it from `renderAll(d)`:
```javascript
renderMyTab(d);
```

---

### Change the color scheme

In the `<style>` block at the top of `index.html`, update the CSS variables:

```css
:root {
  --green:      #00ff00;   /* primary accent color */
  --green-dim:  #00aa00;   /* secondary/muted */
  --green-dark: #003300;   /* borders, backgrounds */
  --red:        #ff3333;   /* error states */
  --yellow:     #ffff00;   /* idle/warning states */
  --bg:         #000000;   /* page background */
}
```

Example — blue theme:
```css
:root {
  --green:      #00aaff;
  --green-dim:  #0066aa;
  --green-dark: #001833;
  --bg:         #000508;
}
```

---

### Change the dashboard title

In `index.html`, find:
```html
<div class="sidebar-title">OPENCLAW<span class="cursor">_</span></div>
```
Change `OPENCLAW` to whatever you want.

---

## Troubleshooting

**`status.json` is not updating**
- Check your cron is running: `crontab -l`
- Run the script manually: `python3 ~/openclaw-dashboard/dashboard-status.py`
- Check logs: `cat ~/openclaw-dashboard/logs/dashboard.log`

**`psutil` not found**
```bash
pip3 install psutil
# or
pip install psutil --user
```

**OpenClaw cron list returns empty**
- Make sure OpenClaw is running: `openclaw gateway status`
- Check the binary path in `dashboard-status.py` matches `which openclaw`

**GitHub Pages not updating**
- GitHub Pages can take 1–2 minutes to refresh after a push
- Hard-refresh your browser: `Ctrl+Shift+R` (or `Cmd+Shift+R` on Mac)
- Check your repo's **Actions** tab for any deployment errors

**PWA install option not showing**
- Must be served over HTTPS (GitHub Pages is HTTPS by default ✅)
- Must have a valid `manifest.json` (check browser DevTools → Application)

---

## Contributing

PRs are welcome! Ideas for improvements:

- [ ] Dark/light theme toggle
- [ ] Multiple OpenClaw instance support
- [ ] Discord / Telegram notification on job failure
- [ ] Historical charts for CPU/RAM over time
- [ ] Mobile-optimized layout improvements
- [ ] More service monitors (Docker, Redis, Postgres, etc.)

---

## License

MIT — free to use, modify, and share.

---

*Built with ❤️ for the OpenClaw community*
*Join the OpenClaw Discord: https://discord.com/invite/clawd*
