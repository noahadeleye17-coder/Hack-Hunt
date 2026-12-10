"""Tells cash prizes apart from everything else (credits, swag, project tokens).

Devpost says outright how many prizes are cash, so this is for free-text
prize lines like HackList's. USDC and USDT count as cash; other tokens don't.
"""

import re

CASH, NON_CASH, UNKNOWN = "cash", "non-cash", "unknown"

_FIAT = ("usd|usdc|usdt|eur|gbp|ngn|inr|cad|aud|nzd|sgd|hkd|jpy|cny|krw|thb|idr|php|vnd|myr|"
         "chf|sek|nok|dkk|pln|brl|mxn|zar|kes|ghs|egp|aed|sar|try|ils")

_UNSTATED = re.compile(r"^\W*not (?:yet )?(?:published|listed|stated|disclosed|announced)\b", re.I)
_NOT_ANNOUNCED = re.compile(r"\b(to be announced|not yet announced|tba|tbd|coming soon)\b", re.I)
_NO_PRIZE = re.compile(r"^\s*(none|no prizes?|n/?a|-)\s*$", re.I)
_NO_CASH = re.compile(r"\b(no|non)[- ]cash\b", re.I)
_CASH_WORD = re.compile(r"\bcash\b", re.I)
_STABLECOIN = re.compile(r"\b(usdc|usdt)\b", re.I)
# A money amount: a currency symbol or code next to a number.
_MONEY = re.compile(
    rf"(?:[$€£₦₹¥₩]\s?\d|\d[\d,.]*\s?[km]?\s*(?:{_FIAT}|lakh|crore)\b|\b(?:{_FIAT}|rs\.?)\s?\$?\s?\d)",
    re.I,
)
_CLAUSE_END = re.compile(r"[+;]|\bplus\b", re.I)
_NOT_MONEY = re.compile(r"\b(credits?|vouchers?|tokens?|compute|gpu|hardware|swag|subscriptions?)\b", re.I)
# A project token rather than money: "$FOBO", "$1,000 in $SERV", "$20,000 in GNOT".
_TICKER = re.compile(
    r"\$[A-Za-z]{2,}\b"
    r"|\b(?:in|paid in)\s+([A-Z]{2,6})\b(?![\w ]{0,20}\b(?:credits?|compute|subscriptions?|vouchers?)\b)"
)
_USD = re.compile(r"(?:\$|\bus\$)\s?(\d[\d,]*(?:\.\d+)?)\s*([km])?\b|(\d[\d,]*(?:\.\d+)?)\s*(?:usd|usdc|usdt)\b", re.I)


def classify(text: str) -> str:
    """CASH if any prize is real money, NON_CASH if none is, UNKNOWN when the
    prize hasn't been announced or isn't stated."""
    text = (text or "").strip()
    if not text or _UNSTATED.search(text):
        return UNKNOWN
    if _NO_PRIZE.match(text) or _NO_CASH.search(text):
        return NON_CASH
    if _CASH_WORD.search(text) or _STABLECOIN.search(text):
        return CASH
    if not _has_token(text) and any(_is_money(text, m) for m in _MONEY.finditer(text)):
        return CASH
    return UNKNOWN if _NOT_ANNOUNCED.search(text) else NON_CASH


def usd_value(text: str) -> float | None:
    """The first US dollar amount in a cash prize line, for scoring."""
    m = _USD.search(text or "")
    if not m:
        return None
    number, suffix = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), None)
    value = float(number.replace(",", ""))
    return value * {"k": 1_000, "m": 1_000_000}.get((suffix or "").lower(), 1)


def _is_money(text: str, m: re.Match) -> bool:
    """An amount counts unless its own clause says it's credits, hardware and so on."""
    rest = text[m.end():]
    end = _CLAUSE_END.search(rest)
    return not _NOT_MONEY.search(rest[:end.start()] if end else rest)


def _has_token(text: str) -> bool:
    for m in _TICKER.finditer(text):
        code = m.group(1)
        if code is None or not re.fullmatch(_FIAT, code, re.I):
            return True
    return False
