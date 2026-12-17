import pandas as pd

def add_indicators(df):
    d = df.copy()
    close = d["close"]
    for n in (9, 21, 50, 200):
        d[f"ema{n}"] = close.ewm(span=n, adjust=False).mean()
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
    rs = gain / loss.replace(0, float("nan"))
    d["rsi"] = 100 - (100 / (1 + rs))
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    d["macd"] = ema12 - ema26
    d["macd_signal"] = d["macd"].ewm(span=9, adjust=False).mean()
    prev_close = close.shift(1)
    tr = pd.concat([(d["high"] - d["low"]), (d["high"] - prev_close).abs(),
                    (d["low"] - prev_close).abs()], axis=1).max(axis=1)
    d["atr"] = tr.ewm(alpha=1/14, adjust=False).mean()
    return d

def build_analysis(df):
    x = df.iloc[-1]
    prev = df.iloc[-2]
    score = 0
    reasons = []
    if x["ema9"] > x["ema21"] > x["ema50"]:
        score += 1
        reasons.append("EMA 9 > EMA 21 > EMA 50: short-term bullish alignment.")
    elif x["ema9"] < x["ema21"] < x["ema50"]:
        score -= 1
        reasons.append("EMA 9 < EMA 21 < EMA 50: short-term bearish alignment.")
    else:
        reasons.append("EMA alignment mixed; trend confirmation is weak.")
    if x["close"] > x["ema200"]:
        score += 1
        reasons.append("Price is above EMA 200.")
    elif x["close"] < x["ema200"]:
        score -= 1
        reasons.append("Price is below EMA 200.")
    if x["macd"] > x["macd_signal"] and prev["macd"] <= prev["macd_signal"]:
        score += 1
        reasons.append("MACD bullish crossover on latest candle.")
    elif x["macd"] < x["macd_signal"] and prev["macd"] >= prev["macd_signal"]:
        score -= 1
        reasons.append("MACD bearish crossover on latest candle.")
    elif x["macd"] > x["macd_signal"]:
        score += 1
        reasons.append("MACD is above its signal line.")
    elif x["macd"] < x["macd_signal"]:
        score -= 1
        reasons.append("MACD is below its signal line.")
    if 50 <= x["rsi"] <= 68:
        score += 1
        reasons.append(f"RSI is {x['rsi']:.1f}: positive momentum without being extremely overbought.")
    elif 32 <= x["rsi"] < 50:
        score -= 1
        reasons.append(f"RSI is {x['rsi']:.1f}: momentum is on the weaker side.")
    elif x["rsi"] > 70:
        reasons.append(f"RSI is {x['rsi']:.1f}: overbought zone; chasing may be risky.")
    elif x["rsi"] < 30:
        reasons.append(f"RSI is {x['rsi']:.1f}: oversold zone; reversal is not confirmed.")
    trend = "Bullish" if score >= 2 else ("Bearish" if score <= -2 else "Sideways / mixed")
    signal = "POTENTIAL LONG" if score >= 3 else ("POTENTIAL SHORT" if score <= -3 else "WAIT")
    return {"score": score, "trend": trend, "signal": signal, "reasons": reasons}
