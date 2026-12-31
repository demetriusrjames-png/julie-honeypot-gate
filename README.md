# julie-honeypot-gate
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-demetriusrjames-png-julie-honeypot-gate-d2304adc/badge.svg)](https://www.tensorblock.co/mcp/servers/github-demetriusrjames-png-julie-honeypot-gate-d2304adc)


Pre-swap honeypot and risk gate for trading bots and agents, backed by
[Julie Security Network](https://juliesecuritynetwork.com/).

Disclosure: published by Demetrius James, Julie Security Network.

## Install (APM)

```
apm install demetriusrjames-png/julie-honeypot-gate#v1.0.0
```

## What it does

Before swapping into an unfamiliar token, your agent runs one Julie check
(MCP, npm `julie-guard`, or HTTP/x402) and reads the verdict: quarantined
means do not swap; clear means proceed with your normal trade checks.

Pricing: 1 free check per 24 hours, then $0.01 per check via x402, or a
$4.99 / 24-hour pass for volume. Set a spend cap before enabling autopay.

- Site and docs: https://juliesecuritynetwork.com/
- MCP: https://juliesecuritynetwork.com/mcp
- FREYDOG utility token: https://juliesecuritynetwork.com/freydog
