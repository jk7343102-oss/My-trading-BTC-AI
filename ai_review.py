import base64
import os
from openai import OpenAI

def review_chart(image_bytes, mime_type, symbol, timeframe):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY environment variable is not set.")
    model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
    encoded = base64.b64encode(image_bytes).decode("utf-8")
    data_url = f"data:{mime_type or 'image/png'};base64,{encoded}"
    prompt = f"""
Analyze this {symbol} {timeframe} crypto trading-chart screenshot in simple Hindi.
Explain visible trend, candle structure, support/resistance only if readable, and indicators only if visible.
Give bullish and bearish confirmation conditions. End with BUY / SELL / WAIT / NO TRADE as an educational assessment.
Do not invent prices, indicator values, volume, or levels. If labels are unclear, say so.
Never promise profit or certainty. Do not claim this screenshot is live market data.
"""
    client = OpenAI(api_key=api_key)
    result = client.responses.create(
        model=model,
        input=[{"role": "user", "content": [
            {"type": "input_text", "text": prompt},
            {"type": "input_image", "image_url": data_url, "detail": "high"}
        ]}]
    )
    return result.output_text
