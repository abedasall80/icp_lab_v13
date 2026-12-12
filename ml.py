"""Optional ML filter for research signals. Trained only on in-sample trades, judged only on holdout.

Model: logistic regression written in numpy (no extra packages). It decides whether to keep
an existing rule's signal. It never creates signals on its own.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import engine


def features(df: pd.DataFrame) -> pd.DataFrame:
    close = df["close"]
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rsi = 100 - 100 / (1 + gain / loss.replace(0, np.nan))
    ema26 = close.ewm(span=26, adjust=False).mean()
    X = pd.DataFrame({
        "ret1": close.pct_change(1),
        "ret5": close.pct_change(5),
        "ret20": close.pct_change(20),
        "atr_pct": engine.atr(df) / close,
        "rsi14": rsi / 100,
        "dist_ema26": close / ema26 - 1,
    }, index=df.index)
    return X.replace([np.inf, -np.inf], np.nan)


def _sigmoid(z):
    return 1 / (1 + np.exp(-np.clip(z, -30, 30)))


def fit_logistic(X: np.ndarray, y: np.ndarray, l2: float = 1.0, iters: int = 400, lr: float = 0.1):
    n, k = X.shape
    w, b = np.zeros(k), 0.0
    for _ in range(iters):
        p = _sigmoid(X @ w + b)
        w -= lr * (X.T @ (p - y) / n + l2 * w / n)
        b -= lr * np.mean(p - y)
    return w, b


def ml_filtered_signals(df: pd.DataFrame, sig: np.ndarray, atr_vals: np.ndarray,
                        split: int, threshold: float = 0.5):
    """Fit on in-sample trades, return filtered signals for the whole series.
    Returns (filtered_signals, model_info). Signals before the split are unchanged."""
    X = features(df)
    mu = X.iloc[:split].mean()
    sd = X.iloc[:split].std().replace(0, 1)
    Z = ((X - mu) / sd).fillna(0).to_numpy()

    train_trades = engine.simulate(df, sig, atr_vals, 0, split)
    pos = df.index.get_indexer([t.entry_time for t in train_trades]) - 1
    keep = pos >= 0
    pos = pos[keep]
    y = np.array([t.r > 0 for t in train_trades], dtype=float)[keep]
    if len(pos) < 30 or y.min() == y.max():
        return sig.copy(), {"trained": False, "train_samples": int(len(pos))}

    w, b = fit_logistic(Z[pos], y)
    prob = _sigmoid(Z @ w + b)
    filtered = sig.copy()
    for i in range(split, len(df)):
        if filtered[i] != 0 and prob[i] < threshold:
            filtered[i] = 0
    return filtered, {"trained": True, "train_samples": int(len(pos)),
                      "train_win_rate": float(y.mean())}
