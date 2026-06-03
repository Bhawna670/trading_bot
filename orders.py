"""
bot/orders.py
─────────────
High-level order placement logic.
Wraps client.py calls with business-rule validation and
formats responses into clean result dicts.
"""

from typing import Any, Dict, Optional

from bot.client import BinanceFuturesClient
from bot.logging_config import get_logger

logger = get_logger(__name__)


def _base_params(symbol: str, side: str, quantity: str) -> Dict[str, Any]:
    return {
        "symbol":           symbol,
        "side":             side,
        "quantity":         quantity,
        "newOrderRespType": "RESULT",   # get executedQty + avgPrice immediately
    }


def place_market_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: str,
) -> Dict[str, Any]:
    """
    Place a MARKET order.

    Returns a normalised result dict with keys:
        orderId, symbol, side, type, status,
        executedQty, avgPrice, error (on failure)
    """
    logger.info("MARKET order → %s %s qty=%s", side, symbol, quantity)

    params = _base_params(symbol, side, quantity)
    params["type"] = "MARKET"

    return client.place_order(**params)


def place_limit_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: str,
    price: str,
    time_in_force: str = "GTC",
) -> Dict[str, Any]:
    """
    Place a LIMIT order.

    Parameters
    ----------
    price         : Limit price as a string
    time_in_force : GTC (default) | IOC | FOK
    """
    logger.info(
        "LIMIT order → %s %s qty=%s price=%s TIF=%s",
        side, symbol, quantity, price, time_in_force,
    )

    params = _base_params(symbol, side, quantity)
    params.update({
        "type":        "LIMIT",
        "price":       price,
        "timeInForce": time_in_force,
    })

    return client.place_order(**params)


def place_stop_market_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: str,
    stop_price: str,
) -> Dict[str, Any]:
    """
    Place a STOP_MARKET order (bonus order type).

    Triggered when the mark price reaches stop_price.
    """
    logger.info(
        "STOP_MARKET order → %s %s qty=%s stopPrice=%s",
        side, symbol, quantity, stop_price,
    )

    params = _base_params(symbol, side, quantity)
    params.update({
        "type":      "STOP_MARKET",
        "stopPrice": stop_price,
    })

    return client.place_order(**params)


def format_order_result(response: Dict[str, Any]) -> str:
    """
    Return a human-readable summary of a Binance order response.
    Works for both MARKET (filled immediately) and LIMIT (new/partially filled).
    """
    lines = [
        "",
        "┌─────────────────────────────────────────┐",
        "│           ORDER CONFIRMATION             │",
        "└─────────────────────────────────────────┘",
        f"  Order ID    : {response.get('orderId', 'N/A')}",
        f"  Symbol      : {response.get('symbol', 'N/A')}",
        f"  Side        : {response.get('side', 'N/A')}",
        f"  Type        : {response.get('type', 'N/A')}",
        f"  Status      : {response.get('status', 'N/A')}",
        f"  Quantity    : {response.get('origQty', 'N/A')}",
        f"  Executed    : {response.get('executedQty', 'N/A')}",
        f"  Avg Price   : {response.get('avgPrice') or response.get('price', 'N/A')}",
    ]

    if response.get("type") == "LIMIT":
        lines.append(f"  Limit Price : {response.get('price', 'N/A')}")
    if response.get("stopPrice") and response.get("stopPrice") != "0":
        lines.append(f"  Stop Price  : {response.get('stopPrice')}")
    if response.get("timeInForce"):
        lines.append(f"  TimeInForce : {response.get('timeInForce')}")

    lines.append(f"  Client OID  : {response.get('clientOrderId', 'N/A')}")
    lines.append("")
    return "\n".join(lines)
