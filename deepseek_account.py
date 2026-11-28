"""DeepSeek balance lookup and dated token cost estimates, no inference calls."""
from decimal import Decimal, InvalidOperation
import json
import urllib.request
import urllib.error

URL = "https://api.deepseek.com/user/balance"
PRICING_SOURCE = "https://api-docs.deepseek.com/quick_start/pricing/"
PRICING_AS_OF = "2026-11-28"
# USD per million tokens: cached input, uncached input, output.
RATES = {
    ("deepseek-flash", "off-peak"): ("0.003", "0.15", "0.6"),
    ("deepseek-flash", "peak"): ("0.006", "0.30", "1.2"),
    ("deepseek-v4-pro", "off-peak"): ("0.022", "0.66", "1.98"),
    ("deepseek-v4-pro", "peak"): ("0.044", "1.32", "3.96"),
}


class AccountError(RuntimeError):
    pass


def estimate(model, period, cached, uncached, output):
    if (model, period) not in RATES:
        raise ValueError("Unknown pricing profile")
    counts = (cached, uncached, output)
    if any(type(n) is not int or not 0 <= n <= 10**15 for n in counts):
        raise ValueError("Token counts must be nonnegative integers")
    return sum(Decimal(n) * Decimal(r) for n, r in zip(counts, RATES[model, period])) / Decimal(1_000_000)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def parse_balance(data):
    if not isinstance(data, dict) or type(data.get("is_available")) is not bool:
        raise AccountError("Invalid balance response")
    infos = data.get("balance_infos")
    if not isinstance(infos, list) or len(infos) > 10:
        raise AccountError("Invalid balance response")
    balances = []
    for row in infos:
        if not isinstance(row, dict) or row.get("currency") not in ("USD", "CNY"):
            raise AccountError("Invalid balance currency")
        try:
            amount = Decimal(row["total_balance"])
            if not amount.is_finite():
                raise ValueError()
        except (KeyError, TypeError, InvalidOperation, ValueError):
            raise AccountError("Invalid balance amount") from None
        balances.append({"currency": row["currency"], "total_balance": str(amount)})
    return {"is_available": data["is_available"], "balance_infos": balances}


def get_balance(key, opener=None):
    if not isinstance(key, str) or not key.strip() or len(key) > 1024 or any(c.isspace() for c in key):
        raise AccountError("A valid API key is required")
    req = urllib.request.Request(URL, method="GET", headers={
        "Authorization": "Bearer " + key, "Accept": "application/json"
    })
    opener = opener or urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    try:
        with opener.open(req, timeout=20) as response:
            raw = response.read(65537)
        if len(raw) > 65536:
            raise AccountError("Balance response too large")
        return parse_balance(json.loads(raw))
    except urllib.error.HTTPError as exc:
        raise AccountError(f"Balance request rejected (HTTP {exc.code})") from None
    except (urllib.error.URLError, OSError, ValueError):
        raise AccountError("Balance lookup failed") from None
