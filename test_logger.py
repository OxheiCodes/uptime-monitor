"""
test_logger.py – Smoke tests for Step 4 (CSV logging).

Run:  python test_logger.py
"""

from __future__ import annotations

import csv
import os
from pathlib import Path

from logger import log_to_csv, CSV_COLUMNS

SEPARATOR = "=" * 55
TEST_CSV = Path(__file__).resolve().parent / "logs" / "test_uptime.csv"


# ── Sample result dicts (mimic checker.check_site_from_config output) ──

RESULT_UP = {
    "url": "https://www.google.com",
    "name": "Google",
    "up": True,
    "status_code": 200,
    "response_time_ms": 345,
    "error": None,
    "slow": False,
}

RESULT_DOWN = {
    "url": "https://bad-site.example",
    "name": "Bad Site",
    "up": False,
    "status_code": None,
    "response_time_ms": 12,
    "error": "Connection error: DNS resolution failed",
    "slow": False,
}

RESULT_SLOW = {
    "url": "https://slow-api.example",
    "name": "Slow API",
    "up": True,
    "status_code": 200,
    "response_time_ms": 5200,
    "error": None,
    "slow": True,
}


def cleanup() -> None:
    """Remove the test CSV so each run starts fresh."""
    if TEST_CSV.exists():
        TEST_CSV.unlink()
    print(f"  Test CSV: {TEST_CSV}")


def test_creates_file_with_header() -> bool:
    """First write should create the file and include the header."""
    log_to_csv(TEST_CSV, RESULT_UP, timestamp="2026-03-01T12:00:00Z")

    assert TEST_CSV.exists(), "CSV file was not created"

    with open(TEST_CSV, newline="", encoding="utf-8") as fh:
        reader = csv.reader(fh)
        header = next(reader)
        assert header == CSV_COLUMNS, f"Header mismatch: {header}"
        row = next(reader)
        assert row[0] == "2026-03-01T12:00:00Z"
        assert row[3] == "UP"

    print("  File created with header + 1 UP row.")
    return True


def test_appends_rows() -> bool:
    """Subsequent writes append without duplicating the header."""
    log_to_csv(TEST_CSV, RESULT_DOWN, timestamp="2026-03-01T12:01:00Z")
    log_to_csv(TEST_CSV, RESULT_SLOW, timestamp="2026-03-01T12:02:00Z")

    with open(TEST_CSV, newline="", encoding="utf-8") as fh:
        reader = csv.reader(fh)
        rows = list(reader)

    # 1 header + 3 data rows
    assert len(rows) == 4, f"Expected 4 rows (1 header + 3 data), got {len(rows)}"

    # Check statuses
    statuses = [r[3] for r in rows[1:]]
    assert statuses == ["UP", "DOWN", "SLOW"], f"Statuses: {statuses}"

    print(f"  {len(rows) - 1} data rows appended correctly (UP, DOWN, SLOW).")
    return True


def test_csv_content() -> bool:
    """Print the CSV so it can be inspected visually."""
    print()
    with open(TEST_CSV, encoding="utf-8") as fh:
        for line in fh:
            print(f"    {line.rstrip()}")
    print()
    return True


def main() -> None:
    print()
    print("📝  Uptime Monitor – Logger Test (Step 4)")
    print()

    cleanup()

    tests = [
        ("CREATE + HEADER", test_creates_file_with_header),
        ("APPEND ROWS", test_appends_rows),
        ("CSV CONTENT", test_csv_content),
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
