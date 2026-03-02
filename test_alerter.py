"""
test_alerter.py – Smoke tests for Step 3 (alerting).

Run:  python test_alerter.py

This sends REAL messages to your configured Slack/Discord webhooks.
Email is skipped unless SendGrid is configured in .env.
"""

from alerter import alert_slack, alert_discord, alert_email, send_alerts
from config import env

SEPARATOR = "=" * 55

# ── Dummy site data used for all tests ──
DUMMY = {
    "site_name": "Test Site (ignore)",
    "url": "https://example.com",
    "reason": "down",
    "status_code": None,
    "response_time_ms": 0,
    "error": "Connection timed out after 10s",
}

DUMMY_SLOW = {
    "site_name": "Test Site (ignore)",
    "url": "https://example.com",
    "reason": "slow",
    "status_code": 200,
    "response_time_ms": 5200,
    "error": None,
}


def test_slack() -> bool:
    """Send a test alert to Slack."""
    if not env.slack_webhook_url:
        print("  ⏭  Slack webhook not configured – skipping.")
        return True  # not a failure, just unconfigured

    ok = alert_slack(webhook_url=env.slack_webhook_url, **DUMMY)
    assert ok, "Slack alert returned False"
    return True


def test_discord() -> bool:
    """Send a test alert to Discord."""
    if not env.discord_webhook_url:
        print("  ⏭  Discord webhook not configured – skipping.")
        return True

    ok = alert_discord(webhook_url=env.discord_webhook_url, **DUMMY)
    assert ok, "Discord alert returned False"
    return True


def test_email() -> bool:
    """Send a test alert email via SendGrid."""
    if not env.sendgrid_api_key:
        print("  ⏭  SendGrid not configured – skipping email test.")
        return True

    ok = alert_email(
        sendgrid_api_key=env.sendgrid_api_key,
        from_email=env.alert_from_email,
        to_email=env.alert_to_email,
        **DUMMY,
    )
    assert ok, "Email alert returned False"
    return True


def test_send_alerts_slow() -> bool:
    """Use send_alerts() convenience function with a 'slow' scenario."""
    print("  Sending 'slow' alert to all configured channels...")
    results = send_alerts(env=env, **DUMMY_SLOW)
    print(f"  Results: {results}")

    # At least one channel should have fired (Slack or Discord are configured)
    any_sent = any(results.values())
    assert any_sent, "No alerts were sent – is anything configured in .env?"
    return True


def test_unconfigured_graceful() -> bool:
    """Ensure functions return False (not crash) when URLs are empty."""
    ok_slack = alert_slack(webhook_url="", **DUMMY)
    ok_discord = alert_discord(webhook_url="", **DUMMY)
    ok_email = alert_email(sendgrid_api_key="", from_email="", to_email="", **DUMMY)

    assert ok_slack is False
    assert ok_discord is False
    assert ok_email is False
    print("  All unconfigured channels returned False gracefully.")
    return True


def main() -> None:
    print()
    print("📢  Uptime Monitor – Alerter Test (Step 3)")
    print()

    tests = [
        ("UNCONFIGURED GRACEFUL", test_unconfigured_graceful),
        ("SLACK", test_slack),
        ("DISCORD", test_discord),
        ("EMAIL", test_email),
        ("SEND_ALERTS (slow)", test_send_alerts_slow),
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
