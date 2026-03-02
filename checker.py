"""
checker.py – Single-site health check with retry logic.

Usage:
    from checker import check_site

    result = check_site("https://example.com")
    print(result)
"""

from __future__ import annotations

import time
from typing import Any, Dict, Optional

import requests


def check_site(
    url: str,
    timeout: int = 10,
    expected_status: int = 200,
    retries: int = 1,
) -> Dict[str, Any]:
    """
    Perform a GET request to *url* and return a status dict.

    Parameters
    ----------
    url : str
        The full URL to check (e.g. "https://example.com").
    timeout : int
        Request timeout in seconds.
    expected_status : int
        The HTTP status code that means "up" (usually 200).
    retries : int
        How many times to retry on a transient failure (default 1).

    Returns
    -------
    dict with keys:
        url              – the requested URL
        name             – (set by caller; included if passed via check_site_from_config)
        up               – True if status == expected_status
        status_code      – HTTP status code (or None on error)
        response_time_ms – elapsed time in milliseconds
        error            – error message string, or None
    """
    last_error: Optional[str] = None
    attempts = 1 + max(retries, 0)  # at least one attempt

    for attempt in range(1, attempts + 1):
        start = time.monotonic()
        try:
            resp = requests.get(url, timeout=timeout, allow_redirects=True)
            elapsed_ms = round((time.monotonic() - start) * 1000)

            up = resp.status_code == expected_status
            error = (
                None
                if up
                else f"Unexpected status {resp.status_code} (expected {expected_status})"
            )

            return {
                "url": url,
                "up": up,
                "status_code": resp.status_code,
                "response_time_ms": elapsed_ms,
                "error": error,
            }

        except requests.exceptions.Timeout:
            elapsed_ms = round((time.monotonic() - start) * 1000)
            last_error = f"Timeout after {timeout}s"

        except requests.exceptions.ConnectionError as exc:
            elapsed_ms = round((time.monotonic() - start) * 1000)
            last_error = f"Connection error: {exc}"

        except requests.exceptions.RequestException as exc:
            elapsed_ms = round((time.monotonic() - start) * 1000)
            last_error = f"Request error: {exc}"

        # If we still have retries left, loop again; otherwise fall through
        if attempt < attempts:
            time.sleep(1)  # brief pause before retry

    # All attempts exhausted – return failure result
    return {
        "url": url,
        "up": False,
        "status_code": None,
        "response_time_ms": elapsed_ms,
        "error": last_error,
    }


def check_site_from_config(site: Dict[str, Any], retries: int = 1) -> Dict[str, Any]:
    """
    Convenience wrapper: accepts a site dict from sites.json and returns
    the check result with the site *name* included.
    """
    result = check_site(
        url=site["url"],
        timeout=site.get("timeout", 10),
        expected_status=site.get("expected_status", 200),
        retries=retries,
    )
    result["name"] = site.get("name", site["url"])
    result["slow"] = result["response_time_ms"] > site.get("slow_threshold_ms", 3000)
    return result
