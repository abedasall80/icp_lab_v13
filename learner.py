"""تعلم مستمر لفلتر الإشارات (بحث فقط، بدون أوامر تداول).

كل تشغيل:
1) يحل الإشارات المعلقة التي اكتملت نتيجتها بالشموع الجديدة (بعد الرسوم).
2) يضيف إشارات جديدة كمعلقة مع لقطة الميزات في وقت الإشارة.
3) يدرّب الفلتر على النتائج المحسومة الأقدم فقط (70%).
4) يقيّمه على الأحدث (30%)، ويقبله فقط إن تفوق على القاعدة الأساسية بالتوقع.
الحالة محفوظة في reports/ml_state.json.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

import engine
import ml

MIN_RESOLVED = 60
MIN_FILTER_TRADES = 20


def _load(path: Path) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"pending": [], "resolved": [], "decisions": []}


def _save(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")


def learn_step(df, strategy_name: str, sig_fn, state_path: Path, use_astro: bool = False) -> dict:
    state = _load(state_path)
    idx = df.index
    atr = engine.atr(df).to_numpy()
    sig = sig_fn(df)
    feats = ml.features(df).fillna(0.0).to_numpy()
    if use_astro:
        import astro  # اختبار بحثي فقط: الميزات الفلكية معطّلة افتراضياً
        lon = astro.longitudes(df.index)
        rad = np.radians(lon.to_numpy())
        feats = np.hstack([feats, np.sin(rad), np.cos(rad)])
    key_of = lambda t: f"{strategy_name}|{t}"
    seen = {p["key"] for p in state["pending"]} | {r["key"] for r in state["resolved"]}

    # 1) resolve pending signals whose outcome is now complete
    still = []
    for p in state["pending"]:
        t0 = idx.get_indexer([p["time"]])
        if t0[0] < 0:
            still.append(p)
            continue
        s = int(t0[0])                    # signal bar (its close confirms the signal)
        only = np.zeros(len(df), dtype=int)
        only[s] = p["dir"]
        trades = engine.simulate(df, only, atr, s, len(df))  # enters at open of s+1
        if trades and trades[0].exit_time != idx[-1]:
            state["resolved"].append({"key": p["key"], "time": p["time"],
                                      "r": trades[0].r, "x": p["x"]})
        else:
            still.append(p)
    state["pending"] = still

    # 2) add new signals as pending (skip the last bar: its entry bar does not exist yet)
    for i in np.nonzero(sig[:-1])[0]:
        t = str(idx[i])
        k = key_of(t)
        if k in seen or np.isnan(atr[i]) or atr[i] <= 0:
            continue
        state["pending"].append({"key": k, "time": t, "dir": int(sig[i]),
                                 "x": feats[i].tolist()})
        seen.add(k)

    # 3-4) learn on oldest 70%, judge on newest 30%
    decision = {"strategy": strategy_name, "astro": bool(use_astro), "resolved": len(state["resolved"]),
                "pending": len(state["pending"]), "accepted": False, "reason": ""}
    res = sorted(state["resolved"], key=lambda r: r["time"])
    if len(res) < MIN_RESOLVED:
        decision["reason"] = f"عينة محسومة غير كافية ({len(res)} من {MIN_RESOLVED})"
    else:
        cut = int(len(res) * 0.7)
        tr, te = res[:cut], res[cut:]
        X = np.array([r["x"] for r in tr]); y = np.array([r["r"] > 0 for r in tr], float)
        mu, sd = X.mean(0), X.std(0) + 1e-9
        if y.min() == y.max():
            decision["reason"] = "التدريب بلا تنوع في النتائج"
        else:
            w, b = ml.fit_logistic((X - mu) / sd, y)
            Xt = (np.array([r["x"] for r in te]) - mu) / sd
            prob = ml._sigmoid(Xt @ w + b)
            r_te = np.array([r["r"] for r in te])
            base = float(r_te.mean())
            keep = prob >= 0.5
            filt = float(r_te[keep].mean()) if keep.sum() >= MIN_FILTER_TRADES else float("nan")
            decision.update(base_expectancy_r=base, filter_expectancy_r=filt,
                            filter_trades=int(keep.sum()), holdout=len(te))
            if keep.sum() >= MIN_FILTER_TRADES and filt > base:
                state["model"] = {"w": w.tolist(), "b": float(b), "mu": mu.tolist(), "sd": sd.tolist()}
                decision.update(accepted=True, reason="الفلتر تفوّق على القاعدة الأساسية خارج العينة")
            else:
                state.pop("model", None)
                decision["reason"] = "الفلتر لم يتفوق على القاعدة الأساسية، فيبقى معطّلاً"

    state["decisions"] = (state.get("decisions", []) + [decision])[-200:]
    _save(state_path, state)
    return decision
