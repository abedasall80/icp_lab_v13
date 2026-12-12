"""حسابات فلكية تقريبية بالمعادلات المنشورة (بدون مكتبات خارجية).
الدقة: الشمس والقمر بضع أعشار الدرجة، الكواكب بضع درجات. كافية كمتغير بحثي، لا كتنبؤ.
تُعاد كخطوط طول البروج (0 - 360 درجة) بالتوقيت UTC.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

J2000 = 2451545.0
# عناصر كبلر التقريبية (Standish): القيمة عند J2000 ومعدلها لكل قرن
ELEMENTS = {
    "Mercury": dict(a=(0.38709927, 0.00000037), e=(0.20563593, 0.00001906), I=(7.00497902, -0.00594749),
                    L=(252.25032350, 149472.67411175), w=(77.45779628, 0.16047689), N=(48.33076593, -0.12534081)),
    "Venus":   dict(a=(0.72333566, 0.00000390), e=(0.00677672, -0.00004107), I=(3.39467605, -0.00078890),
                    L=(181.97909950, 58517.81538729), w=(131.60246718, 0.00268329), N=(76.67984255, -0.27769418)),
    "Earth":   dict(a=(1.00000261, 0.00000562), e=(0.01671123, -0.00004392), I=(-0.00001531, -0.01294668),
                    L=(100.46457166, 35999.37244981), w=(102.93768193, 0.32327364), N=(0.0, 0.0)),
    "Mars":    dict(a=(1.52371034, 0.00001847), e=(0.09339410, 0.00007882), I=(1.84969142, -0.00813131),
                    L=(-4.55343205, 19140.30268499), w=(-23.94362959, 0.44441088), N=(49.55953891, -0.29257343)),
    "Jupiter": dict(a=(5.20288700, -0.00011607), e=(0.04838624, -0.00013253), I=(1.30439695, -0.00183714),
                    L=(34.39644051, 3034.74612775), w=(14.72847983, 0.21252668), N=(100.47390909, 0.20469106)),
    "Saturn":  dict(a=(9.53667594, -0.00125060), e=(0.05386179, -0.00050991), I=(2.48599187, 0.00193609),
                    L=(49.95424423, 1222.49362201), w=(92.59887831, -0.41897216), N=(113.66242448, -0.28867794)),
}
BODIES = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn"]


def _val(pair, T):
    return pair[0] + pair[1] * T


def _heliocentric(name, T):
    el = ELEMENTS[name]
    a = _val(el["a"], T); e = _val(el["e"], T); inc = np.radians(_val(el["I"], T))
    L = _val(el["L"], T); w = _val(el["w"], T); N = np.radians(_val(el["N"], T))
    M = np.radians((L - w) % 360.0)
    E = M + e * np.sin(M)
    for _ in range(12):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    xp = a * (np.cos(E) - e); yp = a * np.sqrt(1 - e * e) * np.sin(E)
    omega = np.radians(w - _val(el["N"], T))
    x = (np.cos(omega) * np.cos(N) - np.sin(omega) * np.sin(N) * np.cos(inc)) * xp \
        + (-np.sin(omega) * np.cos(N) - np.cos(omega) * np.sin(N) * np.cos(inc)) * yp
    y = (np.cos(omega) * np.sin(N) + np.sin(omega) * np.cos(N) * np.cos(inc)) * xp \
        + (-np.sin(omega) * np.sin(N) + np.cos(omega) * np.cos(N) * np.cos(inc)) * yp
    z = (np.sin(omega) * np.sin(inc)) * xp + (np.cos(omega) * np.sin(inc)) * yp
    return np.array([x, y, z])


def _sun_longitude(d):
    L = 280.460 + 0.9856474 * d
    g = np.radians(357.528 + 0.9856003 * d)
    return (L + 1.915 * np.sin(g) + 0.020 * np.sin(2 * g)) % 360.0


def _moon_longitude(d):
    L0 = 218.316 + 13.176396 * d
    M = np.radians(134.963 + 13.064993 * d)
    F = np.radians(93.272 + 13.229350 * d)
    lon = L0 + 6.289 * np.sin(M) + 1.274 * np.sin(2 * np.radians(L0 - 0) * 0 + 2 * (np.radians(L0) - F) - M) \
        + 0.658 * np.sin(2 * (np.radians(L0) - F)) + 0.214 * np.sin(2 * M)
    return lon % 360.0


def longitudes(ts: pd.DatetimeIndex) -> pd.DataFrame:
    """خطوط طول الأجرام (درجات) لكل توقيت UTC في المؤشر."""
    ts = pd.DatetimeIndex(ts)
    if ts.tz is None:
        ts = ts.tz_localize("UTC")
    secs = (ts - pd.Timestamp("1970-01-01", tz="UTC")).total_seconds()
    jd = np.asarray(secs, dtype=float) / 86400.0 + 2440587.5
    d = jd - J2000
    T = d / 36525.0
    out = {"Sun": [], "Moon": [], **{p: [] for p in BODIES[2:]}}
    for k in range(len(d)):
        Tk = T[k]; dk = d[k]
        out["Sun"].append(_sun_longitude(dk))
        out["Moon"].append(_moon_longitude(dk))
        earth = _heliocentric("Earth", Tk)
        for p in BODIES[2:]:
            v = _heliocentric(p, Tk) - earth
            out[p].append(np.degrees(np.arctan2(v[1], v[0])) % 360.0)
    return pd.DataFrame(out, index=ts)
