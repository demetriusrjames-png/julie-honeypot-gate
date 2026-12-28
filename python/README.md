# julie-guard (Python)

Thin Python client for [Julie Security Network](https://juliesecuritynetwork.com) —
a pre-trade honeypot and smart-contract risk gate for AI agents and trading bots.
Also available on npm as `julie-guard` and as a remote MCP server (15 tools) at
`https://juliesecuritynetwork.com/mcp`.

## Install

```bash
pip install julie-guard
```

## Quickstart

```python
from julie_guard import JulieClient, PaymentRequired

julie = JulieClient()

# Quarantine registry (free reads)
print(julie.quarantine_count())
print(julie.quarantine_recent(limit=5))

# Pre-trade check: $0.01 via x402 (the 1 free scan is in the downloaded app only)
try:
    result = julie.audit("0x0000000000000000000000000000000000000000", chain="base")
    print(result.get("verdict"), result.get("confidence"), result.get("evidence"))
except PaymentRequired as exc:
    print("Pay $0.01 via x402 or buy a pass:", exc.details)
```

Gate a swap (fail closed on unknown verdicts):

```python
if not julie.is_safe_to_trade(token_address, chain="base"):
    raise SystemExit("Blocked by Julie quarantine/risk check")
```

## Pricing (server-side, canonical)

- 1 free scan in the downloaded app only (one per user total, no daily reset)
- $0.01 per web/bot/MCP check via x402 (USDC on Base)
- $4.99 / 24h pass (1,000 scans) — pass the key as `JulieClient(session_key=...)`
- $199/month stream
- $79 certificate ($179 from Jan 1, 2027), $149 express ($249 from Jan 1, 2027)

This client never signs transactions or pays automatically. On HTTP 402 it raises
`PaymentRequired` with the server's x402 requirements; your wallet layer decides.

## MCP

Point any MCP client at `https://juliesecuritynetwork.com/mcp` (streamable HTTP,
15 tools). `julie.mcp_info()` and `julie.mcp_tools()` wrap the info/introspection calls.

Docs: https://juliesecuritynetwork.com/docs/api
