"""
bot/validators.py
─────────────────
Input validation for CLI arguments before any API call is made.
All validators raise argparse.ArgumentTypeError on bad input so
argparse prints a clean usage message.
"""

import argparse
from decimal import Decimal, InvalidOperation


VALID_SIDES        = {"BUY", "SELL"}
VALID_ORDER_TYPES  = {"MARKET", "LIMIT", "STOP_MARKET"}


def validate_symbol(value: str) -> str:
    """Symbol must be a non-empty uppercase alphanumeric string."""
    v = value.strip().upper()
    if not v:
        raise argparse.ArgumentTypeError("Symbol cannot be empty.")
    if not v.isalnum():
        raise argparse.ArgumentTypeError(
            f"Symbol '{v}' must be alphanumeric (e.g. BTCUSDT)."
        )
    return v


def validate_side(value: str) -> str:
    """Side must be BUY or SELL (case-insensitive)."""
    v = value.strip().upper()
    if v not in VALID_SIDES:
        raise argparse.ArgumentTypeError(
            f"Side must be one of {sorted(VALID_SIDES)}, got '{value}'."
        )
    return v


def validate_order_type(value: str) -> str:
    """Order type must be MARKET, LIMIT, or STOP_MARKET."""
    v = value.strip().upper()
    if v not in VALID_ORDER_TYPES:
        raise argparse.ArgumentTypeError(
            f"Order type must be one of {sorted(VALID_ORDER_TYPES)}, got '{value}'."
        )
    return v


def validate_quantity(value: str) -> str:
    """Quantity must be a positive decimal number."""
    try:
        qty = Decimal(value)
    except InvalidOperation:
        raise argparse.ArgumentTypeError(
            f"Quantity '{value}' is not a valid number."
        )
    if qty <= 0:
        raise argparse.ArgumentTypeError(
            f"Quantity must be greater than zero, got '{value}'."
        )
    return str(qty)


def validate_price(value: str) -> str:
    """Price must be a positive decimal number."""
    try:
        price = Decimal(value)
    except InvalidOperation:
        raise argparse.ArgumentTypeError(
            f"Price '{value}' is not a valid number."
        )
    if price <= 0:
        raise argparse.ArgumentTypeError(
            f"Price must be greater than zero, got '{value}'."
        )
    return str(price)


def cross_validate(args: argparse.Namespace) -> None:
    """
    Checks that require multiple fields together.
    Raises SystemExit with a message on failure.
    """
    if args.order_type == "LIMIT" and not args.price:
        raise SystemExit(
            "ERROR: --price is required for LIMIT orders.\n"
            "Example: --price 30000"
        )
    if args.order_type == "STOP_MARKET" and not args.stop_price:
        raise SystemExit(
            "ERROR: --stop-price is required for STOP_MARKET orders.\n"
            "Example: --stop-price 29000"
        )
