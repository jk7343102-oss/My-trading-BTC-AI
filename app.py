import os
import time
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from market_data import (
    fetch_ohlcv,
    fetch_ticker,
    list_symbols,
    has_trading_credentials,
    create_spot_order,
)
from indicators import add_indicators, build_analysis
from risk import calculate_position
from ai_review import review_chart

st.set_page_config(page_title="Crypto Trading AI PRO", page_icon="📈", layout="wide")
st.title("📈 Crypto Trading AI — PRO")
st.caption("Live public-market data • Technical indicators • Risk planning • Optional AI chart review")

with st.sidebar:
    st.header("Market settings")
    exchange_id = st.selectbox("Exchange", ["binance", "bybit", "okx"], index=0)
    symbols = list_symbols(exchange_id)
    preferred = "BTC/USDT" if "BTC/USDT" in symbols else (symbols[0] if symbols else "BTC/USDT")
    symbol = st.selectbox("Trading pair", symbols if symbols else [preferred], index=(symbols.index(preferred) if preferred in symbols else 0))
    timeframe = st.selectbox("Timeframe", ["1m", "3m", "5m", "15m", "30m", "1h", "4h", "1d"], index=2)
    candle_limit = st.slider("Candles to load", 100, 500, 250, 50)
    refresh = st.selectbox("Refresh interval", ["Off", "15 seconds", "30 seconds", "60 seconds"], index=2)
    st.divider()
    st.header("Risk settings")
    capital = st.number_input("Capital (quote currency)", min_value=0.0, value=1000.0, step=100.0)
    risk_pct = st.slider("Risk per trade (%)", 0.25, 3.0, 1.0, 0.25)
    fee_pct = st.number_input("Estimated round-trip fees (%)", min_value=0.0, value=0.20, step=0.05)
    st.caption("Use exchange fees that match your account. Slippage is not included.")
    st.divider()
    st.header("Live spot orders")
    live_trading = st.toggle("Enable live trading", value=False)
    if live_trading and not has_trading_credentials(exchange_id):
        prefix = exchange_id.upper()
        st.warning(
            f"Set {prefix}_API_KEY and {prefix}_API_SECRET in the server environment "
            "before placing an order."
        )

if refresh != "Off":
    seconds = int(refresh.split()[0])
    try:
        from streamlit_autorefresh import st_autorefresh
        st_autorefresh(interval=seconds * 1000, key="market_refresh")
    except ImportError:
        st.warning("For automatic refresh, install streamlit-autorefresh from requirements.txt.")

try:
    ticker = fetch_ticker(exchange_id, symbol)
    raw = fetch_ohlcv(exchange_id, symbol, timeframe, candle_limit)
    df = add_indicators(raw)
    analysis = build_analysis(df)
except Exception as e:
    st.error(f"Market data could not be loaded: {e}")
    st.info("Check your internet connection, exchange availability, and pair selection.")
    st.stop()

price = ticker.get("last")
change = ticker.get("percentage")
high = ticker.get("high")
low = ticker.get("low")
volume = ticker.get("baseVolume")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Last price", f"{price:,.6g}" if price is not None else "N/A")
c2.metric("24h change", f"{change:.2f}%" if change is not None else "N/A")
c3.metric("24h high", f"{high:,.6g}" if high is not None else "N/A")
c4.metric("24h low", f"{low:,.6g}" if low is not None else "N/A")

st.subheader("Market chart")
fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.04,
                    row_heights=[0.62, 0.19, 0.19],
                    subplot_titles=("Candles + EMA", "RSI (14)", "MACD"))
fig.add_trace(go.Candlestick(x=df["time"], open=df["open"], high=df["high"], low=df["low"],
                             close=df["close"], name="Price"), row=1, col=1)
for col, name in [("ema9", "EMA 9"), ("ema21", "EMA 21"), ("ema50", "EMA 50"), ("ema200", "EMA 200")]:
    if df[col].notna().any():
        fig.add_trace(go.Scatter(x=df["time"], y=df[col], name=name, mode="lines"), row=1, col=1)
fig.add_trace(go.Scatter(x=df["time"], y=df["rsi"], name="RSI"), row=2, col=1)
fig.add_hline(y=70, line_dash="dash", row=2, col=1)
fig.add_hline(y=30, line_dash="dash", row=2, col=1)
fig.add_trace(go.Scatter(x=df["time"], y=df["macd"], name="MACD"), row=3, col=1)
fig.add_trace(go.Scatter(x=df["time"], y=df["macd_signal"], name="Signal"), row=3, col=1)
fig.update_layout(height=850, xaxis_rangeslider_visible=False, legend_orientation="h")
st.plotly_chart(fig, use_container_width=True)

st.subheader("AI-assisted technical signal")
sig_col, why_col = st.columns([1, 2])
with sig_col:
    st.metric("Current setup", analysis["signal"])
    st.metric("Trend", analysis["trend"])
    st.metric("Signal score", f'{analysis["score"]}/5')
with why_col:
    for item in analysis["reasons"]:
        st.write("• " + item)
    st.caption("Rule-based indicator signal, not a guaranteed prediction. Confirm with the live order book/news and your own plan.")

st.subheader("Levels and risk plan")
last = float(df["close"].iloc[-1])
atr = float(df["atr"].iloc[-1]) if pd.notna(df["atr"].iloc[-1]) else 0
support = float(df["low"].tail(30).min())
resistance = float(df["high"].tail(30).max())
st.write(f"**Approx. recent support:** {support:.8g}  |  **Approx. recent resistance:** {resistance:.8g}")
st.caption("These are simple recent-window levels, not validated institutional support/resistance.")

if analysis["signal"] in ("POTENTIAL LONG", "POTENTIAL SHORT") and atr > 0:
    direction = "long" if analysis["signal"] == "POTENTIAL LONG" else "short"
    entry = last
    stop = entry - 1.5 * atr if direction == "long" else entry + 1.5 * atr
    target = entry + 2.0 * (entry - stop) if direction == "long" else entry - 2.0 * (stop - entry)
    plan = calculate_position(capital, risk_pct, entry, stop, fee_pct)
    p1, p2, p3 = st.columns(3)
    p1.metric("Illustrative entry", f"{entry:.8g}")
    p2.metric("Illustrative stop", f"{stop:.8g}")
    p3.metric("Illustrative target (2R)", f"{target:.8g}")
    st.write(f"Risk budget before fees: **{plan['risk_cash']:.2f}** (quote currency)")
    st.write(f"Illustrative position size: **{plan['quantity']:.8g}** units")
    st.write(f"Estimated notional: **{plan['notional']:.2f}** (quote currency)")
    st.caption("Position size is a mathematical estimate only; it excludes funding, slippage, minimum order size, leverage and liquidation risk. Fees are shown as an input but not deducted from sizing.")
else:
    st.info("No entry/stop/target plan generated because the signal is WAIT/unclear or ATR is unavailable.")

st.subheader("Live buy/sell order")
if live_trading:
    if not has_trading_credentials(exchange_id):
        st.error("Live trading is enabled, but exchange API credentials are not configured.")
    else:
        prefix = exchange_id.upper()
        sandbox_enabled = os.getenv(f"{prefix}_SANDBOX", "").strip().lower() in ("1", "true", "yes")
        if sandbox_enabled:
            st.warning("Sandbox mode is enabled for this exchange.")
        else:
            st.error("LIVE MODE: This exchange will receive real spot orders.")

        order_col1, order_col2, order_col3 = st.columns(3)
        with order_col1:
            order_side = st.selectbox("Order side", ["buy", "sell"])
        with order_col2:
            order_type = st.selectbox("Order type", ["market", "limit"])
        with order_col3:
            order_amount = st.number_input(
                "Base-currency amount",
                min_value=0.00000001,
                value=0.00000001,
                step=0.001,
                format="%.8f",
            )

        limit_price = None
        if order_type == "limit":
            limit_price = st.number_input(
                "Limit price (quote currency)",
                min_value=0.00000001,
                value=float(last),
                step=float(max(last * 0.001, 0.00000001)),
                format="%.8f",
            )

        confirmation = st.text_input(
            "Type PLACE LIVE ORDER to confirm",
            key="live_order_confirmation",
            placeholder="PLACE LIVE ORDER",
        )
        if st.button("Place live spot order", type="primary", use_container_width=True):
            if confirmation != "PLACE LIVE ORDER":
                st.error("Exact confirmation text is required.")
            else:
                try:
                    order = create_spot_order(
                        exchange_id,
                        symbol,
                        order_side,
                        order_type,
                        order_amount,
                        limit_price,
                    )
                    st.success(
                        f"Exchange accepted {order_side.upper()} {order_type} order "
                        f"for {order_amount:g} {symbol.split('/')[0]}."
                    )
                    st.json(order)
                except Exception as e:
                    st.error(f"Order failed: {e}")
else:
    st.caption("Live trading is off. No orders can be placed.")

with st.expander("Indicator values"):
    latest = df.iloc[-1]
    st.json({k: (None if pd.isna(latest[k]) else round(float(latest[k]), 8))
             for k in ["close", "ema9", "ema21", "ema50", "ema200", "rsi", "macd", "macd_signal", "atr"]})

st.divider()
st.subheader("Optional AI screenshot review")
st.write("Upload a chart screenshot if you want a separate visual review. The screenshot rkleview may disagree with live indicator calculations.")
image = st.file_uploader("Chart screenshot", type=["png", "jpg", "jpeg", "webp"])
if image and st.button("Review screenshot with AI"):
    try:
        report = review_chart(image.getvalue(), image.type, symbol, timeframe)
        st.markdown(report)
    except Exception as e:
        st.error(f"AI review failed: {e}")
        st.caption("Check OPENAI_API_KEY and OPENAI_MODEL. This feature needs API access and may incur API charges.")

st.caption("Data source: selected exchange public market endpoints via CCXT. Live order placement is manual and requires explicit confirmation.")
