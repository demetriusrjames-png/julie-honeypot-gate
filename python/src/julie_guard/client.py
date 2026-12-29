"""Julie Security Network API client (stdlib only, zero dependencies).

Endpoints verified against https://juliesecuritynetwork.com/openapi.json
(2026-12-29):
  POST /api/audit            {address, chain="base"}   (10 free checks/day per caller, then $0.01 x402)
  GET  /api/scan             ?contract=&chain=base     (same billing)
  GET  /api/quarantine/count
  GET  /api/quarantine/recent?limit=15
  GET  /api/quarantine       ?limit=&offset=&chain=&search=
  GET  /mcp                  MCP server info (15 tools; streamable HTTP)
  POST /mcp                  MCP JSON-RPC (initialize / tools/list / tools/call)
  GET  /api/token/status     creator/launchpad status + badge + clearance
  GET  /api/quarantine/feed  newly-quarantined feed (recent window)
  GET  /api/funnel/daily     aggregate daily funnel (no IP/contract)
  GET  /api/creator/ownership/challenge + POST .../verify (personal_sign)

Every verdict separates technical_risk from certification_status.
Quarantined: uncertified. Technical risk: not confirmed.
Certification clears the quarantine status; it is not a guarantee
of safety. Scan-to-Win: $4.99-plan scans earn 1 ticket each
January 1, 2027-April 1, 2027; free/$0.01 scans earn zero.

Auth/payment headers supported by the API: X-Payment / Payment-Signature
(x402), X-Session-Key ($4.99/24h pass or $199/mo stream). This client
never signs or pays on its own.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, Optional

DEFAULT_BASE_URL = "https://juliesecuritynetwork.com"
MCP_URL = "https://juliesecuritynetwork.com/mcp"

# transport(method, url, headers, body_bytes|None) -> (status, headers, body_bytes)
Transport = Callable[[str, str, Dict[str, str], Optional[bytes]], Any]


class JulieError(Exception):
    def __init__(self, status: int, body: Any):
        super().__init__(f"Julie API error {status}: {body!r}")
        self.status = status
        self.body = body


class PaymentRequired(JulieError):
    """HTTP 402: free daily quota used: pay $0.01 via x402 or use a pass.

    ``details`` holds the server's x402 payment requirements verbatim.
    Retry by passing ``payment_header=...`` (signed x402 payload) or a
    ``session_key`` from a $4.99 pass / $199 stream to the client.
    """

    def __init__(self, body: Any):
        super().__init__(402, body)
        self.details = body


def _urllib_transport(method, url, headers, body):
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as resp:  # noqa: S310 (fixed https base)
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers or {}), exc.read()


class JulieClient:
    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        session_key: Optional[str] = None,
        payment_header: Optional[str] = None,
        timeout: float = 30.0,
        transport: Optional[Transport] = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.session_key = session_key
        self.payment_header = payment_header
        self.timeout = timeout
        self._transport = transport or _urllib_transport

    # -- low level -----------------------------------------------------
    def _request(self, method: str, path: str, params=None, payload=None):
        url = self.base_url + path
        if params:
            url += "?" + urllib.parse.urlencode(
                {k: v for k, v in params.items() if v is not None}
            )
        headers = {"Accept": "application/json", "User-Agent": "julie-guard-python/3.9.0"}
        body = None
        if payload is not None:
            body = json.dumps(payload).encode()
            headers["Content-Type"] = "application/json"
        if self.session_key:
            headers["X-Session-Key"] = self.session_key
        if self.payment_header:
            headers["Payment-Signature"] = self.payment_header
        status, _resp_headers, raw = self._transport(method, url, headers, body)
        try:
            data = json.loads(raw.decode() if isinstance(raw, (bytes, bytearray)) else raw)
        except Exception:
            data = raw
        if status == 402:
            raise PaymentRequired(data)
        if status >= 400:
            raise JulieError(status, data)
        return data

    # -- risk checks (10 free checks/day per caller, then $0.01 x402) --
    def audit(self, address: str, chain: str = "base",
              src: str = "mcp") -> Dict[str, Any]:
        """Pre-trade honeypot/contract risk audit. POST /api/audit.
        10 free checks/day per caller, then $0.01 x402 (402 raises
        PaymentRequired with the cap upgrade prompt: $0.01 = 0
        Scan-to-Win tickets vs $4.99 pass = 1,000 eligible scans)."""
        if not address:
            raise ValueError("address is required")
        return self._request("POST", "/api/audit",
                             payload={"address": address, "chain": chain,
                                      "src": src})

    def scan(self, contract: str, chain: str = "base",
             src: str = "mcp") -> Dict[str, Any]:
        """Homepage/app scan alias, same billing. GET /api/scan."""
        if not contract:
            raise ValueError("contract is required")
        return self._request("GET", "/api/scan",
                             params={"contract": contract, "chain": chain,
                                     "src": src})

    def is_safe_to_trade(self, address: str, chain: str = "base") -> bool:
        """Convenience gate, fail closed: True only on an explicit
        PROCEED verdict for a non-quarantined contract with no
        confirmed technical risk. Quarantined/uncertified (WARN),
        BLOCK, 402 and errors all return False. This is risk
        intelligence, not a guarantee any token is safe."""
        result = self.audit(address, chain)
        return (str(result.get("verdict", "")).upper() == "PROCEED"
                and not result.get("quarantined")
                and result.get("technical_risk") != "confirmed")

    # Back-compat alias (3.7.0 exposed is_safe)
    def is_safe(self, address: str, chain: str = "base") -> bool:
        return self.is_safe_to_trade(address, chain)

    # -- quarantine registry (free reads) ------------------------------
    def quarantine_count(self) -> Dict[str, Any]:
        return self._request("GET", "/api/quarantine/count")

    def quarantine_recent(self, limit: int = 15) -> Dict[str, Any]:
        return self._request("GET", "/api/quarantine/recent", params={"limit": limit})

    def quarantine_board(self, limit: int = 25, offset: int = 0,
                         chain: str = "all", search: str = "") -> Dict[str, Any]:
        return self._request(
            "GET", "/api/quarantine",
            params={"limit": limit, "offset": offset, "chain": chain, "search": search},
        )

    # -- creator / launchpad (free) --------------------------------------
    def token_status(self, contract: str, chain: str = "base") -> Dict[str, Any]:
        """GET /api/token/status: tiers, badge embed, canonical report
        /report/{chain}/{contract}, clearance URLs (src=report)."""
        return self._request("GET", "/api/token/status",
                             params={"contract": contract, "chain": chain})

    def quarantine_feed(self, limit: int = 50, chain: str = "all",
                        since: str = "") -> Dict[str, Any]:
        """GET /api/quarantine/feed: newly quarantined, src=feed links."""
        return self._request("GET", "/api/quarantine/feed",
                             params={"limit": limit, "chain": chain,
                                     "since": since or None})

    def funnel_daily(self, day: str = "") -> Dict[str, Any]:
        """GET /api/funnel/daily: aggregate funnel, no IP/contract."""
        return self._request("GET", "/api/funnel/daily",
                             params={"day": day} if day else None)

    def ownership_challenge(self, contract: str, chain: str = "base",
                            wallet: str = "") -> Dict[str, Any]:
        """Creator ownership pre-check step 1: exact message to sign
        with personal_sign. Never a seed phrase or private key."""
        return self._request("GET", "/api/creator/ownership/challenge",
                             params={"contract": contract, "chain": chain,
                                     "wallet": wallet or None})

    def ownership_verify(self, contract: str, wallet: str, signature: str,
                         chain: str = "base",
                         expected_deployer: str = "") -> Dict[str, Any]:
        """Step 2: signer vs wallet / on-chain owner() / deployer.
        Fail-safe: unverified never blocks checkout."""
        return self._request("POST", "/api/creator/ownership/verify",
                             payload={"contract": contract, "chain": chain,
                                      "wallet": wallet, "signature": signature,
                                      "expected_deployer": expected_deployer})

    # -- MCP ------------------------------------------------------------
    def mcp_info(self) -> Dict[str, Any]:
        """GET /mcp server info. Full MCP endpoint: https://juliesecuritynetwork.com/mcp"""
        return self._request("GET", "/mcp")

    def mcp_tools(self) -> Dict[str, Any]:
        """JSON-RPC tools/list over streamable HTTP (introspection, no payment)."""
        return self._request(
            "POST", "/mcp",
            payload={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
        )


def is_safe(address: str, chain: str = "base", session_key: Optional[str] = None,
            payment_header: Optional[str] = None, payer_wallet: Optional[str] = None,
            transport: Optional[Transport] = None) -> bool:
    """Back-compat shim for 3.7.0: ``from julie_guard import is_safe``.

    True only on an explicit allow/clear verdict; unknown verdicts,
    payment-required (402) and API errors return False (fail closed).
    ``payer_wallet`` is accepted for 3.7.0 call compatibility and ignored:
    this client never pays automatically. Pass ``session_key`` (pass/stream)
    or a signed x402 ``payment_header`` for paid checks (10 free
    bot/web/MCP checks/day per caller, then $0.01; downloaded app
    includes 1 free scan total, separate from the daily bot quota).
    """
    client = JulieClient(session_key=session_key, payment_header=payment_header,
                         transport=transport)
    try:
        return client.is_safe_to_trade(address, chain)
    except JulieError:
        return False
