"""Thin Python client for Julie Security Network.

Core scoring/quarantine logic stays server-side; this package only calls
the public API at https://juliesecuritynetwork.com . No payment is ever
made automatically: a 402 response raises PaymentRequired with the x402
details so the caller (or its wallet layer) decides whether to pay.
"""
from .client import JulieClient, JulieError, PaymentRequired, is_safe

__all__ = ["JulieClient", "JulieError", "PaymentRequired", "is_safe"]
__version__ = "3.9.0"
