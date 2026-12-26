---
name: julie-honeypot-gate
description: Check a token contract for honeypot and sellability risk before a swap, buy, or trade. Use when an agent or trading bot is about to trade an unfamiliar token on Base or another supported chain.
---

# Julie honeypot gate

Disclosure: this skill is published by Demetrius James, Julie Security Network.
It points your agent at Julie's public check service. It does not hold keys,
sign transactions, or move funds.

## When to use

Before swapping into, buying, or routing a trade through a token contract you
have not already verified, run one Julie check and read the verdict before
proceeding.

## How to check

Pick whichever route your stack already supports:

1. **MCP** — connect to `https://juliesecuritynetwork.com/mcp` and call the
   audit/check tool with the token contract address and chain.
2. **npm** — `npm install julie-guard`, then use the client to check the
   contract address before the swap.
3. **HTTP / x402** — see the developer and autopay documentation at
   https://juliesecuritynetwork.com/ for the paid-check endpoints.

## Pricing

- 1 free check per 24 hours.
- Then $0.01 per check via x402, or use a $4.99 / 24-hour pass for volume.
- Set a spend cap in your bot before enabling any autopay. Never enable
  uncapped autopay.

## How to act on the result

- **Quarantined / honeypot verdict:** do not swap. Surface the verdict and
  the contract address to the operator.
- **Clear verdict:** proceed with your normal trade checks. A clear result is
  one signal, not a guarantee — keep your own slippage, liquidity, and
  position-size rules.
- **Check unavailable or timed out:** fail closed for unfamiliar tokens, or
  ask the operator. Do not silently skip the gate.

## Links

- Site and docs: https://juliesecuritynetwork.com/
- FREYDOG utility token: https://juliesecuritynetwork.com/freydog
