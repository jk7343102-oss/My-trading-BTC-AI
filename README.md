b65a0093608e76e654b7d7d35c930fa92861cc3f# Crypto Trading AI

This Streamlit app provides public-market analysis, technical signals, risk sizing,
and manual spot buy/sell orders through CCXT.

## Start the app

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Configure live trading

Set exchange credentials as environment variables before starting the app:

```bash
export BINANCE_API_KEY="..."
export BINANCE_API_SECRET="..."
```

For Bybit or OKX, use `BYBIT_*` or `OKX_*` instead. `BINANCE_API_PASSWORD`,
`BYBIT_API_PASSWORD`, and `OKX_API_PASSWORD` are optional where required by the
exchange.

The app only places an order after **live trading** is enabled and the operator
types `PLACE LIVE ORDER`. Market and limit orders are supported for spot pairs.
Use exchange API keys that allow trading but, where possible, do not allow
withdrawals.

For test/sandbox credentials, set the matching sandbox variable to `true`, for
example:

```bash
export BINANCE_SANDBOX=true' 
```
