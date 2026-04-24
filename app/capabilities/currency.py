from __future__ import annotations

import re
from typing import Any

from .base import Capability, CapabilityMeta

_RATES: dict[str, float] = {
    "USD": 1.0,
    "EUR": 0.92,
    "GBP": 0.79,
    "JPY": 153.4,
    "CAD": 1.37,
    "AUD": 1.55,
    "CHF": 0.90,
    "CNY": 7.24,
    "INR": 83.5,
    "MXN": 17.2,
    "KRW": 1345.0,
    "SGD": 1.35,
}

_ALIASES: dict[str, str] = {
    "dollars": "USD", "dollar": "USD", "usd": "USD",
    "euros": "EUR", "euro": "EUR", "eur": "EUR",
    "pounds": "GBP", "pound": "GBP", "gbp": "GBP",
    "yen": "JPY", "jpy": "JPY",
    "canadian": "CAD", "cad": "CAD",
    "australian": "AUD", "aud": "AUD",
    "franc": "CHF", "chf": "CHF",
    "yuan": "CNY", "cny": "CNY",
    "rupees": "INR", "rupee": "INR", "inr": "INR",
    "peso": "MXN", "mxn": "MXN",
    "won": "KRW", "krw": "KRW",
    "sgd": "SGD",
}


def _resolve(token: str) -> str | None:
    t = token.strip().lower()
    if t in _ALIASES:
        return _ALIASES[t]
    if t.upper() in _RATES:
        return t.upper()
    return None


def _parse_conversion(query: str) -> tuple[float, str, str]:
    match = re.compile(
        r"([\d,]+(?:\.\d+)?)\s*([a-zA-Z ]+?)\s+(?:to|in|into)\s+([a-zA-Z ]+)",
        re.I,
    ).search(query)
    if not match:
        raise ValueError("Could not parse currency conversion. Use: '<amount> <from> to <to>'.")

    amount = float(match.group(1).replace(",", ""))
    from_cur = _resolve(match.group(2).strip())
    to_cur = _resolve(match.group(3).strip())

    if not from_cur:
        raise ValueError(f"Unknown currency: {match.group(2).strip()!r}")
    if not to_cur:
        raise ValueError(f"Unknown currency: {match.group(3).strip()!r}")

    return amount, from_cur, to_cur


class CurrencyCapability(Capability):
    meta = CapabilityMeta(
        name="currency",
        description="Convert amounts between currencies using exchange rates.",
        actions=("convert_currency",),
    )

    def execute(self, query: str) -> dict[str, Any]:
        amount, from_cur, to_cur = _parse_conversion(query)
        converted = (amount / _RATES[from_cur]) * _RATES[to_cur]
        return {
            "from": {"amount": amount, "currency": from_cur},
            "to": {"amount": round(converted, 4), "currency": to_cur},
            "rate": round(_RATES[to_cur] / _RATES[from_cur], 6),
            "note": "Rates are mocked for POC purposes.",
        }
