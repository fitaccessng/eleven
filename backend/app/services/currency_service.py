import asyncio
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

from app.core.config import settings


SUPPORTED_CURRENCIES = {
    "USD": {"symbol": "$", "locale": "en-US", "decimals": 2},
    "EUR": {"symbol": "€", "locale": "de-DE", "decimals": 2},
    "GBP": {"symbol": "£", "locale": "en-GB", "decimals": 2},
    "NGN": {"symbol": "₦", "locale": "en-NG", "decimals": 2},
    "ZAR": {"symbol": "R", "locale": "en-ZA", "decimals": 2},
    "CAD": {"symbol": "C$", "locale": "en-CA", "decimals": 2},
    "AUD": {"symbol": "A$", "locale": "en-AU", "decimals": 2},
    "JPY": {"symbol": "¥", "locale": "ja-JP", "decimals": 0},
    "CNY": {"symbol": "¥", "locale": "zh-CN", "decimals": 2},
    "SGD": {"symbol": "S$", "locale": "en-SG", "decimals": 2},
}


class CurrencyService:
    def __init__(self, cache_seconds: int = 3600):
        self.cache_seconds = cache_seconds
        self._rates = {"USD": 1.0}
        self._updated_at = 0.0
        self._base_url = getattr(settings, "exchange_rates_api_url", "https://api.frankfurter.app")
        self._cache_path = Path(getattr(settings, "exchange_rates_cache_path", "exchange_rates.json"))
        self._load_persistent_cache()

    def preferred_currency(self, currency: str | None) -> str:
        currency = (currency or "USD").upper()
        return currency if currency in SUPPORTED_CURRENCIES else "USD"

    def convert_usd(self, amount_usd: int | float, currency: str) -> dict:
        currency = self.preferred_currency(currency)
        rate = self._rates.get(currency, 1.0)
        converted = float(amount_usd) * float(rate)
        if currency == "JPY":
            converted = round(converted)
        else:
            converted = round(converted, SUPPORTED_CURRENCIES[currency]["decimals"])
        return {
            "amount_usd": amount_usd,
            "currency": currency,
            "exchange_rate": float(rate),
            "converted_amount": converted,
            "symbol": SUPPORTED_CURRENCIES[currency]["symbol"],
            "decimals": SUPPORTED_CURRENCIES[currency]["decimals"],
            "locale": SUPPORTED_CURRENCIES[currency]["locale"],
            "rates_updated_at": self._updated_at,
        }

    def get_rates(self, force_refresh: bool = False) -> dict:
        now = time.time()
        if not force_refresh and now - self._updated_at < self.cache_seconds:
            return self._rates

        symbols = ",".join(SUPPORTED_CURRENCIES.keys())
        url = f"{self._base_url.rstrip('/')}/latest?from=USD&to={urllib.parse.quote(symbols)}"
        try:
            request = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "ELEVENQUEST/1.0"})
            with urllib.request.urlopen(request, timeout=8) as response:
                payload = json.loads(response.read().decode("utf-8"))
            fetched = payload.get("rates", {})
            rates = {"USD": 1.0}
            for currency in SUPPORTED_CURRENCIES:
                if currency == "USD":
                    continue
                rate = fetched.get(currency)
                if isinstance(rate, (int, float)) and float(rate) > 0:
                    rates[currency] = float(rate)
            missing = [currency for currency, rate in ((code, 0) for code in SUPPORTED_CURRENCIES) if currency not in rates and currency != "USD"]
            if "NGN" in missing:
                try:
                    secondary_url = "https://open.er-api.com/v6/latest/USD"
                    with urllib.request.urlopen(urllib.request.Request(secondary_url, headers={"User-Agent": "ELEVENQUEST/1.0"}), timeout=8) as response:
                        secondary = json.loads(response.read().decode("utf-8"))
                    secondary_rates = secondary.get("rates", {})
                    for currency in missing:
                        rate = secondary_rates.get(currency)
                        if isinstance(rate, (int, float)) and float(rate) > 0:
                            rates[currency] = float(rate)
                except (OSError, TimeoutError, json.JSONDecodeError, urllib.error.URLError, ValueError):
                    pass
            if len(rates) > 1:
                self._rates = rates
                self._updated_at = now
                self._save_persistent_cache()
        except (OSError, TimeoutError, json.JSONDecodeError, urllib.error.URLError, ValueError):
            return self._rates
        return self._rates

    def status(self) -> dict:
        return {
            "base_currency": "USD",
            "supported_currencies": sorted(SUPPORTED_CURRENCIES.keys()),
            "rates_updated_at": self._updated_at,
            "cached": bool(self._updated_at),
            "fallback_available": bool(self._rates),
        }

    def _load_persistent_cache(self) -> None:
        try:
            if self._cache_path.exists():
                payload = json.loads(self._cache_path.read_text())
                rates = payload.get("rates")
                updated_at = payload.get("updated_at")
                if isinstance(rates, dict) and isinstance(updated_at, (int, float)):
                    if all(isinstance(rates.get(code), (int, float)) for code in SUPPORTED_CURRENCIES if code != "USD"):
                        self._rates = {"USD": 1.0, **{code: float(rates[code]) for code in SUPPORTED_CURRENCIES if code != "USD"}}
                        self._updated_at = float(updated_at)
        except (OSError, json.JSONDecodeError):
            pass

    def _save_persistent_cache(self) -> None:
        try:
            self._cache_path.parent.mkdir(parents=True, exist_ok=True)
            self._cache_path.write_text(json.dumps({"rates": self._rates, "updated_at": self._updated_at}))
        except OSError:
            pass


currency_service = CurrencyService()
