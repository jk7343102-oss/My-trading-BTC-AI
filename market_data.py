import ccxt
import pandas as pd

_exchange_cache = {}

def get_exchange(exchange_id):
    if exchange_id not in ("binance", "bybit", "okx"):
        raise ValueError("Unsupported exchange")
    if exchange_id not in _exchange_cache:
        cls = getattr(ccxt, exchange_id)
        _exchange_cache[exchange_id] = cls({"enableRateLimit": True, "timeout": 15000})
        _exchange_cache[exchange_id].load_markets()
    return _exchange_cache[exchange_id]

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
