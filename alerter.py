"""
alerter.py – Send alerts via Slack, Discord, and SendGrid email.

Each function accepts site details + reason and returns a bool indicating
success.  Failures are logged but never raise, so one broken channel
doesn't prevent the others from firing.

Usage:
    from alerter import send_alerts
    from config import env

    send_alerts(
        env=env,
        site_name="GitHub",
        url="https://github.com",
        reason="down",
        status_code=None,
        response_time_ms=0,
        error="Connection timed out",
    )
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import requests


# ── Helpers ──────────────────────────────────────────────────────────

def _timestamp() -> str:
    """Return an ISO-8601 UTC timestamp for log messages."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def _build_message(
    site_name: str,
    url: str,
    reason: str,
    status_code: Optional[int],
    response_time_ms: int,
    error: Optional[str],
) -> str:
    """Build a human-readable plain-text alert message."""
    icon = "🔴" if reason == "down" else "🟡"
    title = f"{icon} {site_name} is {reason.upper()}!"
    lines = [
        title,
        f"URL            : {url}",
        f"Status code    : {status_code or 'N/A'}",
        f"Response time  : {response_time_ms} ms",
    ]
    if error:
        lines.append(f"Error          : {error}")
    lines.append(f"Checked at     : {_timestamp()}")
    return "\n".join(lines)


# ── Slack ────────────────────────────────────────────────────────────

def alert_slack(
    webhook_url: str,
    site_name: str,
    url: str,
    reason: str,
    status_code: Optional[int] = None,
    response_time_ms: int = 0,
    error: Optional[str] = None,
) -> bool:
    """
    Send a Slack Incoming Webhook message.

    Returns True on success, False on failure (never raises).
    """
    if not webhook_url:
        print("[alert] Slack webhook URL not configured – skipping.")
        return False

    text = _build_message(site_name, url, reason, status_code, response_time_ms, error)
    payload = {"text": text}

    try:
        resp = requests.post(
            webhook_url,
            data=json.dumps(payload),
            headers={"Content-Type": "application/json"},
            timeout=10,
        )
        if resp.status_code == 200 and resp.text == "ok":
            print(f"[alert] Slack alert sent for {site_name}.")
            return True
        else:
            print(
                f"[alert] Slack returned {resp.status_code}: {resp.text[:200]}"
            )
            return False
    except Exception as exc:
        print(f"[alert] Slack error: {exc}")
        return False


# ── Discord ──────────────────────────────────────────────────────────

def alert_discord(
    webhook_url: str,
    site_name: str,
    url: str,
    reason: str,
    status_code: Optional[int] = None,
    response_time_ms: int = 0,
    error: Optional[str] = None,
) -> bool:
    """
    Send a Discord Webhook message using an embed.

    Returns True on success, False on failure (never raises).
    """
    if not webhook_url:
        print("[alert] Discord webhook URL not configured – skipping.")
        return False

    color = 0xFF0000 if reason == "down" else 0xFFA500  # red / orange
    icon = "🔴" if reason == "down" else "🟡"

    embed: Dict[str, Any] = {
        "title": f"{icon} {site_name} is {reason.upper()}!",
        "color": color,
        "fields": [
            {"name": "URL", "value": url, "inline": False},
            {"name": "Status Code", "value": str(status_code or "N/A"), "inline": True},
            {"name": "Response Time", "value": f"{response_time_ms} ms", "inline": True},
        ],
        "footer": {"text": f"Uptime Monitor • {_timestamp()}"},
    }
    if error:
        embed["fields"].append({"name": "Error", "value": error[:1024], "inline": False})

    payload: Dict[str, Any] = {"embeds": [embed]}

    try:
        resp = requests.post(
            webhook_url,
            data=json.dumps(payload),
            headers={"Content-Type": "application/json"},
            timeout=10,
        )
        # Discord returns 204 No Content on success
        if resp.status_code in (200, 204):
            print(f"[alert] Discord alert sent for {site_name}.")
            return True
        else:
            print(
                f"[alert] Discord returned {resp.status_code}: {resp.text[:200]}"
            )
            return False
    except Exception as exc:
        print(f"[alert] Discord error: {exc}")
        return False


# ── Email (SendGrid) ────────────────────────────────────────────────

def alert_email(
    sendgrid_api_key: str,
    from_email: str,
    to_email: str,
    site_name: str,
    url: str,
    reason: str,
    status_code: Optional[int] = None,
    response_time_ms: int = 0,
    error: Optional[str] = None,
) -> bool:
    """
    Send an alert email via the SendGrid v3 Mail Send API.

    Returns True on success, False on failure (never raises).
    """
    if not sendgrid_api_key:
        print("[alert] SendGrid API key not configured – skipping email.")
        return False
    if not from_email or not to_email:
        print("[alert] From/To email not configured – skipping email.")
        return False

    subject = f"⚠️ Uptime Alert: {site_name} is {reason.upper()}"
    body = _build_message(site_name, url, reason, status_code, response_time_ms, error)

    payload = {
        "personalizations": [{"to": [{"email": to_email}]}],
        "from": {"email": from_email},
        "subject": subject,
        "content": [{"type": "text/plain", "value": body}],
    }

    try:
        resp = requests.post(
            "https://api.sendgrid.com/v3/mail/send",
            data=json.dumps(payload),
            headers={
                "Authorization": f"Bearer {sendgrid_api_key}",
                "Content-Type": "application/json",
            },
            timeout=10,
        )
        # SendGrid returns 202 Accepted on success
        if resp.status_code in (200, 202):
            print(f"[alert] Email alert sent to {to_email} for {site_name}.")
            return True
        else:
            print(
                f"[alert] SendGrid returned {resp.status_code}: {resp.text[:200]}"
            )
            return False
    except Exception as exc:
        print(f"[alert] Email error: {exc}")
        return False


# ── Convenience: fire all configured channels ───────────────────────

def send_alerts(
    env,   # config.EnvConfig
    site_name: str,
    url: str,
    reason: str,
    status_code: Optional[int] = None,
    response_time_ms: int = 0,
    error: Optional[str] = None,
) -> Dict[str, bool]:
    """
    Attempt to send alerts on every configured channel.

    Returns a dict like {"slack": True, "discord": True, "email": False}.
    """
    results: Dict[str, bool] = {}

    results["slack"] = alert_slack(
        webhook_url=env.slack_webhook_url,
        site_name=site_name,
        url=url,
        reason=reason,
        status_code=status_code,
        response_time_ms=response_time_ms,
        error=error,
    )

    results["discord"] = alert_discord(
        webhook_url=env.discord_webhook_url,
        site_name=site_name,
        url=url,
        reason=reason,
        status_code=status_code,
        response_time_ms=response_time_ms,
        error=error,
    )

    results["email"] = alert_email(
        sendgrid_api_key=env.sendgrid_api_key,
        from_email=env.alert_from_email,
        to_email=env.alert_to_email,
        site_name=site_name,
        url=url,
        reason=reason,
        status_code=status_code,
        response_time_ms=response_time_ms,
        error=error,
    )

    return results
