"""Julie Security Network API client (stdlib only, zero dependencies).

Endpoints verified against https://juliesecuritynetwork.com/openapi.json
(2026-12-25):
  POST /api/audit            {address, chain="base"}   ($0.01 x402; 1 free scan is app-only)
  GET  /api/scan             ?contract=&chain=base     (same billing)
  GET  /api/quarantine/count
  GET  /api/quarantine/recent?limit=15
  GET  /api/quarantine       ?limit=&offset=&chain=&search=
  GET  /mcp                  MCP server info (15 tools; streamable HTTP)
  POST /mcp                  MCP JSON-RPC (initialize / tools/list / tools/call)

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
    """HTTP 402: pay $0.01 via x402 or use a pass (free scan is app-only).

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
        headers = {"Accept": "application/json", "User-Agent": "julie-guard-python/3.8.1"}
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

    # -- risk checks ($0.01 x402; 1 free scan is in the downloaded app only) --
    def audit(self, address: str, chain: str = "base") -> Dict[str, Any]:
        """Pre-trade honeypot/contract risk audit. POST /api/audit."""
        if not address:
            raise ValueError("address is required")
        return self._request("POST", "/api/audit", payload={"address": address, "chain": chain})

    def scan(self, contract: str, chain: str = "base") -> Dict[str, Any]:
        """Homepage/app scan alias, same billing. GET /api/scan."""
        if not contract:
            raise ValueError("contract is required")
        return self._request("GET", "/api/scan", params={"contract": contract, "chain": chain})

    def is_safe_to_trade(self, address: str, chain: str = "base") -> bool:
        """Convenience gate: True only on an explicit allow/clear verdict.

        Unknown or missing verdicts return False (fail closed). Inspect
        ``audit()`` directly if you need the evidence/confidence fields.
        """
        result = self.audit(address, chain)
        verdict = str(result.get("verdict", "")).lower()
        return verdict in {"allow", "allowed", "clear", "safe", "pass", "ok"}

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
    or a signed x402 ``payment_header`` for paid checks ($0.01; the 1 free
    scan is in the downloaded app only).
    """
    client = JulieClient(session_key=session_key, payment_header=payment_header,
                         transport=transport)
    try:
        return client.is_safe_to_trade(address, chain)
    except JulieError:
        return False
