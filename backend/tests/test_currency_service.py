import json
from pathlib import Path

from app.services.currency_service import CurrencyService, SUPPORTED_CURRENCIES


def test_supported_currency_selection_and_conversion(tmp_path: Path):
    cache = tmp_path / "rates.json"
    cache.write_text(json.dumps({
        "rates": {
            "USD": 1.0,
            "EUR": 0.92,
            "GBP": 0.79,
            "NGN": 1550.0,
            "ZAR": 18.5,
            "CAD": 1.36,
            "AUD": 1.52,
            "JPY": 150.0,
            "CNY": 7.2,
            "SGD": 1.34,
        },
        "updated_at": 100.0,
    }))
    service = CurrencyService(cache_seconds=3600)
    service._cache_path = cache
    service._load_persistent_cache()

    usd = service.convert_usd(1000, "USD")
    eur = service.convert_usd(1000, "EUR")
    ngn = service.convert_usd(1000, "NGN")

    assert usd["converted_amount"] == 1000
    assert eur["converted_amount"] == 920.0
    assert ngn["converted_amount"] == 1550000.0
    assert "JPY" in SUPPORTED_CURRENCIES
    assert service.preferred_currency("INVALID") == "USD"


def test_exchange_rate_failure_uses_persistent_cache(tmp_path: Path):
    cache = tmp_path / "rates.json"
    cache.write_text(json.dumps({
        "rates": {code: (1.0 if code == "USD" else 2.0) for code in SUPPORTED_CURRENCIES},
        "updated_at": 123.0,
    }))
    service = CurrencyService(cache_seconds=0)
    service._cache_path = cache
    service._load_persistent_cache()

    service._base_url = "http://127.0.0.1:1"
    rates = service.get_rates(force_refresh=True)
    assert rates["EUR"] == 2.0
