from decimal import Decimal
import json
import io
import pytest
from deepseek_account import estimate, get_balance, parse_balance, AccountError, URL


def test_rates_and_cache():
    assert estimate("deepseek-flash", "peak", 0, 1_000_000, 200_000) == Decimal("0.54")
    assert estimate("deepseek-v4-pro", "off-peak", 1_000_000, 0, 1_000_000) == Decimal("2.002")


def test_invalid_counts():
    for count in (-1, 1.5, True):
        with pytest.raises(ValueError):
            estimate("deepseek-flash", "peak", count, 0, 0)


def test_balance_fixed_endpoint_and_currency():
    class Mock:
        def open(self, req, timeout):
            assert req.full_url == URL
            assert req.get_method() == "GET"
            assert req.get_header("Authorization") == "Bearer test-only-key"
            return io.BytesIO(json.dumps({"is_available": True, "balance_infos":[{"currency":"USD","total_balance":"4.50"}]}).encode())
    assert get_balance("test-only-key", Mock()) == {"is_available":True,"balance_infos":[{"currency":"USD","total_balance":"4.50"}]}


def test_malformed_balance_fails_closed():
    with pytest.raises(AccountError):
        parse_balance({"is_available":True,"balance_infos":[{"currency":"USD","total_balance":"NaN"}]})
    with pytest.raises(AccountError):
        get_balance("bad key")
