# Binance Futures Testnet Trading Bot

A clean, structured Python CLI trading bot for Binance USDT-M Futures Testnet.
Supports **MARKET**, **LIMIT**, and **STOP_MARKET** orders with full logging and error handling.

---

## Project structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Low-level REST client (auth, signing, requests)
│   ├── orders.py          # High-level order placement logic
│   ├── validators.py      # CLI input validation
│   └── logging_config.py  # Dual-sink logger (file + console)
├── logs/
│   └── trading_bot.log    # Auto-created on first run
├── cli.py                 # CLI entry point
├── requirements.txt
├── .env.example           # Credentials template
├── .gitignore
└── README.md
```

---

## Setup

### 1. Get Testnet credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Register / log in
3. Navigate to **API Management** → generate a new key pair
4. Copy your **API Key** and **Secret Key**

### 2. Clone / download and install

```bash
# Install dependencies
pip install -r requirements.txt
```

### 3. Configure credentials

```bash
cp .env.example .env
```

Edit `.env` and fill in your real testnet keys:

```dotenv
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

> ⚠️ **Never commit `.env` to Git.** It is already listed in `.gitignore`.

---

## How to run

### Place a MARKET order

```bash
# BUY 0.001 BTC at market price
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# SELL 0.01 ETH at market price
python cli.py place --symbol ETHUSDT --side SELL --type MARKET --quantity 0.01
```

### Place a LIMIT order

```bash
# SELL 0.001 BTC at $70,000 (GTC)
python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 70000

# BUY 0.01 ETH at $3,000 (IOC)
python cli.py place --symbol ETHUSDT --side BUY --type LIMIT --quantity 0.01 --price 3000 --tif IOC
```

### Place a STOP_MARKET order (bonus)

```bash
# Trigger a SELL if price drops to $65,000
python cli.py place --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 65000
```

### List open orders

```bash
python cli.py orders --symbol BTCUSDT   # filter by symbol
python cli.py orders                     # all open orders
```

### Check account balance

```bash
python cli.py balance
```

### Help

```bash
python cli.py --help
python cli.py place --help
```

---

## Example output

### MARKET order (filled immediately)

```
── Order Request ──────────────────────────────
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
───────────────────────────────────────────────

┌─────────────────────────────────────────┐
│           ORDER CONFIRMATION             │
└─────────────────────────────────────────┘
  Order ID    : 4751823901
  Symbol      : BTCUSDT
  Side        : BUY
  Type        : MARKET
  Status      : FILLED
  Quantity    : 0.001
  Executed    : 0.001
  Avg Price   : 67243.50

✅  Order placed successfully.
```

### LIMIT order (resting in order book)

```
┌─────────────────────────────────────────┐
│           ORDER CONFIRMATION             │
└─────────────────────────────────────────┘
  Order ID    : 4751829045
  Symbol      : BTCUSDT
  Side        : SELL
  Type        : LIMIT
  Status      : NEW
  Quantity    : 0.001
  Executed    : 0.000
  Avg Price   : 0
  Limit Price : 70000
  TimeInForce : GTC

✅  Order placed successfully.
```

---

## Logging

All activity is logged to `logs/trading_bot.log` automatically.

- **File**: `DEBUG` level — full request params, raw responses, errors
- **Console**: `INFO` level — key events only (no noise)
- Log file rotates at 5 MB, keeping 3 backups

---

## Assumptions

- All orders use `RESULT` response type for immediate `executedQty` / `avgPrice`
- Default `timeInForce` for LIMIT orders is `GTC` (Good Till Cancelled)
- No leverage or position mode changes are made — testnet defaults are used
- Credentials are loaded from `.env` in the working directory or from environment variables

---

## Error handling

| Scenario | Behaviour |
|---|---|
| Missing `--price` for LIMIT | Validation error before any API call |
| Missing `--stop-price` for STOP_MARKET | Validation error before any API call |
| Invalid symbol / side / type | `argparse` rejects with usage hint |
| Binance API error (e.g. bad key) | Clear message + logged |
| Network / timeout failure | Clear message + logged |
