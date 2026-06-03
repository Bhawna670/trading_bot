"""
bot/client.py
─────────────
Low-level Binance Futures Testnet REST client.
Handles authentication (HMAC-SHA256), request signing,
timestamping, and error normalisation.

All public methods raise BinanceAPIError on non-2xx responses.
"""

import hashlib
import hmac
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

from bot.logging_config import get_logger

logger = get_logger(__name__)

BASE_URL = "https://testnet.binancefuture.com"


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, status_code: int, code: int, message: str) -> None:
        self.status_code = status_code
        self.code        = code
        self.message     = message
        super().__init__(f"[HTTP {status_code}] Binance error {code}: {message}")


class BinanceFuturesClient:
    """
    Thin wrapper around the Binance USDT-M Futures Testnet REST API.

    Parameters
    ----------
    api_key    : Testnet API key
    api_secret : Testnet API secret
    timeout    : HTTP request timeout in seconds (default 10)
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        timeout: int = 10,
    ) -> None:
        if not api_key or not api_secret:
            raise ValueError("Both api_key and api_secret must be non-empty strings.")

        self._api_key    = api_key
        self._api_secret = api_secret.encode()
        self._timeout    = timeout
        self._session    = requests.Session()
        self._session.headers.update({"X-MBX-APIKEY": self._api_key})

        logger.debug("BinanceFuturesClient initialised (base_url=%s)", BASE_URL)

    # ── Internal helpers ─────────────────────────────────────────────────────

    def _sign(self, params: Dict[str, Any]) -> str:
        """Return HMAC-SHA256 signature for the given parameter dict."""
        query = urlencode(params)
        return hmac.new(self._api_secret, query.encode(), hashlib.sha256).hexdigest()

    def _timestamp(self) -> int:
        return int(time.time() * 1000)

    def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = False,
    ) -> Any:
        """
        Execute an HTTP request.

        Parameters
        ----------
        method : HTTP verb ("GET", "POST", "DELETE", …)
        path   : API path, e.g. "/fapi/v1/order"
        params : Query / body parameters
        signed : If True, add timestamp + signature
        """
        params = params or {}

        if signed:
            params["timestamp"] = self._timestamp()
            params["signature"] = self._sign(params)

        url = BASE_URL + path

        logger.debug("→ %s %s  params=%s", method, url, {
            k: v for k, v in params.items() if k != "signature"
        })

        try:
            if method == "GET":
                response = self._session.get(url, params=params, timeout=self._timeout)
            elif method == "POST":
                response = self._session.post(url, params=params, timeout=self._timeout)
            elif method == "DELETE":
                response = self._session.delete(url, params=params, timeout=self._timeout)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error reaching %s: %s", url, exc)
            raise ConnectionError(
                f"Cannot reach Binance Testnet ({BASE_URL}). "
                "Check your internet connection."
            ) from exc
        except requests.exceptions.Timeout:
            logger.error("Request to %s timed out after %ss", url, self._timeout)
            raise TimeoutError(
                f"Request to {url} timed out after {self._timeout}s."
            )

        logger.debug("← HTTP %s  body=%s", response.status_code, response.text[:500])

        # Parse JSON (Binance always returns JSON)
        try:
            data = response.json()
        except Exception:
            response.raise_for_status()
            raise

        # Binance error format: {"code": -XXXX, "msg": "..."}
        if not response.ok:
            code    = data.get("code", response.status_code)
            message = data.get("msg", response.text)
            logger.error("Binance API error: HTTP %s  code=%s  msg=%s",
                         response.status_code, code, message)
            raise BinanceAPIError(response.status_code, code, message)

        return data

    # ── Public API methods ───────────────────────────────────────────────────

    def ping(self) -> bool:
        """Return True if the testnet is reachable."""
        try:
            self._request("GET", "/fapi/v1/ping")
            logger.info("Testnet ping successful.")
            return True
        except Exception as exc:
            logger.warning("Testnet ping failed: %s", exc)
            return False

    def get_exchange_info(self, symbol: str) -> Dict[str, Any]:
        """Fetch exchange info for a single symbol."""
        return self._request("GET", "/fapi/v1/exchangeInfo", {"symbol": symbol})

    def place_order(self, **kwargs: Any) -> Dict[str, Any]:
        """
        Place a new order.

        Common kwargs: symbol, side, type, quantity, price,
                       timeInForce, stopPrice, reduceOnly, newOrderRespType
        """
        logger.info(
            "Placing order: symbol=%s  side=%s  type=%s  qty=%s  price=%s",
            kwargs.get("symbol"),
            kwargs.get("side"),
            kwargs.get("type"),
            kwargs.get("quantity"),
            kwargs.get("price", "N/A"),
        )
        result = self._request("POST", "/fapi/v1/order", params=kwargs, signed=True)
        logger.info(
            "Order placed: orderId=%s  status=%s  executedQty=%s",
            result.get("orderId"),
            result.get("status"),
            result.get("executedQty"),
        )
        return result

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Cancel an open order by ID."""
        params = {"symbol": symbol, "orderId": order_id}
        logger.info("Cancelling order %s for %s", order_id, symbol)
        return self._request("DELETE", "/fapi/v1/order", params=params, signed=True)

    def get_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Query an order by ID."""
        params = {"symbol": symbol, "orderId": order_id}
        return self._request("GET", "/fapi/v1/order", params=params, signed=True)

    def get_open_orders(self, symbol: Optional[str] = None) -> Any:
        """Return all open orders, optionally filtered by symbol."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        return self._request("GET", "/fapi/v1/openOrders", params=params, signed=True)

    def get_account(self) -> Dict[str, Any]:
        """Return account/balance information."""
        return self._request("GET", "/fapi/v2/account", signed=True)
