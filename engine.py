"""ICP research engine.

Research only: this module never places orders. It fetches public OHLCV candles,
runs simple rule-based strategies with fees, checks them on a holdout period that
was not used for selection, and compares them with a random-signal null test.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
import requests

# Binance documents this host for public market-data-only REST requests.
# Keep the standard API host as a fallback.
BINANCE_KLINES_URLS = (
    "https://data-api.binance.vision/api/v3/klines",
    "https://api.binance.com/api/v3/klines",
)


def _request_klines(params: dict, timeout: int = 20) -> list:
    """Fetch one public kline page, trying Binance's market-data host first.

    The raised RuntimeError includes the HTTP status and a short response body
    so a deployment log can show whether the request was blocked or malformed.
    """
    errors = []
    headers = {
        "Accept": "application/json",
        "User-Agent": "ICP-Research-Lab/13",
    }
    for endpoint in BINANCE_KLINES_URLS:
        try:
            response = requests.get(
                endpoint, params=params, timeout=timeout, headers=headers
            )
            response.raise_for_status()
            rows = response.json()
            if not isinstance(rows, list):
                raise ValueError(
                    f"Unexpected Binance response from {endpoint}: "
                    f"{str(rows)[:300]}"
                )
            return rows
        except requests.HTTPError as exc:
            response = exc.response
            status = response.status_code if response is not None else "unknown"
            body = response.text[:300] if response is not None else str(exc)
            errors.append(f"{endpoint} -> HTTP {status}: {body}")
        except (requests.RequestException, ValueError) as exc:
            errors.append(f"{endpoint} -> {type(exc).__name__}: {exc}")

    raise RuntimeError(
        "Could not download Binance public candles. "
        "Tried the market-data endpoint and the standard endpoint. "
        + " | ".join(errors)
    )
MIN_TRADES = 100          # a rule needs this many holdout trades to be considered
HOLDOUT_FRACTION = 0.30   # last 30% of history is never used for selection
ALPHA = 0.05              # null-test significance level
FEE_BPS = 10              # per side, taker-style estimate
ATR_MULT = 2.0            # stop distance in ATR units
RR = 2.0                  # target distance in units of stop distance


# ---------- data ----------

def fetch_history(symbol: str = "ICPUSDT", interval: str = "4h", candles: int = 3000,
                  cap: int = 20000) -> pd.DataFrame:
    """Download public candles, paging backwards until Binance has no older data or cap is reached."""
    frames, end_time, total = [], None, 0
    limit_total = min(candles, cap)
    while total < limit_total:
        params = {"symbol": symbol, "interval": interval,
                  "limit": min(1000, limit_total - total)}
        if end_time is not None:
            params["endTime"] = end_time
        rows = _request_klines(params, timeout=20)
        if not rows:
            break
        frames.append(pd.DataFrame(rows).iloc[:, :6])
        end_time = int(rows[0][0]) - 1
        total += len(rows)
        if len(rows) < 2:
            break
    if not frames:
        raise RuntimeError("No candles returned")
    df = pd.concat(frames[::-1], ignore_index=True)
    df.columns = ["open_time", "open", "high", "low", "close", "volume"]
    df = df.astype({"open": float, "high": float, "low": float, "close": float, "volume": float})
    df.index = pd.to_datetime(df["open_time"].astype("int64"), unit="ms", utc=True)
    df = df.drop(columns="open_time")
    return df[~df.index.duplicated()].sort_index()


# ---------- indicators and strategies (use only data up to bar i) ----------

def atr(df: pd.DataFrame, n: int = 14) -> pd.Series:
    prev_close = df["close"].shift(1)
    tr = pd.concat([df["high"] - df["low"],
                    (df["high"] - prev_close).abs(),
                    (df["low"] - prev_close).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean()


def ema_cross(df: pd.DataFrame, fast: int = 12, slow: int = 26) -> np.ndarray:
    f = df["close"].ewm(span=fast, adjust=False).mean()
    s = df["close"].ewm(span=slow, adjust=False).mean()
    return np.sign(f - s).fillna(0).astype(int).to_numpy()


def donchian_breakout(df: pd.DataFrame, n: int = 20) -> np.ndarray:
    hi = df["high"].shift(1).rolling(n).max()
    lo = df["low"].shift(1).rolling(n).min()
    sig = np.where(df["close"] > hi, 1, np.where(df["close"] < lo, -1, 0))
    return sig.astype(int)


from elliott_rules import elliott_wave2_signals, elliott_wave2_fib_signals  # noqa: E402

STRATEGIES = {
    "ema_cross_12_26": ema_cross,
    "donchian_20": donchian_breakout,
    "elliott_wave2_5pct": elliott_wave2_signals,
    "elliott_wave2_fib": elliott_wave2_fib_signals,
}


# ---------- simulation ----------

@dataclass
class Trade:
    entry_time: pd.Timestamp
    exit_time: pd.Timestamp
    direction: int
    r: float  # net result in units of initial risk, after fees


def simulate(df: pd.DataFrame, signals: np.ndarray, atr_vals: np.ndarray,
             start: int, end: int, fee_bps: float = FEE_BPS,
             atr_mult: float = ATR_MULT, rr: float = RR) -> list[Trade]:
    """Enter at the next bar's open after a signal; one trade at a time.
    If stop and target are both inside one bar, the stop is assumed first (conservative)."""
    opens, highs = df["open"].to_numpy(), df["high"].to_numpy()
    lows, closes = df["low"].to_numpy(), df["close"].to_numpy()
    idx = df.index
    trades: list[Trade] = []
    i = start
    while i < end - 1:
        d = signals[i]
        if d == 0 or np.isnan(atr_vals[i]) or atr_vals[i] <= 0:
            i += 1
            continue
        entry = opens[i + 1]
        risk = atr_vals[i] * atr_mult
        stop = entry - d * risk
        target = entry + d * risk * rr
        exit_price, j = None, i + 1
        for j in range(i + 1, end):
            if d == 1:
                hit_stop, hit_tgt = lows[j] <= stop, highs[j] >= target
            else:
                hit_stop, hit_tgt = highs[j] >= stop, lows[j] <= target
            if hit_stop:
                exit_price = stop
                break
            if hit_tgt:
                exit_price = target
                break
        if exit_price is None:
            exit_price, j = closes[end - 1], end - 1
        gross_r = d * (exit_price - entry) / risk
        fee_r = 2 * fee_bps / 1e4 * entry / risk
        trades.append(Trade(idx[i + 1], idx[j], int(d), float(gross_r - fee_r)))
        i = j + 1
    return trades


def metrics(trades: list[Trade]) -> dict:
    rs = np.array([t.r for t in trades], dtype=float)
    n = len(rs)
    if n == 0:
        return {"trades": 0, "win_rate": np.nan, "expectancy_r": np.nan,
                "profit_factor": np.nan, "max_drawdown_r": np.nan}
    wins, losses = rs[rs > 0], rs[rs <= 0]
    pf = wins.sum() / abs(losses.sum()) if losses.sum() != 0 else np.inf
    equity = np.cumsum(rs)
    dd = np.max(np.maximum.accumulate(equity) - equity)
    return {"trades": n, "win_rate": float((rs > 0).mean()), "expectancy_r": float(rs.mean()),
            "profit_factor": float(pf), "max_drawdown_r": float(dd)}


def null_pvalue(df, atr_vals, observed_mean, n_trades, start, end,
                trials: int = 200, seed: int = 0) -> float:
    """Share of random-direction strategies (same number of trades) with expectancy >= observed."""
    rng = np.random.default_rng(seed)
    hits = 0
    p = min(1.0, n_trades / max(1, end - start))
    for _ in range(trials):
        fake = np.zeros(len(df), dtype=int)
        mask = rng.random(len(df)) < p
        fake[mask] = rng.choice([-1, 1], size=mask.sum())
        t = simulate(df, fake, atr_vals, start, end)
        if t and np.mean([x.r for x in t]) >= observed_mean:
            hits += 1
    return (hits + 1) / (trials + 1)


# ---------- protocol ----------

def run_research(df: pd.DataFrame) -> dict:
    """Select on the first 70%, judge only on the last 30%, then apply the gate."""
    atr_vals = atr(df).to_numpy()
    split = int(len(df) * (1 - HOLDOUT_FRACTION))
    rows = []
    for name, fn in STRATEGIES.items():
        sig = fn(df)
        in_sample = metrics(simulate(df, sig, atr_vals, 0, split))
        holdout_trades = simulate(df, sig, atr_vals, split, len(df))
        holdout = metrics(holdout_trades)
        p = (null_pvalue(df, atr_vals, holdout["expectancy_r"], holdout["trades"], split, len(df))
             if holdout["trades"] else 1.0)
        rows.append({"strategy": name,
                     "in_sample_expectancy_r": in_sample["expectancy_r"],
                     "in_sample_trades": in_sample["trades"],
                     "holdout_trades": holdout["trades"],
                     "holdout_win_rate": holdout["win_rate"],
                     "holdout_expectancy_r": holdout["expectancy_r"],
                     "holdout_profit_factor": holdout["profit_factor"],
                     "holdout_max_dd_r": holdout["max_drawdown_r"],
                     "null_p_value": p})
    # Selection uses in-sample data only, and only among the base rules.
    base = pd.DataFrame(rows)
    best = base.sort_values("in_sample_expectancy_r", ascending=False).iloc[0]

    # ML filter on the selected rule, trained in-sample, judged on holdout.
    from ml import ml_filtered_signals
    sig = STRATEGIES[best["strategy"]](df)
    filt, info = ml_filtered_signals(df, sig, atr_vals, split)
    ml_hold = metrics(simulate(df, filt, atr_vals, split, len(df)))
    ml_p = (null_pvalue(df, atr_vals, ml_hold["expectancy_r"], ml_hold["trades"], split, len(df))
            if ml_hold["trades"] else 1.0)
    rows.append({"strategy": best["strategy"] + " + ML filter",
                 "in_sample_expectancy_r": np.nan,
                 "in_sample_trades": info.get("train_samples", 0),
                 "holdout_trades": ml_hold["trades"],
                 "holdout_win_rate": ml_hold["win_rate"],
                 "holdout_expectancy_r": ml_hold["expectancy_r"],
                 "holdout_profit_factor": ml_hold["profit_factor"],
                 "holdout_max_dd_r": ml_hold["max_drawdown_r"],
                 "null_p_value": ml_p})
    table = pd.DataFrame(rows)

    passes_base = (best["holdout_trades"] >= MIN_TRADES
                   and best["holdout_expectancy_r"] > 0
                   and best["null_p_value"] < ALPHA)
    # The ML filter must beat the base rule on holdout expectancy to be used at all.
    use_ml = (info.get("trained", False) and ml_hold["trades"] >= MIN_TRADES
              and ml_hold["expectancy_r"] > best["holdout_expectancy_r"]
              and ml_p < ALPHA)
    table["gate"] = "SHADOW"
    table.loc[table["strategy"].eq(best["strategy"]) & passes_base & ~use_ml, "gate"] = "ACTIVE"
    table.loc[table["strategy"].eq(best["strategy"] + " + ML filter") & use_ml, "gate"] = "ACTIVE"
    passes = passes_base or use_ml
    return {"table": table, "selected": best["strategy"], "gate": "ACTIVE" if passes else "SHADOW",
            "reason": _reason(best, passes), "bars": len(df), "split_index": split,
            "ml": info}


def _reason(best: pd.Series, passes: bool) -> str:
    if passes:
        return "Selected rule passed every check on the holdout period."
    reasons = []
    if best["holdout_trades"] < MIN_TRADES:
        reasons.append(f"only {int(best['holdout_trades'])} holdout trades (need {MIN_TRADES})")
    if not best["holdout_expectancy_r"] > 0:
        reasons.append("holdout expectancy is not positive after fees")
    if not best["null_p_value"] < ALPHA:
        reasons.append(f"not better than random entries (p = {best['null_p_value']:.2f})")
    return "SHADOW: " + "; ".join(reasons) + ". No alerts or paper trades."
