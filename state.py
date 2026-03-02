"""
state.py – Simple state tracker to prevent repeated alerts for the same issue.

Persists a JSON file mapping site URLs to their last-known status.
An alert is only sent when a site *transitions* to a problem state —
not on every check that finds it still down/slow.

Usage:
    from state import StateTracker

    tracker = StateTracker("logs/state.json")
    if tracker.should_alert(url, current_status):
        send_alerts(...)
    tracker.update(url, current_status)
    tracker.save()
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Optional


class StateTracker:
    """
    Track per-site status so we only alert on *transitions*.

    Transition rules:
        UP   -> DOWN  => alert
        UP   -> SLOW  => alert
        SLOW -> DOWN  => alert   (escalation)
        DOWN -> SLOW  => alert   (partial recovery notice)
        DOWN -> DOWN  => suppress (already alerted)
        SLOW -> SLOW  => suppress (already alerted)
        *    -> UP    => no alert (could add recovery alerts later)
    """

    def __init__(self, path: str | Path = "logs/state.json") -> None:
        self.path = Path(path)
        self._state: Dict[str, str] = {}
        self._load()

    # ── Persistence ─────────────────────────────────────────────────

    def _load(self) -> None:
        if self.path.exists():
            try:
                with open(self.path, "r", encoding="utf-8") as fh:
                    self._state = json.load(fh)
            except (json.JSONDecodeError, OSError):
                self._state = {}

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(self._state, fh, indent=2)

    # ── Public API ──────────────────────────────────────────────────

    def previous_status(self, url: str) -> Optional[str]:
        """Return the last-recorded status for *url*, or None."""
        return self._state.get(url)

    def should_alert(self, url: str, current_status: str) -> bool:
        """Return True if an alert should fire for this transition."""
        if current_status == "UP":
            return False                       # no alert for healthy sites
        prev = self._state.get(url, "UP")      # assume UP if first check
        if current_status == prev:
            return False                       # same problem — suppress
        return True                            # status changed — alert

    def should_send_recovery(self, url: str, current_status: str) -> bool:
        """Return True if a recovery notice should be sent."""
        prev = self._state.get(url)
        return prev in ("DOWN", "SLOW") and current_status == "UP"

    def update(self, url: str, current_status: str) -> None:
        """Record the latest status (call *after* alerting)."""
        self._state[url] = current_status

    def __repr__(self) -> str:
        return f"StateTracker({dict(self._state)})"
