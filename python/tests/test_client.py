"""Mock-transport tests. No live calls: never burns the free check or pays."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from julie_guard import JulieClient, JulieError, PaymentRequired, is_safe  # noqa: E402


def make_client(responses):
    calls = []

    def transport(method, url, headers, body):
        calls.append((method, url, headers, body))
        status, payload = responses.pop(0)
        return status, {}, json.dumps(payload).encode()

    return JulieClient(transport=transport), calls


def test_audit_posts_address_and_chain():
    client, calls = make_client([(200, {"verdict": "block", "confidence": 0.99})])
    out = client.audit("0xabc", chain="base")
    assert out["verdict"] == "block"
    method, url, headers, body = calls[0]
    assert method == "POST" and url.endswith("/api/audit")
    assert json.loads(body) == {"address": "0xabc", "chain": "base", "src": "mcp"}


def test_scan_get_params():
    client, calls = make_client([(200, {"verdict": "clear"})])
    client.scan("0xabc", chain="ethereum")
    assert calls[0][0] == "GET"
    assert "/api/scan?contract=0xabc&chain=ethereum&src=mcp" in calls[0][1]


def test_402_raises_payment_required():
    client, _ = make_client([(402, {"x402Version": 1, "accepts": [{"maxAmountRequired": "10000"}]})])
    try:
        client.audit("0xabc")
        raise AssertionError("expected PaymentRequired")
    except PaymentRequired as exc:
        assert exc.status == 402 and "accepts" in exc.details


def test_session_key_header():
    calls = []

    def transport(method, url, headers, body):
        calls.append(headers)
        return 200, {}, b'{"count": 645000}'

    client = JulieClient(session_key="test-key", transport=transport)
    assert client.quarantine_count()["count"] == 645000
    assert calls[0]["X-Session-Key"] == "test-key"


def test_quarantine_and_mcp_paths():
    client, calls = make_client([(200, {}), (200, {}), (200, {"tools": []}), (200, {})])
    client.quarantine_recent(limit=5)
    client.quarantine_board(limit=10, chain="base")
    client.mcp_tools()
    client.mcp_info()
    assert "/api/quarantine/recent?limit=5" in calls[0][1]
    assert "/api/quarantine?" in calls[1][1] and "chain=base" in calls[1][1]
    assert calls[2][0] == "POST" and calls[2][1].endswith("/mcp")
    assert json.loads(calls[2][3])["method"] == "tools/list"
    assert calls[3][0] == "GET" and calls[3][1].endswith("/mcp")


def test_is_safe_fails_closed():
    client, _ = make_client([
        (200, {"verdict": "WARN", "quarantined": True,
               "technical_risk": "not_confirmed"}),
        (200, {"verdict": "PROCEED", "quarantined": False,
               "technical_risk": "low"}),
        (200, {"verdict": "PROCEED", "quarantined": True,
               "technical_risk": "confirmed"})])
    assert client.is_safe_to_trade("0xabc") is False
    assert client.is_safe_to_trade("0xabc") is True
    assert client.is_safe_to_trade("0xabc") is False


def test_error_status():
    client, _ = make_client([(500, {"error": "boom"})])
    try:
        client.quarantine_count()
        raise AssertionError("expected JulieError")
    except JulieError as exc:
        assert exc.status == 500


def test_module_is_safe_shim():
    client, _ = make_client([(200, {"verdict": "PROCEED", "quarantined": False})])
    assert client.is_safe("0xabc") is True
    _, calls = make_client([])
    def transport(method, url, headers, body):
        return 402, {}, b'{"x402Version": 1}'
    assert is_safe("0xabc", transport=transport) is False
    def transport2(method, url, headers, body):
        return 200, {}, b'{"verdict": "PROCEED", "quarantined": false}'
    assert is_safe("0xabc", chain="base", payer_wallet="0x123", transport=transport2) is True


def test_creator_funnel_paths():
    client, calls = make_client([(200, {}), (200, {}), (200, {}), (200, {})])
    client.token_status("0xabc", chain="base")
    client.quarantine_feed(limit=5, chain="base")
    client.funnel_daily()
    client.ownership_challenge("0xabc", wallet="0xdef")
    assert "/api/token/status?contract=0xabc&chain=base" in calls[0][1]
    assert "/api/quarantine/feed?limit=5&chain=base" in calls[1][1]
    assert calls[2][1].endswith("/api/funnel/daily")
    assert "/api/creator/ownership/challenge?" in calls[3][1]


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print(f"PASS {name}")
    print("All mock tests passed (no live calls made).")
