"""
monitor.py – Main entry point: check every site, alert, and log.

Usage:
    python monitor.py                 # one-shot run (for cron / GitHub Actions)
    python monitor.py --csv logs/uptime.csv   # custom CSV path
    python monitor.py --retries 2     # retry up to 2 times on failure
    python monitor.py --dry-run       # check sites but skip alerts
    python monitor.py --no-state      # alert on every failure (ignore state)

Designed to be invoked on a schedule (e.g. every 5 min via GitHub Actions).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from alerter import send_alerts
from checker import check_site_from_config
from config import env, sites
from logger import log_to_csv
from state import StateTracker

# ── Defaults ────────────────────────────────────────────────────────
DEFAULT_CSV = Path(__file__).resolve().parent / "logs" / "uptime.csv"
DEFAULT_STATE = Path(__file__).resolve().parent / "logs" / "state.json"
DEFAULT_RETRIES = 1


# ── Core loop ───────────────────────────────────────────────────────

def run_checks(
    site_list: List[Dict[str, Any]],
    csv_path: Path,
    retries: int = DEFAULT_RETRIES,
    dry_run: bool = False,
    tracker: Optional[StateTracker] = None,
) -> List[Dict[str, Any]]:
    """
    Check every site, send alerts for problems, and log all results.

    Parameters
    ----------
    site_list : list
        Site dicts (from sites.json).
    csv_path : Path
        Where to append CSV rows.
    retries : int
        How many retries per site on transient failure.
    dry_run : bool
        If True, skip sending alerts (still logs to CSV).
    tracker : StateTracker | None
        If provided, only alert on status *transitions* to avoid spam.

    Returns the list of result dicts (useful for testing / further
    processing).
    """
    results: List[Dict[str, Any]] = []

    for site in site_list:
        site_name = site.get("name", site["url"])
        try:
            result = check_site_from_config(site, retries=retries)
        except Exception as exc:
            # Defensive: should never happen, but don't let one site
            # crash the whole run.
            print(f"[monitor] Unexpected error checking {site_name}: {exc}")
            result = {
                "url": site["url"],
                "name": site_name,
                "up": False,
                "status_code": None,
                "response_time_ms": 0,
                "error": str(exc),
                "slow": False,
            }

        # ── Derive human-readable status ──
        if not result["up"]:
            status = "DOWN"
        elif result.get("slow"):
            status = "SLOW"
        else:
            status = "UP"

        result["status"] = status

        # ── Print summary line ──
        icon = {"UP": "✅", "SLOW": "🟡", "DOWN": "🔴"}[status]
        print(
            f"  {icon}  {result['name']:20s}  {status:4s}  "
            f"{result['response_time_ms']:>5d}ms  "
            f"code={result['status_code'] or 'N/A'}"
        )

        # ── Decide whether to alert ──
        should_alert = status in ("DOWN", "SLOW")

        if should_alert and tracker is not None:
            if not tracker.should_alert(result["url"], status):
                print(f"         (suppressed – already alerted for {status})")
                should_alert = False

        if dry_run and should_alert:
            print(f"         (dry-run – alert skipped)")
            should_alert = False

        # ── Send recovery notice (if state tracker enabled) ──
        if tracker is not None and tracker.should_send_recovery(result["url"], status):
            print(f"  🟢  {result['name']} has RECOVERED!")
            if not dry_run:
                try:
                    send_alerts(
                        env=env,
                        site_name=result["name"],
                        url=result["url"],
                        reason="recovered",
                        status_code=result["status_code"],
                        response_time_ms=result["response_time_ms"],
                        error=None,
                    )
                except Exception as exc:
                    print(f"[monitor] Recovery alert error for {site_name}: {exc}")

        # ── Alert on problems ──
        if should_alert:
            reason = status.lower()
            try:
                alert_results = send_alerts(
                    env=env,
                    site_name=result["name"],
                    url=result["url"],
                    reason=reason,
                    status_code=result["status_code"],
                    response_time_ms=result["response_time_ms"],
                    error=result.get("error"),
                )
                result["alerts"] = alert_results
            except Exception as exc:
                print(f"[monitor] Alert error for {site_name}: {exc}")
                result["alerts"] = {"slack": False, "discord": False, "email": False}

        # ── Update state tracker ──
        if tracker is not None:
            tracker.update(result["url"], status)

        # ── Log to CSV ──
        try:
            log_to_csv(csv_path, result)
        except Exception as exc:
            print(f"[monitor] CSV logging error for {site_name}: {exc}")

        results.append(result)

    # Persist state for next run
    if tracker is not None:
        try:
            tracker.save()
        except Exception as exc:
            print(f"[monitor] State save error: {exc}")

    return results


# ── Summary printer ─────────────────────────────────────────────────

def print_summary(results: List[Dict[str, Any]]) -> None:
    total = len(results)
    up = sum(1 for r in results if r["status"] == "UP")
    slow = sum(1 for r in results if r["status"] == "SLOW")
    down = sum(1 for r in results if r["status"] == "DOWN")

    print()
    print(f"  Summary: {total} sites checked — "
          f"{up} UP, {slow} SLOW, {down} DOWN")


# ── CLI ─────────────────────────────────────────────────────────────

def parse_args(argv: List[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Uptime Monitor – check sites, alert, and log.",
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=DEFAULT_CSV,
        help=f"Path to the CSV log file (default: {DEFAULT_CSV})",
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=DEFAULT_RETRIES,
        help=f"Number of retries on failure (default: {DEFAULT_RETRIES})",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="Check sites and log to CSV but do NOT send alerts.",
    )
    parser.add_argument(
        "--no-state",
        action="store_true",
        default=False,
        help="Disable state tracking – alert on every failure.",
    )
    parser.add_argument(
        "--state-file",
        type=Path,
        default=DEFAULT_STATE,
        help=f"Path to state JSON file (default: {DEFAULT_STATE})",
    )
    return parser.parse_args(argv)


def main(argv: List[str] | None = None) -> int:
    args = parse_args(argv)

    # Build state tracker (unless disabled)
    tracker = None if args.no_state else StateTracker(args.state_file)

    mode_label = "DRY-RUN" if args.dry_run else "LIVE"
    state_label = "off" if args.no_state else str(args.state_file)

    print()
    print(f"🔁  Uptime Monitor – Run ({mode_label})")
    print(f"    Sites  : {len(sites)}")
    print(f"    CSV    : {args.csv}")
    print(f"    State  : {state_label}")
    print(f"    Retries: {args.retries}")
    print()

    results = run_checks(
        sites,
        csv_path=args.csv,
        retries=args.retries,
        dry_run=args.dry_run,
        tracker=tracker,
    )
    print_summary(results)

    down_count = sum(1 for r in results if r["status"] == "DOWN")
    # Exit 1 if any site is down (useful for CI / Actions)
    return 1 if down_count > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
