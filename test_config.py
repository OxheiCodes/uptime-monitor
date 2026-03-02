"""
test_config.py – Quick smoke test for Step 1.

Run:  python test_config.py
"""

from config import env, sites, BASE_DIR, SITES_FILE

SEPARATOR = "=" * 50


def test_env() -> bool:
    """Verify that env vars load (values may be empty for now)."""
    print(SEPARATOR)
    print("  Environment variables (masked)")
    print(SEPARATOR)
    for key, val in env.summary().items():
        print(f"  {key:25s} = {val}")
    print()
    return True


def test_sites() -> bool:
    """Verify that sites.json loads and defaults are applied."""
    print(SEPARATOR)
    print(f"  Sites loaded from: {SITES_FILE}")
    print(SEPARATOR)
    assert len(sites) > 0, "No sites found in config!"

    for i, site in enumerate(sites, 1):
        print(f"\n  [{i}] {site['name']}")
        print(f"      url              : {site['url']}")
        print(f"      expected_status  : {site['expected_status']}")
        print(f"      timeout          : {site['timeout']}s")
        print(f"      slow_threshold_ms: {site['slow_threshold_ms']}ms")

        # Check defaults are present
        assert "expected_status" in site
        assert "timeout" in site
        assert "slow_threshold_ms" in site

    print()
    return True


def main() -> None:
    print()
    print("🔍  Uptime Monitor – Config Test")
    print(f"    Base dir : {BASE_DIR}")
    print()

    passed = 0
    failed = 0

    for label, fn in [("ENV", test_env), ("SITES", test_sites)]:
        try:
            fn()
            print(f"  ✅  {label} – PASSED")
            passed += 1
        except Exception as exc:
            print(f"  ❌  {label} – FAILED: {exc}")
            failed += 1

    print()
    print(SEPARATOR)
    print(f"  Results: {passed} passed, {failed} failed")
    print(SEPARATOR)
    print()


if __name__ == "__main__":
    main()
