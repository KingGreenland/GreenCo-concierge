"""Provider-neutral financial data helpers.
FX conversion uses Frankfurter reference rates. Informational only; no funds move.
Market data remains disabled until a commercially licensed provider is approved.
"""
import json, os, re, ssl, threading, time
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import HTTPSHandler, HTTPRedirectHandler, ProxyHandler, Request, build_opener

_FX_CACHE = {}
_FX_LOCK = threading.Lock()
_FX_TTL_SECONDS = 6 * 60 * 60
_CURRENCY_CODE = re.compile(r"^[A-Z]{3}$")
_MAX_AMOUNT = Decimal("1000000000000")
_FX_PROVIDER_HOST = "api.frankfurter.dev"


class _RejectRedirects(HTTPRedirectHandler):
    """Do not forward a fixed-provider request to a redirected destination."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

class FinanceDataError(ValueError):
    """Safe, user-displayable finance data error."""

def _currency_code(value):
    code = str(value or "").strip().upper()
    if not _CURRENCY_CODE.fullmatch(code):
        raise FinanceDataError("Use a valid three-letter currency code.")
    return code

def _amount(value):
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise FinanceDataError("Enter a valid amount.") from None
    if not amount.is_finite() or abs(amount) > _MAX_AMOUNT:
        raise FinanceDataError("Amount is outside the supported range.")
    return amount

def get_reference_rate(base, quote_currency, *, timeout=8, opener=None):
    base, quote_currency = _currency_code(base), _currency_code(quote_currency)
    if base == quote_currency:
        return {"date": None, "base": base, "quote": quote_currency, "rate": Decimal("1"), "source": "GreenCo identity conversion"}
    key, now = (base, quote_currency), time.time()
    with _FX_LOCK:
        cached = _FX_CACHE.get(key)
        if cached and now - cached[0] < _FX_TTL_SECONDS:
            return dict(cached[1])
    url = "https://" + _FX_PROVIDER_HOST + "/v2/rate/" + quote(base, safe="") + "/" + quote(quote_currency, safe="")
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "GreenCo-Concierge-FX/1.0"})
    client = opener or build_opener(
        ProxyHandler({}),
        HTTPSHandler(context=ssl.create_default_context()),
        _RejectRedirects(),
    )
    try:
        with client.open(request, timeout=timeout) as response:
            raw = response.read(32768)
        payload = json.loads(raw.decode("utf-8"), parse_float=Decimal)
        rate = payload.get("rate")
        if not isinstance(rate, Decimal):
            rate = Decimal(str(rate))
        if not rate.is_finite() or rate <= 0:
            raise FinanceDataError("The rate provider returned an invalid rate.")
        result = {"date": str(payload.get("date") or ""), "base": base, "quote": quote_currency,
                  "rate": rate, "source": "Frankfurter reference rates"}
    except HTTPError as exc:
        if exc.code in (404, 422):
            raise FinanceDataError("That currency pair is not available from the reference-rate provider.") from None
        raise FinanceDataError("The exchange-rate provider is temporarily unavailable.") from None
    except (URLError, TimeoutError, OSError, UnicodeDecodeError, json.JSONDecodeError, InvalidOperation, TypeError):
        raise FinanceDataError("The exchange-rate provider is temporarily unavailable.") from None
    with _FX_LOCK:
        _FX_CACHE[key] = (now, result)
    return dict(result)

def convert_currency(amount, base, quote_currency):
    amount_value = _amount(amount)
    info = get_reference_rate(base, quote_currency)
    converted = (amount_value * info["rate"]).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {"amount": str(amount_value), "base": info["base"], "quote": info["quote"],
            "rate": str(info["rate"]), "converted_amount": str(converted),
            "rate_date": info["date"], "source": info["source"], "is_executable_quote": False,
            "disclaimer": "Indicative reference-rate calculation only. Your bank, card network or provider may apply a different rate and fees. No funds are moved."}

def market_data_status():
    provider = os.environ.get("GREENCO_MARKET_DATA_PROVIDER", "").strip().lower()
    reviewed = os.environ.get("GREENCO_MARKET_DATA_LICENSE_REVIEWED", "").strip().lower() == "true"
    return {"status": "configured_pending_runtime_validation" if provider and reviewed else "not_configured",
            "provider": provider or None, "live_quotes": False, "streaming": False,
            "commercial_display_approved": False,
            "message": "No market feed is active. Commercial data licensing, provider approval and runtime verification are required before customer-facing quotes or streaming can be enabled."}
