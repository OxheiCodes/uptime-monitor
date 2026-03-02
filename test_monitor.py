"""
test_monitor.py – Smoke tests for Step 5 (main monitoring loop).

Run:  python test_monitor.py

This performs a REAL run against all configured sites plus an
intentionally bad site, sends real alerts, and writes to a test CSV.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Dict, List

from monitor import run_checks, DEFAULT_RETRIES
from config import env, sites as real_sites

SEPARATOR = "=" * 55
TEST_CSV = Path(__file__).resolve().parent / "logs" / "test_monitor.csv"


# Inject a bad site so we can verify DOWN alerting + logging
BAD_SITE: Dict[str, Any] = {
    "name": "Fake Down Site",
    "url": "https://this-does-not-exist-xyz999.invalid",
    "expected_status": 200,
    "timeout": 5,
    "slow_threshold_ms": 3000,
}


def cleanup() -> None:
    if TEST_CSV.exists():
        TEST_CSV.unlink()
    print(f"  Test CSV : {TEST_CSV}")
    print(f"  Sites    : {len(real_sites)} from config + 1 bad site injected")


def test_full_run() -> bool:
    """Run checks on all real sites + the bad site."""
    test_sites: List[Dict[str, Any]] = list(real_sites) + [BAD_SITE]

    results = run_checks(test_sites, csv_path=TEST_CSV, retries=0)

    assert len(results) == len(test_sites), (
        f"Expected {len(test_sites)} results, got {len(results)}"
    )

    # The bad site must be DOWN
    bad_result = results[-1]
    assert bad_result["status"] == "DOWN", (
        f"Expected DOWN for bad site, got {bad_result['status']}"
    )

    # At least one site should be UP (Google or GitHub)
    up_count = sum(1 for r in results if r["status"] == "UP")
    assert up_count >= 1, "Expected at least one site UP"

    print(f"\n  {len(results)} results returned.")
    return True


def test_csv_written() -> bool:
    """Verify the CSV has the right number of rows."""
    assert TEST_CSV.exists(), "CSV file not created"

    with open(TEST_CSV, newline="", encoding="utf-8") as fh:
        reader = csv.reader(fh)
        rows = list(reader)

    expected_data_rows = len(real_sites) + 1  # real + bad
    actual_data_rows = len(rows) - 1           # minus header

    assert actual_data_rows == expected_data_rows, (
        f"Expected {expected_data_rows} data rows, got {actual_data_rows}"
    )

    print(f"\n  CSV has {actual_data_rows} data rows (+ header).")
    print()
    for row in rows:
        print(f"    {','.join(row[:5])}{',...' if len(row) > 5 else ''}")
    print()
    return True


def test_alerts_fired_for_bad() -> bool:
    """Check that the bad site result includes alert outcomes."""
    # Re-run just the bad site to inspect alert dict
    results = run_checks([BAD_SITE], csv_path=TEST_CSV, retries=0)
    bad = results[0]

    assert "alerts" in bad, "No 'alerts' key in DOWN result"
    print(f"\n  Alert results for '{bad['name']}': {bad['alerts']}")

    # At least Slack or Discord should have fired
    any_sent = bad["alerts"].get("slack") or bad["alerts"].get("discord")
    if any_sent:
        print("  At least one alert channel delivered successfully.")
    else:
        print("  ⚠  No alerts delivered – check webhook config in .env")

    return True


def main() -> None:
    print()
    print("🔁  Uptime Monitor – Monitor Test (Step 5)")
    print()

    cleanup()

    tests = [
        ("FULL RUN", test_full_run),
        ("CSV WRITTEN", test_csv_written),
        ("ALERTS FIRED", test_alerts_fired_for_bad),
    ]

    passed = 0
    failed = 0

    for label, fn in tests:
        print(SEPARATOR)
        print(f"  TEST: {label}")
        print(SEPARATOR)
        try:
            fn()
            print(f"  ✅  {label} – PASSED\n")
            passed += 1
        except Exception as exc:
            print(f"  ❌  {label} – FAILED: {exc}\n")
            failed += 1

    print(SEPARATOR)
    print(f"  Results: {passed} passed, {failed} failed")
    print(SEPARATOR)
    print()


if __name__ == "__main__":
    main()
