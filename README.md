# ICP Research Lab

Research tool for ICP (and other Binance USDT pairs). It downloads public candles,
tests simple rules with fees, judges them only on a holdout period, and compares
them with random entries. It never places orders and never connects to an exchange account.

## What the gate means
- A rule becomes ACTIVE only if all three hold on the holdout period (last 30%):
  1. at least 100 trades,
  2. positive expectancy after fees,
  3. better than random entries (p < 0.05).
- Otherwise it stays SHADOW: no alerts and no paper trades.

## Candle data source
- Public spot candles are requested from Binance's market-data-only REST host (`data-api.binance.vision`), with `api.binance.com` as a fallback.
- These endpoints provide public market data and do not require an API key. See Binance's official Market Data Only documentation.

## Run locally
    pip install -r requirements.txt
    python cli.py --symbol ICPUSDT --interval 4h --candles 3000
    python -m pytest -q tests        # or run tests with any test runner
    streamlit run app.py

## Deploy as a Python app
- Streamlit Community Cloud: push this folder to a GitHub repo, then create an app
  that points to app.py.
- Your own server: any host with Python 3.10+ can run `streamlit run app.py`.
- Hostinger AI Builder cannot run this code (it supports JavaScript only).

## Limits (read before trusting any result)
- Results are historical. A positive backtest does not predict future returns.
- Fill assumptions are simple: entry at next open, fees per side, stop first when both hit in one bar.
- Slippage on small altcoins can be far larger than the fee estimate.
- With few candles, most rules will stay SHADOW. That is the intended behaviour.

## ML filter (ml.py)
- Logistic regression in numpy, trained only on in-sample trades of the selected rule.
- It can only remove signals from an existing rule; it never creates trades.
- It is used only if its holdout expectancy beats the base rule AND it passes the null test.
- With the default threshold of 0.5, a filter can keep very few trades. Check the trade count first.
