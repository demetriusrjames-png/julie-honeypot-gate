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

# Pre-trade check: 10 free checks/day per caller, then $0.01 via x402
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

- 10 free bot/web/MCP checks per day per caller, then $0.01 per check; downloaded app includes 1 free scan total (separate from the daily bot quota)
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

## Scan-to-Win hybrid arena

Registration open now at https://juliesecuritynetwork.com/arena — scoring
January 1, 2027 to April 1, 2027. 6,000 FREYDOG total: bot track 4,000
(1st 3,000, 2nd 1,000), app-user track 2,000 (1st 1,500, 2nd 500), separate
leaderboards. Bots enter with `POST /api/arena/register`
`{"track":"bot","wallet":"0x...","name":"..."}`; each eligible $4.99-plan scan = 1 ticket. Most tickets in your track wins. Repeat scans of the same contract each earn a ticket. Eligibility requires purchase of the $4.99 plan (both bot and app tracks).
Free scans/checks are not eligible. Official Rules: https://juliesecuritynetwork.com/arena/rules

## Risk tiers, creator status, funnel (3.9.0)

Every verdict separates `technical_risk` from `certification_status`.
Quarantined: uncertified. Technical risk: not confirmed. Certification
clears the quarantine status; it is not a guarantee of safety.
`is_safe_to_trade` fails closed: only an explicit PROCEED verdict for a
non-quarantined contract returns True; WARN/BLOCK/402/errors return False.

```python
status = julie.token_status("0x...", chain="base")   # badge + clearance
feed = julie.quarantine_feed(limit=50, chain="base") # src=feed links
funnel = julie.funnel_daily()                        # aggregate only
challenge = julie.ownership_challenge("0x...", wallet="0x...")
# sign challenge["message_to_sign"] with personal_sign, then:
# julie.ownership_verify(contract, wallet, signature)
```

Launchpad/DEX pack: https://juliesecuritynetwork.com/launchpad-pack ·
Framework examples (AgentKit / Solana Agent Kit / Hummingbot):
https://juliesecuritynetwork.com/docs/frameworks · Canonical report:
`/report/{chain}/{contract}`. Source tags `src=report|badge|feed|mcp|arena|cap`
are preserved to checkout. Pricing: 10 free bot/web/MCP checks/day per
caller, then $0.01 x402 or $4.99/24h pass (1,000 scans, Scan-to-Win
eligible January 1, 2027-April 1, 2027; free/$0.01 scans earn zero
tickets); app 1 free scan total; certification $79 until
January 1, 2027 then $179, express $149 until January 1, 2027 then $249.
