"""
logger.py – Append check results to a CSV log file.

Usage:
    from logger import log_to_csv

    log_to_csv("logs/uptime.csv", result_dict)
"""

from __future__ import annotations

import csv
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

# Column order written to the CSV
CSV_COLUMNS = [
    "timestamp",
    "site_name",
    "url",
    "status",
    "response_time_ms",
    "status_code",
    "error",
]


def _derive_status(result: Dict[str, Any]) -> str:
    """Return UP, DOWN, or SLOW based on the check result dict."""
    if not result.get("up"):
        return "DOWN"
    if result.get("slow"):
        return "SLOW"
    return "UP"


def log_to_csv(
    csv_path: str | Path,
    result: Dict[str, Any],
    timestamp: Optional[str] = None,
) -> None:
    """
    Append one check-result row to *csv_path*.

    If the file does not exist it is created with a header row first.

    Parameters
    ----------
    csv_path : str | Path
        Destination CSV file (directories are created automatically).
    result : dict
        A check result dict as returned by ``checker.check_site_from_config``.
        Expected keys: url, name, up, status_code, response_time_ms, error,
        (optional) slow.
    timestamp : str | None
        ISO-8601 timestamp to record.  Defaults to ``now(UTC)``.
    """
    csv_path = Path(csv_path)

    # Ensure parent directories exist
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    file_exists = csv_path.exists()

    row = {
        "timestamp": timestamp or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "site_name": result.get("name", result.get("url", "")),
        "url": result.get("url", ""),
        "status": _derive_status(result),
        "response_time_ms": result.get("response_time_ms", ""),
        "status_code": result.get("status_code") or "",
        "error": result.get("error") or "",
    }

    with open(csv_path, "a", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_COLUMNS)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)
