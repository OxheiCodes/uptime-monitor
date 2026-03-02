# Uptime Monitor

A lightweight, multi-site uptime monitor built with Python. It checks your websites on a schedule, sends alerts to **Slack**, **Discord**, and/or **email** (SendGrid) when something is wrong, and logs every result to a CSV file for later analysis.

Designed to run for **free** using GitHub Actions (scheduled workflows).

---

## Features

- **Multi-site monitoring** – check any number of URLs from a single JSON config
- **Configurable thresholds** – per-site expected status code, timeout, and slow-response threshold
- **Retry on failure** – transient errors are retried before alerting
- **Three alert channels** – Slack webhooks, Discord webhooks, SendGrid email
- **State tracking** – only alerts on status *transitions* (UP→DOWN) to avoid spam
- **Dry-run mode** – test the full pipeline without sending real alerts
- **CSV logging** – every check is recorded with timestamp, status, response time
- **GitHub Actions ready** – includes a workflow that runs every 5 minutes

---

## Project Structure

```
uptime-monitor/
├── .env.example        # Template for secrets (copy to .env)
├── .gitignore
├── config.py           # Loads .env + sites.json
├── checker.py          # Single-site HTTP check with retry
├── alerter.py          # Slack / Discord / Email alert functions
├── logger.py           # Append results to CSV
├── state.py            # State tracker to suppress duplicate alerts
├── monitor.py          # Main entry point – ties everything together
├── sites.json          # List of sites to monitor
├── requirements.txt    # Python dependencies
├── logs/               # CSV logs + state file (git-ignored)
│   ├── uptime.csv
│   └── state.json
├── .github/
│   └── workflows/
│       └── monitor.yml # GitHub Actions scheduled workflow
└── test_*.py           # Test scripts for each step
```

---

## Requirements

- **Python 3.10+**
- Packages: `requests`, `python-dotenv`, `sendgrid` (optional), `pyyaml`

Install dependencies:

```bash
pip install -r requirements.txt
```

Or with a virtual environment:

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
```

---

## Configuration

### 1. Sites (`sites.json`)

Define the sites you want to monitor. Each entry can include:

| Field              | Type   | Default | Description                        |
|--------------------|--------|---------|------------------------------------|
| `url`              | string | *required* | Full URL to check                |
| `name`             | string | URL     | Friendly display name              |
| `expected_status`  | int    | `200`   | HTTP status code that means "up"   |
| `timeout`          | int    | `10`    | Request timeout in seconds         |
| `slow_threshold_ms`| int    | `3000`  | Response time above this = "SLOW"  |

Example:

```json
[
  {
    "name": "Google",
    "url": "https://www.google.com"
  },
  {
    "name": "My API",
    "url": "https://api.example.com/health",
    "expected_status": 200,
    "timeout": 15,
    "slow_threshold_ms": 2000
  }
]
```

**To add a site** – add an object to the JSON array.  
**To remove a site** – delete its object from the array.

### 2. Secrets (`.env`)

Copy the template and fill in your values:

```bash
cp .env.example .env
```

```dotenv
# Slack Incoming Webhook URL
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/XXXX/YYYY/ZZZZ

# Discord Webhook URL
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/XXXX/YYYY

# SendGrid (optional – for email alerts)
SENDGRID_API_KEY=SG.xxxxxx
ALERT_FROM_EMAIL=alerts@yourdomain.com
ALERT_TO_EMAIL=you@example.com
```

Leave any value blank to disable that channel – the monitor handles it gracefully.

---

## Alert Channels Setup

### Slack

1. Go to [Slack Apps](https://api.slack.com/apps) → **Create New App** → **From scratch**
2. Enable **Incoming Webhooks** and add one to a channel
3. Copy the webhook URL into `SLACK_WEBHOOK_URL` in `.env`

### Discord

1. In your Discord server, go to **Server Settings → Integrations → Webhooks**
2. Create a webhook for your alerts channel
3. Copy the URL into `DISCORD_WEBHOOK_URL` in `.env`

### Email (SendGrid)

1. Sign up at [sendgrid.com](https://sendgrid.com) (free tier: 100 emails/day)
2. Create an API key with **Mail Send** permission
3. Verify a sender identity (from-email)
4. Fill in `SENDGRID_API_KEY`, `ALERT_FROM_EMAIL`, and `ALERT_TO_EMAIL` in `.env`

### Disabling a Channel

Simply leave its `.env` value empty or remove the line. The monitor will skip it with a log message.

---

## Running Locally

### Basic run (checks all sites, alerts, logs)

```bash
python monitor.py
```

### Dry-run mode (no alerts sent)

```bash
python monitor.py --dry-run
```

### Without state tracking (alert on every failure)

```bash
python monitor.py --no-state
```

### Custom CSV and retry count

```bash
python monitor.py --csv logs/prod.csv --retries 2
```

### All options

```
usage: monitor.py [-h] [--csv CSV] [--retries RETRIES]
                  [--dry-run] [--no-state] [--state-file STATE_FILE]

  --csv CSV             Path to the CSV log file
  --retries RETRIES     Number of retries on failure (default: 1)
  --dry-run             Check sites and log but do NOT send alerts
  --no-state            Alert on every failure (ignore state tracking)
  --state-file FILE     Path to state JSON file (default: logs/state.json)
```

---

## Deploying with GitHub Actions

The included workflow runs the monitor every 5 minutes.

### 1. Push to GitHub

```bash
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/YOU/uptime-monitor.git
git push -u origin main
```

### 2. Add repository secrets

Go to **Settings → Secrets and variables → Actions** and add:

| Secret                | Value                          |
|-----------------------|--------------------------------|
| `SLACK_WEBHOOK_URL`   | Your Slack webhook URL         |
| `DISCORD_WEBHOOK_URL` | Your Discord webhook URL       |
| `SENDGRID_API_KEY`    | Your SendGrid API key          |
| `ALERT_FROM_EMAIL`    | Verified sender email          |
| `ALERT_TO_EMAIL`      | Destination email              |

### 3. Workflow file

The workflow at `.github/workflows/monitor.yml`:

```yaml
name: Uptime Monitor

on:
  schedule:
    - cron: "*/5 * * * *"   # every 5 minutes
  workflow_dispatch:          # manual trigger

jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Install dependencies
        run: pip install -r requirements.txt

      - name: Run monitor
        env:
          SLACK_WEBHOOK_URL:   ${{ secrets.SLACK_WEBHOOK_URL }}
          DISCORD_WEBHOOK_URL: ${{ secrets.DISCORD_WEBHOOK_URL }}
          SENDGRID_API_KEY:    ${{ secrets.SENDGRID_API_KEY }}
          ALERT_FROM_EMAIL:    ${{ secrets.ALERT_FROM_EMAIL }}
          ALERT_TO_EMAIL:      ${{ secrets.ALERT_TO_EMAIL }}
        run: python monitor.py --no-state
```

> **Note:** GitHub Actions scheduled workflows can only run as often as every 5 minutes, and may be delayed by a few minutes under load. State tracking is disabled (`--no-state`) above because the runner is ephemeral — the state file doesn't persist between runs. To enable it, you'd need to commit the state file back or use an external store.

### 4. Verify

- Go to **Actions** tab → **Uptime Monitor** → **Run workflow** to trigger a manual run
- Check the run logs, your Slack/Discord channels, and optionally your email

---

## State Tracking (Anti-Spam)

By default, the monitor tracks each site's last-known status in `logs/state.json`. Alerts are only sent when a site **transitions** to a new problem state:

| Previous | Current | Alert? | Why |
|----------|---------|--------|-----|
| UP       | DOWN    | ✅ Yes | New problem |
| UP       | SLOW    | ✅ Yes | New problem |
| DOWN     | DOWN    | ❌ No  | Already alerted |
| SLOW     | SLOW    | ❌ No  | Already alerted |
| DOWN     | SLOW    | ✅ Yes | Status changed (partial recovery) |
| SLOW     | DOWN    | ✅ Yes | Escalation |
| DOWN/SLOW| UP      | 🟢 Recovery notice | Site is back |

Disable with `--no-state` to alert on every check.

---

## CSV Log Format

Every check is appended to `logs/uptime.csv`:

```
timestamp,site_name,url,status,response_time_ms,status_code,error
2026-03-01T12:00:00Z,Google,https://www.google.com,UP,345,200,
2026-03-01T12:00:01Z,My API,https://api.example.com,DOWN,12,,Connection timed out
2026-03-01T12:05:00Z,My API,https://api.example.com,SLOW,4200,200,
```

---

## Testing

Each module has a standalone test script:

```bash
python test_config.py    # Step 1 – config loading
python test_checker.py   # Step 2 – site checking
python test_alerter.py   # Step 3 – alert delivery (sends real messages!)
python test_logger.py    # Step 4 – CSV logging
python test_monitor.py   # Step 5 – full integration
```

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `FileNotFoundError: sites.json` | Make sure `sites.json` exists in the project root |
| Slack returns `invalid_payload` | Check webhook URL; ensure JSON `Content-Type` header |
| Discord returns 400 | Embed fields may be empty – check site config |
| SendGrid 403 Forbidden | API key lacks Mail Send permission, or sender not verified |
| DNS resolution fails for a site | Your network can't reach it – verify the URL or try a different network |
| Alerts fire every run | State file not persisting – check `logs/state.json` or use `--no-state` |
| No alerts at all | Check `.env` values; run `python test_alerter.py` to isolate |
| CSV not created | Check write permissions on the `logs/` directory |

---

## License

MIT – use freely for personal and commercial projects.
