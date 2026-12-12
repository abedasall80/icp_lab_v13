"""شارت شموع يابانية بـ SVG (بدون مكتبات خارجية). للبحث والعرض فقط."""
from __future__ import annotations

import numpy as np
import pandas as pd


def candles_svg(df: pd.DataFrame, bars: int = 120, markers: list[tuple[int, int]] | None = None,
                fib: bool = True, w: int = 980, h: int = 420) -> str:
    d = df.tail(bars).reset_index(drop=True)
    n = len(d)
    if n == 0:
        return "<p class='muted'>لا توجد بيانات كافية للرسم.</p>"
    pad_l, pad_r, pad_t, pad_b = 56, 16, 16, 28
    cw, ch = w - pad_l - pad_r, h - pad_t - pad_b
    lo, hi = float(d["low"].min()), float(d["high"].max())
    rng = (hi - lo) or 1.0
    y = lambda p: pad_t + (hi - p) / rng * ch
    x = lambda i: pad_l + (i + 0.5) * cw / n
    bw = max(2.0, cw / n * 0.6)
    out = [f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Japanese candlestick chart">',
           '<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1">'
           '<stop offset="0" stop-color="#2dd4bf" stop-opacity=".12"/><stop offset="1" stop-color="#0b1020" stop-opacity="0"/>'
           '</linearGradient></defs>']
    for k in range(5):
        p = lo + rng * k / 4
        out.append(f'<line x1="{pad_l}" x2="{w-pad_r}" y1="{y(p):.1f}" y2="{y(p):.1f}" stroke="#262b38"/>')
        out.append(f'<text x="{pad_l-6}" y="{y(p)+4:.1f}" text-anchor="end" fill="#9aa6c7" font-size="11">{p:.4f}</text>')
    if fib and n > 10:
        swing_hi, swing_lo = hi, lo
        for lvl, col in [(0.382, "#fbbf24"), (0.5, "#8b5cf6"), (0.618, "#fb7185")]:
            p = swing_hi - (swing_hi - swing_lo) * lvl
            out.append(f'<line x1="{pad_l}" x2="{w-pad_r}" y1="{y(p):.1f}" y2="{y(p):.1f}" stroke="{col}" stroke-dasharray="4 4" opacity=".7"/>')
            out.append(f'<text x="{w-pad_r-4}" y="{y(p)-3:.1f}" text-anchor="end" fill="{col}" font-size="10">Fib {lvl}</text>')
    for i, r in d.iterrows():
        up = r["close"] >= r["open"]
        col = "#34d399" if up else "#fb7185"
        cx = x(i)
        tag = (f'data-t="{i}" data-o="{r["open"]:.5f}" data-h="{r["high"]:.5f}" '
               f'data-l="{r["low"]:.5f}" data-c="{r["close"]:.5f}"')
        out.append(f'<g class="cndl" {tag}>')
        out.append(f'<line x1="{cx:.1f}" x2="{cx:.1f}" y1="{y(r["high"]):.1f}" y2="{y(r["low"]):.1f}" stroke="{col}"/>')
        top, bot = y(max(r["open"], r["close"])), y(min(r["open"], r["close"]))
        out.append(f'<rect x="{cx-bw/2:.1f}" y="{top:.1f}" width="{bw:.1f}" height="{max(1.0, bot-top):.1f}" fill="{col}"/>')
        out.append(f'<rect x="{cx-cw/n/2:.1f}" y="{pad_t}" width="{cw/n:.1f}" height="{ch}" fill="transparent"/></g>')
    for i, direction in (markers or []):
        if 0 <= i < n:
            cx, cy = x(i), y(float(d.loc[i, "close"]))
            col = "#34d399" if direction > 0 else "#fb7185"
            pts = f"{cx:.1f},{cy-10:.1f} {cx-6:.1f},{cy+2:.1f} {cx+6:.1f},{cy+2:.1f}" if direction > 0 \
                else f"{cx:.1f},{cy+10:.1f} {cx-6:.1f},{cy-2:.1f} {cx+6:.1f},{cy-2:.1f}"
            out.append(f'<polygon points="{pts}" fill="{col}"/>')
    out.append(f'<text id="tip" x="{pad_l+6}" y="{pad_t+14}" fill="#e8eaf0" font-size="12"></text>')
    out.append(f'<text x="{pad_l}" y="{h-8}" fill="#9aa6c7" font-size="11">آخر {n} شمعة · أخضر = صعود، أحمر = هبوط</text>')
    out.append("</svg>")
    return "".join(out)
