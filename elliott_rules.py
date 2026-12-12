"""Elliott wave-2 entry rule (research only, causal).

Causal ZigZag: a pivot is confirmed only when price has reversed by at least PCT percent.
Pattern (bull): Low A -> High B -> Low C with C above A (wave 2 does not break wave 1 start).
Trigger: a candle CLOSES above B after C was confirmed. Bear is the mirror image.
One signal per pattern. The pattern is cancelled if price closes beyond A before the trigger.
"""
from __future__ import annotations

import numpy as np


def causal_pivots(close: np.ndarray, pct: float):
    """Return list of pivots: dict(kind 'H'|'L', idx, price, confirm)."""
    pivots = []
    direction = 1                      # +1: tracking a rising leg, -1: falling leg
    ext_i, ext_p = 0, float(close[0])
    for i in range(1, len(close)):
        p = float(close[i])
        if direction == 1:
            if p > ext_p:
                ext_i, ext_p = i, p
            elif p <= ext_p * (1 - pct / 100):
                pivots.append({"kind": "H", "idx": ext_i, "price": ext_p, "confirm": i})
                direction, ext_i, ext_p = -1, i, p
        else:
            if p < ext_p:
                ext_i, ext_p = i, p
            elif p >= ext_p * (1 + pct / 100):
                pivots.append({"kind": "L", "idx": ext_i, "price": ext_p, "confirm": i})
                direction, ext_i, ext_p = 1, i, p
    return pivots


def elliott_wave2_signals(df, pct: float = 5.0) -> np.ndarray:
    """+1 / -1 at the bar where the wave-2 breakout candle closes. Uses only past bars."""
    close = df["close"].to_numpy()
    n = len(close)
    sig = np.zeros(n, dtype=int)
    pivots = causal_pivots(close, pct)
    used = set()
    # Walk forward bar by bar; a pattern is live from its C confirmation onward.
    for i in range(n):
        confirmed = [p for p in pivots if p["confirm"] <= i]
        if len(confirmed) < 3:
            continue
        a, b, c = confirmed[-3], confirmed[-2], confirmed[-1]
        key = (c["idx"], c["kind"])
        if key in used:
            continue
        if a["kind"] == "L" and b["kind"] == "H" and c["kind"] == "L" and c["price"] > a["price"]:
            if close[i] < a["price"]:              # wave 2 broke the wave-1 start: cancel
                used.add(key)
                continue
            if close[i] > b["price"]:              # breakout close above wave-1 top
                sig[i] = 1
                used.add(key)
        elif a["kind"] == "H" and b["kind"] == "L" and c["kind"] == "H" and c["price"] < a["price"]:
            if close[i] > a["price"]:
                used.add(key)
                continue
            if close[i] < b["price"]:
                sig[i] = -1
                used.add(key)
    return sig


def elliott_wave2_fib_signals(df, pct: float = 5.0, lo: float = 0.382, hi: float = 0.786) -> np.ndarray:
    """Wave-2 breakout, but only when the wave-2 retracement of wave 1 is a Fibonacci band.

    Bull: Low A -> High B -> Low C.
      - C above A (wave 2 does not break the wave-1 start)            [hard rule]
      - retracement (B-C)/(B-A) between lo and hi (38.2% to 78.6%)    [Fibonacci gate]
      - trigger: a candle CLOSES above B after C is confirmed.
    Bear is the mirror image. Causal: uses only confirmed pivots and closed candles.
    """
    close = df["close"].to_numpy()
    n = len(close)
    sig = np.zeros(n, dtype=int)
    pivots = causal_pivots(close, pct)
    used = set()
    for i in range(n):
        confirmed = [p for p in pivots if p["confirm"] <= i]
        if len(confirmed) < 3:
            continue
        a, b, c = confirmed[-3], confirmed[-2], confirmed[-1]
        key = (c["idx"], c["kind"])
        if key in used:
            continue
        wave1 = abs(b["price"] - a["price"])
        if wave1 <= 0:
            continue
        retr = abs(b["price"] - c["price"]) / wave1
        in_fib = lo <= retr <= hi
        if a["kind"] == "L" and b["kind"] == "H" and c["kind"] == "L" and c["price"] > a["price"]:
            if close[i] < a["price"]:
                used.add(key); continue
            if in_fib and close[i] > b["price"]:
                sig[i] = 1; used.add(key)
        elif a["kind"] == "H" and b["kind"] == "L" and c["kind"] == "H" and c["price"] < a["price"]:
            if close[i] > a["price"]:
                used.add(key); continue
            if in_fib and close[i] < b["price"]:
                sig[i] = -1; used.add(key)
    return sig
