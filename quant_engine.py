from dataclasses import dataclass
from typing import List, Dict, Tuple
import math
import random


@dataclass
class Candle:
    open: float
    high: float
    low: float
    close: float


def ema_series(values: List[float], period: int) -> List[float]:
    if not values:
        return []
    k = 2.0 / (period + 1.0)
    out = [values[0]]
    for v in values[1:]:
        out.append(v * k + out[-1] * (1.0 - k))
    return out


def rsi_value(closes: List[float], period: int = 14) -> float:
    if len(closes) <= period:
        return 50.0
    gains = 0.0
    losses = 0.0
    for i in range(len(closes) - period, len(closes)):
        diff = closes[i] - closes[i - 1]
        if diff >= 0:
            gains += diff
        else:
            losses += abs(diff)
    avg_g = gains / period
    avg_l = losses / period
    if avg_l == 0:
        return 100.0
    rs = avg_g / avg_l
    return 100.0 - (100.0 / (1.0 + rs))


def macd_metrics(closes: List[float]) -> Dict[str, float]:
    e12 = ema_series(closes, 12)
    e26 = ema_series(closes, 26)
    macd_line = [a - b for a, b in zip(e12, e26)]
    signal_line = ema_series(macd_line, 9)
    hist = macd_line[-1] - signal_line[-1]
    prev_hist = macd_line[-2] - signal_line[-2] if len(macd_line) > 1 else 0.0
    return {
        "macd": macd_line[-1],
        "signal": signal_line[-1],
        "hist": hist,
        "hist_rising": 1.0 if hist > prev_hist else 0.0,
    }


def bollinger_metrics(closes: List[float], period: int = 20, mult: float = 2.0) -> Tuple[float, float, float]:
    window = closes[-period:] if len(closes) >= period else closes
    mean = sum(window) / len(window)
    var = sum((x - mean) ** 2 for x in window) / len(window)
    sd = math.sqrt(var)
    return mean + mult * sd, mean, mean - mult * sd


def atr_value(candles: List[Candle], period: int = 14) -> float:
    if len(candles) < 2:
        return 0.0004
    start = max(1, len(candles) - period)
    trs = []
    for i in range(start, len(candles)):
        c = candles[i]
        prev_c = candles[i - 1].close
        tr = max(c.high - c.low, abs(c.high - prev_c), abs(c.low - prev_c))
        trs.append(tr)
    return sum(trs) / len(trs)


def evaluate_80plus(candles: List[Candle], threshold: int = 80) -> Dict[str, object]:
    closes = [c.close for c in candles]
    last = closes[-1]

    e8 = ema_series(closes, 8)[-1]
    e21 = ema_series(closes, 21)[-1]
    e50 = ema_series(closes, 50)[-1]
    rsi = rsi_value(closes, 14)
    macd = macd_metrics(closes)
    _, bb_mid, bb_low = bollinger_metrics(closes, 20, 2.0)
    bb_up, _, _ = bollinger_metrics(closes, 20, 2.0)
    atr = atr_value(candles, 14)

    call_pts = 0
    put_pts = 0
    reasons = []

    if e8 > e21 and e21 >= e50:
        call_pts += 25
        reasons.append("EMA 8>21>50 Bullish")
    elif e8 < e21 and e21 <= e50:
        put_pts += 25
        reasons.append("EMA 8<21<50 Bearish")

    if 55.0 <= rsi <= 74.0:
        call_pts += 25
        reasons.append(f"RSI {rsi:.1f} Bullish")
    elif 26.0 <= rsi <= 45.0:
        put_pts += 25
        reasons.append(f"RSI {rsi:.1f} Bearish")

    if macd["hist"] > 0 and macd["hist_rising"] > 0:
        call_pts += 20
        reasons.append("MACD Expanding+")
    elif macd["hist"] < 0 and macd["hist_rising"] == 0:
        put_pts += 20
        reasons.append("MACD Expanding-")

    if bb_mid <= last < bb_up:
        call_pts += 15
        reasons.append("Above BB Mid")
    elif bb_low < last <= bb_mid:
        put_pts += 15
        reasons.append("Below BB Mid")

    last_c = candles[-1]
    body = abs(last_c.close - last_c.open)
    if body >= atr * 0.45:
        if last_c.close > last_c.open:
            call_pts += 15
            reasons.append("Strong Bull Candle")
        elif last_c.close < last_c.open:
            put_pts += 15
            reasons.append("Strong Bear Candle")

    score = max(call_pts, put_pts)
    signal = "FILTERED / WAIT"
    if call_pts >= threshold and call_pts > put_pts:
        signal = "STRONG CALL (UP)"
    elif put_pts >= threshold and put_pts > call_pts:
        signal = "STRONG PUT (DOWN)"

    return {
        "signal": signal,
        "score": score,
        "price": last,
        "rsi": round(rsi, 2),
        "reasons": reasons,
    }


def generate_sample_candles(base: float = 1.0845, step: float = 0.0004, count: int = 70) -> List[Candle]:
    p = base
    out: List[Candle] = []
    for i in range(count):
        o = p
        c = max(0.0001, o + math.sin(i * 0.25) * step * 1.4 + (random.random() - 0.48) * step * 2.0)
        h = max(o, c) + random.random() * step * 0.8
        l = min(o, c) - random.random() * step * 0.8
        out.append(Candle(o, h, l, c))
        p = c
    return out


if __name__ == "__main__":
    data = generate_sample_candles()
    result = evaluate_80plus(data, threshold=80)
    print("Signal:", result["signal"])
    print("Score:", f"{result['score']}%")
    print("Price:", result["price"], "| RSI:", result["rsi"])
    print("Confluence:", ", ".join(result["reasons"]) if result["reasons"] else "Below threshold")
  
