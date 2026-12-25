import ccxt
import pandas as pd
import os

_exchange_cache = {}

def get_exchange(exchange_id):
    if exchange_id not in ("binance", "bybit", "okx"):
        raise ValueError("Unsupported exchange")
    if exchange_id not in _exchange_cache:
        cls = getattr(ccxt, exchange_id)
        prefix = exchange_id.upper()
        config = {"enableRateLimit": True, "timeout": 15000}
        api_key = os.getenv(f"{prefix}_API_KEY")
        api_secret = os.getenv(f"{prefix}_API_SECRET")
        api_password = os.getenv(f"{prefix}_API_PASSWORD")
        if api_key or api_secret:
            if not api_key or not api_secret:
                raise ValueError(
                    f"Set both {prefix}_API_KEY and {prefix}_API_SECRET to place orders."
                )
            config.update({"apiKey": api_key, "secret": api_secret})
            if api_password:
                config["password"] = api_password
        exchange = cls(config)
        if os.getenv(f"{prefix}_SANDBOX", "").strip().lower() in ("1", "true", "yes"):
            if hasattr(exchange, "set_sandbox_mode"):
                exchange.set_sandbox_mode(True)
        exchange.load_markets()
        _exchange_cache[exchange_id] = exchange
    return _exchange_cache[exchange_id]

def has_trading_credentials(exchange_id):
    prefix = exchange_id.upper()
    return bool(os.getenv(f"{prefix}_API_KEY") and os.getenv(f"{prefix}_API_SECRET"))

def create_spot_order(exchange_id, symbol, side, order_type, amount, price=None):
    if side not in ("buy", "sell"):
        raise ValueError("Side must be buy or sell.")
    if order_type not in ("market", "limit"):
        raise ValueError("Order type must be market or limit.")
    amount = float(amount)
    if amount <= 0:
        raise ValueError("Order amount must be greater than zero.")

    ex = get_exchange(exchange_id)
    market = ex.market(symbol)
    if not market.get("spot"):
        raise ValueError("Only spot markets are supported.")
    if not ex.checkRequiredCredentials():
        raise ValueError("Exchange API credentials are missing.")

    amount = ex.amount_to_precision(symbol, amount)
    if float(amount) <= 0:
        raise ValueError("Order amount is too small for this market.")

    if order_type == "limit":
        if price is None:
            raise ValueError("A limit price is required.")
        price = ex.price_to_precision(symbol, float(price))
        if float(price) <= 0:
            raise ValueError("Limit price must be greater than zero.")
        return ex.create_order(symbol, "limit", side, amount, float(price))

    return ex.create_order(symbol, "market", side, amount)

def list_symbols(exchange_id):
    try:
        ex = get_exchange(exchange_id)
        return sorted(s for s, m in ex.markets.items()
                      if m.get("spot") and m.get("quote") == "USDT" and m.get("active", True))
    except Exception:
        return ["BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT", "XRP/USDT"]

def fetch_ticker(exchange_id, symbol):
    return get_exchange(exchange_id).fetch_ticker(symbol)

def fetch_ohlcv(exchange_id, symbol, timeframe, limit):
    rows = get_exchange(exchange_id).fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
    if not rows:
        raise RuntimeError("Exchange returned no candles.")
    df = pd.DataFrame(rows, columns=["timestamp", "open", "high", "low", "close", "volume"])
    df["time"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)
    return df 
