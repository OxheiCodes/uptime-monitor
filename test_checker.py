"""
test_checker.py – Smoke tests for Step 2 (single-site check).

Run:  python test_checker.py
"""

from checker import check_site, check_site_from_config
from config import sites

SEPARATOR = "=" * 55


def test_known_good_site() -> bool:
    """Check a site that should be up (https://www.google.com)."""
    print(f"\n  Checking https://www.google.com ...")
    result = check_site("https://www.google.com")

    print(f"    up              : {result['up']}")
    print(f"    status_code     : {result['status_code']}")
    print(f"    response_time_ms: {result['response_time_ms']}ms")
    print(f"    error           : {result['error']}")

    assert result["up"] is True, f"Expected up=True, got {result['up']}"
    assert result["status_code"] == 200, f"Expected 200, got {result['status_code']}"
    assert isinstance(result["response_time_ms"], int), "response_time_ms should be int"
    assert result["response_time_ms"] >= 0, "response_time_ms should be >= 0"
    assert result["error"] is None, f"Expected no error, got: {result['error']}"
    return True


def test_nonexistent_site() -> bool:
    """Check a site that will fail DNS resolution."""
    bad_url = "https://this-site-does-not-exist-xyz123.com"
    print(f"\n  Checking {bad_url} ...")
    result = check_site(bad_url, timeout=5, retries=0)

    print(f"    up              : {result['up']}")
    print(f"    status_code     : {result['status_code']}")
    print(f"    response_time_ms: {result['response_time_ms']}ms")
    print(f"    error           : {result['error']}")

    assert result["up"] is False, f"Expected up=False, got {result['up']}"
    assert result["status_code"] is None, f"Expected None status, got {result['status_code']}"
    assert result["error"] is not None, "Expected an error message"
    return True


def test_unexpected_status() -> bool:
    """Request a known-good site but expect 404 – should report up=False."""
    url = "https://www.google.com"
    print(f"\n  Checking {url} (expecting 404, should report mismatch) ...")
    result = check_site(url, timeout=10, expected_status=404, retries=0)

    print(f"    up              : {result['up']}")
    print(f"    status_code     : {result['status_code']}")
    print(f"    response_time_ms: {result['response_time_ms']}ms")
    print(f"    error           : {result['error']}")

    assert result["up"] is False, f"Expected up=False, got {result['up']}"
    assert result["status_code"] == 200, f"Expected 200, got {result['status_code']}"
    assert result["error"] is not None, "Expected an error for status mismatch"
    return True


def test_config_sites() -> bool:
    """Run check_site_from_config against all sites from sites.json."""
    print(f"\n  Checking all {len(sites)} configured sites ...")
    for site in sites:
        result = check_site_from_config(site, retries=1)
        status = "UP" if result["up"] else "DOWN"
        slow_tag = " [SLOW]" if result.get("slow") else ""
        print(
            f"    {result['name']:20s}  {status:4s}  "
            f"{result['response_time_ms']:>5d}ms  "
            f"code={result['status_code']}{slow_tag}"
        )
        assert "up" in result
        assert "name" in result
        assert "slow" in result
    return True


def main() -> None:
    print()
    print("🔍  Uptime Monitor – Checker Test (Step 2)")
    print()

    tests = [
        ("GOOD SITE", test_known_good_site),
        ("BAD SITE", test_nonexistent_site),
        ("STATUS MISMATCH", test_unexpected_status),
        ("CONFIG SITES", test_config_sites),
    ]

    passed = 0
    failed = 0

    for label, fn in tests:
        print(SEPARATOR)
        print(f"  TEST: {label}")
        print(SEPARATOR)
        try:
            fn()
            print(f"\n  ✅  {label} – PASSED\n")
            passed += 1
        except Exception as exc:
            print(f"\n  ❌  {label} – FAILED: {exc}\n")
            failed += 1

    print(SEPARATOR)
    print(f"  Results: {passed} passed, {failed} failed")
    print(SEPARATOR)
    print()


if __name__ == "__main__":
    main()
