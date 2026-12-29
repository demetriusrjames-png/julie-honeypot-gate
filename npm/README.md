# julie-guard

Pre-swap quarantine/risk gate for on-chain trading bots and AI agents,
by [Julie Security Network](https://juliesecuritynetwork.com).
All newly created tokens are quarantined by default until certified.
Every verdict separates `technical_risk` from `certification_status`:
**Quarantined: uncertified. Technical risk: not confirmed.
Certification clears the quarantine status; it is not a guarantee of
safety.** Fail closed on 402/timeout/unknown.

## Install

```bash
npm install julie-guard
```

## Use

```js
const { checkPreSwap, tokenStatus } = require('julie-guard');
const r = await checkPreSwap('base', tokenAddress);
if (r.action !== 'PROCEED') throw new Error('Blocked by Julie: ' + r.reason);
const status = await tokenStatus('base', tokenAddress); // badge + clearance
```

## Pricing

- 10 free bot/web/MCP checks/day per caller, then $0.01/check x402
  (Base USDC) or $4.99/24h pass (1,000 scans; set `JULIE_SESSION_KEY`)
- Downloaded app: 1 free scan total (separate from the daily bot quota)
- $199/mo stream; certification $79 until January 1, 2027, then $179;
  express $149 until January 1, 2027, then $249
- Scan-to-Win: $4.99-plan scans earn 1 ticket each
  January 1, 2027-April 1, 2027; free/$0.01 scans earn zero tickets
- Card settles via Stripe/bank; crypto settles direct to the master
  wallet: https://juliesecuritynetwork.com/pay

## Docs

- API: https://juliesecuritynetwork.com/docs/api
- MCP (15 tools): https://juliesecuritynetwork.com/mcp
- Launchpad/DEX pack: https://juliesecuritynetwork.com/launchpad-pack
- Frameworks (AgentKit / Solana Agent Kit / Hummingbot):
  https://juliesecuritynetwork.com/docs/frameworks
- Canonical report: `/report/{chain}/{contract}` ·
  Funnel: `GET /api/funnel/daily` (aggregate only)

MIT. Julie will never ask for your seed phrase, private key, or
password. Contact: admin@juliesecuritynetwork.com
