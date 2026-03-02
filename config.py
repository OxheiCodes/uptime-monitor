"""
config.py – Loads environment variables (.env) and site definitions (sites.json).

Usage:
    from config import env, sites

    print(env.slack_webhook_url)
    for site in sites:
        print(site["name"], site["url"])
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

from dotenv import load_dotenv

# ── Resolve paths relative to this file so it works from anywhere ──
BASE_DIR = Path(__file__).resolve().parent
SITES_FILE = BASE_DIR / "sites.json"
ENV_FILE = BASE_DIR / ".env"

# ── Load .env into os.environ ──
load_dotenv(ENV_FILE)


# ── Strongly‑typed env wrapper ──────────────────────────────────────
@dataclass
class EnvConfig:
    """Holds all environment‑sourced secrets / URLs."""

    slack_webhook_url: str = ""
    discord_webhook_url: str = ""
    sendgrid_api_key: str = ""
    alert_from_email: str = ""
    alert_to_email: str = ""

    @classmethod
    def from_env(cls) -> "EnvConfig":
        return cls(
            slack_webhook_url=os.getenv("SLACK_WEBHOOK_URL", ""),
            discord_webhook_url=os.getenv("DISCORD_WEBHOOK_URL", ""),
            sendgrid_api_key=os.getenv("SENDGRID_API_KEY", ""),
            alert_from_email=os.getenv("ALERT_FROM_EMAIL", ""),
            alert_to_email=os.getenv("ALERT_TO_EMAIL", ""),
        )

    def summary(self) -> Dict[str, str]:
        """Return a dict with values masked for safe printing."""
        def _mask(val: str) -> str:
            if not val:
                return "(not set)"
            return val[:6] + "***" if len(val) > 6 else "***"

        return {
            "SLACK_WEBHOOK_URL": _mask(self.slack_webhook_url),
            "DISCORD_WEBHOOK_URL": _mask(self.discord_webhook_url),
            "SENDGRID_API_KEY": _mask(self.sendgrid_api_key),
            "ALERT_FROM_EMAIL": _mask(self.alert_from_email),
            "ALERT_TO_EMAIL": _mask(self.alert_to_email),
        }


# ── Site list loader ────────────────────────────────────────────────

# Defaults applied to every site entry that omits a key
SITE_DEFAULTS: Dict[str, Any] = {
    "expected_status": 200,
    "timeout": 10,
    "slow_threshold_ms": 3000,
}


def load_sites(path: Path = SITES_FILE) -> List[Dict[str, Any]]:
    """Read sites.json and apply defaults for any missing fields."""
    if not path.exists():
        raise FileNotFoundError(f"Sites config not found: {path}")

    with open(path, "r", encoding="utf-8") as fh:
        raw: List[Dict[str, Any]] = json.load(fh)

    sites: List[Dict[str, Any]] = []
    for entry in raw:
        if "url" not in entry:
            raise ValueError(f"Site entry missing required 'url': {entry}")
        site = {**SITE_DEFAULTS, **entry}
        # Derive a name from the URL if not provided
        if "name" not in site:
            site["name"] = site["url"]
        sites.append(site)

    return sites


# ── Module‑level convenience singletons ─────────────────────────────
env: EnvConfig = EnvConfig.from_env()
sites: List[Dict[str, Any]] = load_sites()
