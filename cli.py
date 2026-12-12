"""Run the ICP research report from the command line and save it to reports/."""
from __future__ import annotations

import argparse
from pathlib import Path

import engine
import notify
import build_site
import learner
import elliott_rules


def main() -> None:
    ap = argparse.ArgumentParser(description="ICP research report (no orders are placed).")
    ap.add_argument("--symbol", default="ICPUSDT")
    ap.add_argument("--interval", default="4h")
    ap.add_argument("--candles", type=int, default=3000)
    ap.add_argument("--out", default="reports")
    args = ap.parse_args()

    df = engine.fetch_history(args.symbol, args.interval, args.candles)
    res = engine.run_research(df)
    span = f"{df.index[0]:%Y-%m-%d} to {df.index[-1]:%Y-%m-%d}"
    print(f"Candles: {len(df)} | span: {span} | source: Binance public")
    if len(df) < 500:
        print("WARNING: insufficient history (<500 candles). Rules are not judged.")
    learn = learner.learn_step(df, "donchian_20", engine.donchian_breakout,
                               Path(args.out) / "ml_state.json")
    print("Learner:", learn.get("reason", ""))

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stamp = df.index[-1].strftime("%Y%m%d_%H%M")
    path = out / f"{args.symbol}_{args.interval}_{stamp}.csv"
    res["table"].to_csv(path, index=False)
    from report_html import render_html
    html = render_html(res["table"], f"{args.symbol} {args.interval} research",
                       res["selected"], res["gate"], res["reason"],
                       df.index[-1].strftime("%Y-%m-%d %H:%M"))
    (out / "latest.html").write_text(html, encoding="utf-8")
    build_site.build(res["table"], res["selected"], res["gate"], res["reason"],
                     Path(out) / "ml_state.json", Path(out) / "site",
                     df.index[-1].strftime("%Y-%m-%d %H:%M"), candles=df)
    notify.send(notify.build_message(args.symbol, args.interval, res["selected"], res["gate"], res["table"]))

    print(f"Symbol {args.symbol} {args.interval}: {res['bars']} candles, "
          f"{df.index[0]:%Y-%m-%d} to {df.index[-1]:%Y-%m-%d}")
    print(res["table"].round(3).to_string(index=False))
    print(f"\nSelected: {res['selected']}  |  Gate: {res['gate']}")
    print(res["reason"])
    print(f"Saved: {path}")


if __name__ == "__main__":
    main()
