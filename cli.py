"""
cli.py
──────
Command-line entry point for the Binance Futures Testnet trading bot.

Usage examples:
    python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
    python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 50000
    python cli.py place --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 29000
    python cli.py orders --symbol BTCUSDT
    python cli.py balance
"""

import argparse
import json
import os
import sys

from dotenv import load_dotenv

from bot.client import BinanceAPIError, BinanceFuturesClient
from bot.logging_config import get_logger
from bot.orders import (
    format_order_result,
    place_limit_order,
    place_market_order,
    place_stop_market_order,
)
from bot.validators import (
    cross_validate,
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_symbol,
)

logger = get_logger(__name__)


# ── Env / credentials ────────────────────────────────────────────────────────

def load_credentials() -> tuple[str, str]:
    """Load API key/secret from .env or environment variables."""
    load_dotenv()
    api_key    = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        sys.exit(
            "ERROR: BINANCE_API_KEY and BINANCE_API_SECRET must be set.\n"
            "Create a .env file in the project root:\n\n"
            "  BINANCE_API_KEY=your_key\n"
            "  BINANCE_API_SECRET=your_secret\n"
        )
    return api_key, api_secret


# ── Argument parser ──────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet trading bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Market BUY
  python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

  # Limit SELL
  python cli.py place --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3000

  # Stop-Market SELL (bonus)
  python cli.py place --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 29000

  # List open orders
  python cli.py orders --symbol BTCUSDT

  # Account balance
  python cli.py balance
        """,
    )

    sub = parser.add_subparsers(dest="command", required=True)

    # ── place ────────────────────────────────────────────────────────────────
    place = sub.add_parser("place", help="Place a new order")
    place.add_argument(
        "--symbol",     required=True,  type=validate_symbol,
        metavar="SYMBOL",   help="Trading pair, e.g. BTCUSDT"
    )
    place.add_argument(
        "--side",       required=True,  type=validate_side,
        choices=["BUY", "SELL"],        help="Order side"
    )
    place.add_argument(
        "--type",       required=True,  type=validate_order_type,
        dest="order_type",
        choices=["MARKET", "LIMIT", "STOP_MARKET"], help="Order type"
    )
    place.add_argument(
        "--quantity",   required=True,  type=validate_quantity,
        metavar="QTY",      help="Order quantity (base asset)"
    )
    place.add_argument(
        "--price",      default=None,   type=validate_price,
        metavar="PRICE",    help="Limit price (required for LIMIT orders)"
    )
    place.add_argument(
        "--stop-price", default=None,   type=validate_price,
        dest="stop_price",
        metavar="STOP",     help="Stop price (required for STOP_MARKET orders)"
    )
    place.add_argument(
        "--tif",        default="GTC",
        choices=["GTC", "IOC", "FOK"],
        help="Time-in-force for LIMIT orders (default: GTC)"
    )

    # ── orders ───────────────────────────────────────────────────────────────
    orders = sub.add_parser("orders", help="List open orders")
    orders.add_argument(
        "--symbol", default=None, type=validate_symbol,
        metavar="SYMBOL", help="Filter by symbol (optional)"
    )

    # ── balance ──────────────────────────────────────────────────────────────
    sub.add_parser("balance", help="Show account balances")

    return parser


# ── Command handlers ─────────────────────────────────────────────────────────

def cmd_place(args: argparse.Namespace, client: BinanceFuturesClient) -> int:
    cross_validate(args)

    # Print request summary
    print("\n── Order Request ──────────────────────────────")
    print(f"  Symbol     : {args.symbol}")
    print(f"  Side       : {args.side}")
    print(f"  Type       : {args.order_type}")
    print(f"  Quantity   : {args.quantity}")
    if args.price:
        print(f"  Price      : {args.price}")
    if args.stop_price:
        print(f"  Stop Price : {args.stop_price}")
    print("───────────────────────────────────────────────\n")

    logger.info(
        "CLI place: symbol=%s side=%s type=%s qty=%s price=%s stop=%s",
        args.symbol, args.side, args.order_type,
        args.quantity, args.price, args.stop_price,
    )

    try:
        if args.order_type == "MARKET":
            response = place_market_order(client, args.symbol, args.side, args.quantity)

        elif args.order_type == "LIMIT":
            response = place_limit_order(
                client, args.symbol, args.side, args.quantity,
                price=args.price, time_in_force=args.tif,
            )

        else:  # STOP_MARKET
            response = place_stop_market_order(
                client, args.symbol, args.side, args.quantity,
                stop_price=args.stop_price,
            )

        print(format_order_result(response))
        print("✅  Order placed successfully.")
        logger.info("Order success: %s", json.dumps(response))
        return 0

    except BinanceAPIError as exc:
        print(f"\n❌  Binance API error: {exc.message}  (code {exc.code})")
        logger.error("BinanceAPIError placing order: %s", exc)
        return 1

    except (ConnectionError, TimeoutError) as exc:
        print(f"\n❌  Network error: {exc}")
        logger.error("Network error placing order: %s", exc)
        return 1


def cmd_orders(args: argparse.Namespace, client: BinanceFuturesClient) -> int:
    try:
        open_orders = client.get_open_orders(symbol=args.symbol)
        if not open_orders:
            print("No open orders found.")
            return 0

        print(f"\n── Open Orders ({len(open_orders)}) ──────────────────────")
        for o in open_orders:
            print(
                f"  [{o['orderId']}]  {o['symbol']}  {o['side']}  {o['type']}"
                f"  qty={o['origQty']}  price={o.get('price', 'N/A')}"
                f"  status={o['status']}"
            )
        print()
        return 0

    except BinanceAPIError as exc:
        print(f"\n❌  {exc}")
        logger.error("Error fetching open orders: %s", exc)
        return 1


def cmd_balance(client: BinanceFuturesClient) -> int:
    try:
        account = client.get_account()
        assets  = [a for a in account.get("assets", []) if float(a["walletBalance"]) > 0]

        if not assets:
            print("No assets with positive balance found.")
            return 0

        print("\n── Account Balances ───────────────────────────")
        for a in assets:
            print(
                f"  {a['asset']:10s}  wallet={a['walletBalance']:>15s}"
                f"  available={a['availableBalance']:>15s}"
            )
        print()
        return 0

    except BinanceAPIError as exc:
        print(f"\n❌  {exc}")
        logger.error("Error fetching account: %s", exc)
        return 1


# ── Main ─────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = build_parser()
    args   = parser.parse_args()

    api_key, api_secret = load_credentials()

    client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret)

    # Quick connectivity check
    if not client.ping():
        print("⚠️  Warning: Binance Testnet ping failed. Proceeding anyway…")

    if args.command == "place":
        exit_code = cmd_place(args, client)
    elif args.command == "orders":
        exit_code = cmd_orders(args, client)
    elif args.command == "balance":
        exit_code = cmd_balance(client)
    else:
        parser.print_help()
        exit_code = 1

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
