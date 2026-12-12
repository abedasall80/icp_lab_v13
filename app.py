"""واجهة عربية احترافية لمختبر العسل الكمي V13 Fibonacci.
بحث تاريخي فقط: لا تنفذ أوامر تداول ولا ترسل تنبيهات تداول.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone

import pandas as pd
import streamlit as st

import engine
from chart import candles_svg


st.set_page_config(
    page_title="مختبر العسل الكمي | V13 Fibonacci",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# -----------------------------------------------------------------------------
# Theme: Arabic RTL dashboard. The Streamlit host toolbar is intentionally kept
# minimal; the hosting provider's Manage-app/logs drawer is separate from this UI.
# -----------------------------------------------------------------------------
CSS = r"""
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&display=swap');
:root {
  --bg: #080d18; --panel: #101a2b; --panel2: #142238; --line: rgba(165,185,220,.14);
  --text: #eef4ff; --muted: #91a2bd; --teal: #35d3c2; --blue: #63a5ff;
  --green: #31c48d; --red: #fb7185; --amber: #f6c453; --violet: #a78bfa;
}
html, body, [class*="css"], .stApp { font-family: 'IBM Plex Sans Arabic', Tahoma, Arial, sans-serif; }
.stApp {
  direction: rtl; color: var(--text);
  background:
    radial-gradient(ellipse at 85% -15%, rgba(48,120,190,.20), transparent 42%),
    radial-gradient(ellipse at 0% 35%, rgba(35,190,170,.10), transparent 38%),
    var(--bg);
}
[data-testid="stAppViewContainer"], [data-testid="stMainBlockContainer"] { direction: rtl; }
[data-testid="stMainBlockContainer"] { max-width: 1500px; padding: 1.15rem 2.1rem 3rem; }
[data-testid="stSidebar"] { display: none; }
[data-testid="stHeader"] { background: rgba(8,13,24,.85); }
#MainMenu, footer { visibility: hidden; }
[data-testid="stToolbar"] { right: auto; left: 1rem; }
[data-testid="stVerticalBlock"] { gap: .75rem; }
.stMarkdown, .stText, label, p, h1, h2, h3 { text-align: right; }

.brandbar {
  display:flex; align-items:center; justify-content:space-between; gap:16px;
  padding: 17px 22px; border:1px solid var(--line); border-radius:20px;
  background:linear-gradient(110deg, rgba(20,34,56,.98), rgba(15,26,44,.88));
  box-shadow:0 12px 34px rgba(0,0,0,.20); margin-bottom:18px;
}
.brand-left {display:flex; align-items:center; gap:13px;}
.brand-mark {width:48px;height:48px;border-radius:15px;display:grid;place-items:center;
  color:#06131d;font-size:25px;font-weight:800;background:linear-gradient(135deg,#4be0cb,#64a7ff);}
.brand-title {font-size:20px;font-weight:800;color:#f5f8ff;line-height:1.3;}
.brand-sub {font-size:12px;color:var(--muted);margin-top:4px;}
.brand-status {border:1px solid rgba(49,196,141,.35);background:rgba(49,196,141,.10);
  color:#75e0b5;border-radius:999px;padding:7px 13px;font-size:12px;font-weight:700;white-space:nowrap;}
.hero {padding:22px 24px;border:1px solid var(--line);border-radius:20px;
  background:linear-gradient(115deg,rgba(28,53,82,.93),rgba(19,37,58,.87));margin-bottom:17px;}
.hero-kicker {font-size:12px;color:#7fe3d6;font-weight:700;letter-spacing:.2px;margin-bottom:7px;}
.hero-title {font-size:27px;font-weight:800;color:#f5f8ff;line-height:1.45;margin:0 0 7px;}
.hero-copy {font-size:14px;color:#b2c1d8;line-height:1.9;margin:0;}
.hero-foot {display:flex;flex-wrap:wrap;gap:8px;margin-top:15px;}
.pill {font-size:11px;padding:5px 10px;border-radius:999px;background:rgba(255,255,255,.06);
  border:1px solid rgba(255,255,255,.10);color:#c8d5e8;}
.section-title {font-size:17px;font-weight:800;color:#f2f6ff;margin:14px 0 4px;}
.section-caption {font-size:12px;color:var(--muted);margin:0 0 8px;}
.panel {border:1px solid var(--line);border-radius:18px;background:rgba(16,26,43,.88);padding:17px 19px;}
.metric-card {height:100%;border:1px solid var(--line);border-radius:16px;
  background:linear-gradient(145deg,rgba(22,38,61,.98),rgba(15,26,43,.98));padding:15px 17px;}
.metric-label {font-size:12px;color:var(--muted);margin-bottom:7px;}
.metric-value {font-size:23px;font-weight:800;color:#f4f8ff;direction:ltr;text-align:right;}
.metric-note {font-size:11px;color:#8497b4;margin-top:5px;}
.status-good {color:#6ee7b7;background:rgba(49,196,141,.12);border:1px solid rgba(49,196,141,.32);}
.status-warn {color:#ffd978;background:rgba(246,196,83,.11);border:1px solid rgba(246,196,83,.32);}
.status-bad {color:#fda4af;background:rgba(251,113,133,.10);border:1px solid rgba(251,113,133,.3);}
.status-chip {display:inline-block;border-radius:999px;padding:6px 12px;font-size:12px;font-weight:800;}
.reason-box {border-radius:14px;padding:13px 15px;background:rgba(246,196,83,.08);
  border:1px solid rgba(246,196,83,.25);color:#f6dda0;font-size:13px;line-height:1.9;}
.good-box {border-radius:14px;padding:13px 15px;background:rgba(49,196,141,.08);
  border:1px solid rgba(49,196,141,.25);color:#a7f3d0;font-size:13px;line-height:1.9;}
.info-box {border-radius:14px;padding:13px 15px;background:rgba(99,165,255,.08);
  border:1px solid rgba(99,165,255,.22);color:#c6dcff;font-size:13px;line-height:1.9;}
.footnote {font-size:11px;color:#8495af;line-height:1.8;}
div[data-testid="stTextInput"] input, div[data-testid="stSelectbox"] div[role="combobox"] {
  direction:ltr;text-align:left;background:#0d1727;border-color:rgba(165,185,220,.20);border-radius:11px;color:#f0f5ff;
}
div[data-testid="stSlider"] {direction:rtl;}
div[data-testid="stSlider"] label, div[data-testid="stSelectbox"] label,
div[data-testid="stTextInput"] label {color:#bdcbe0;font-weight:700;font-size:13px;}
.stButton > button, .stDownloadButton > button {
  border:1px solid rgba(65,210,194,.42);border-radius:11px;min-height:43px;
  background:linear-gradient(100deg,#1f9d98,#327bd2);color:white;font-weight:800;
  transition:all .18s ease;width:100%;
}
.stButton > button:hover, .stDownloadButton > button:hover {border-color:#8cf3e6;color:white;transform:translateY(-1px);}
[data-testid="stDataFrame"] {direction:rtl;border:1px solid var(--line);border-radius:12px;overflow:hidden;}
[data-testid="stTabs"] button {font-family:inherit;font-weight:700;color:#aebed5;}
[data-testid="stTabs"] button[aria-selected="true"] {color:#61dfd0;}
hr {border-color:var(--line);}
@media(max-width:800px){
 [data-testid="stMainBlockContainer"]{padding: .7rem .8rem 2rem;}
 .brandbar{padding:13px 14px}.brand-title{font-size:16px}.brand-mark{width:40px;height:40px;}
 .hero{padding:17px}.hero-title{font-size:21px}.metric-value{font-size:19px;}
}
"""
st.markdown("<style>" + CSS + "</style>", unsafe_allow_html=True)


STRATEGY_AR = {
    "ema_cross_12_26": "تقاطع المتوسطات الأسية (12 / 26)",
    "donchian_20": "اختراق قناة دونشيان (20)",
    "elliott_wave2_5pct": "موجة إليوت الثانية – ارتداد 5%",
    "elliott_wave2_fib": "موجة إليوت الثانية – فيبوناتشي",
}


def strategy_label(value: object) -> str:
    raw = str(value)
    if raw.endswith(" + ML filter"):
        base = raw.replace(" + ML filter", "")
        return f"{STRATEGY_AR.get(base, base)} + مرشح تعلم آلي"
    return STRATEGY_AR.get(raw, raw)


def safe_reason(result: dict) -> tuple[str, bool]:
    """Build an Arabic explanation from the actual holdout metrics."""
    selected = result.get("selected", "—")
    table = result.get("table", pd.DataFrame())
    match = table[table["strategy"].astype(str).eq(str(selected))] if not table.empty else table
    row = match.iloc[0] if not match.empty else None
    if result.get("gate") == "ACTIVE":
        return ("اجتازت إحدى القواعد المختبرة شروط البوابة الإحصائية المحددة في هذا الاختبار. "
                "هذا لا يضمن الأداء المستقبلي ولا يحوّل النتيجة إلى توصية تداول."), True
    if row is None:
        return "لم تتوفر بيانات كافية لتفسير نتيجة الاختبار.", False

    reasons = []
    trades = int(row.get("holdout_trades", 0) or 0)
    expectancy = row.get("holdout_expectancy_r")
    p_value = row.get("null_p_value")
    if trades < getattr(engine, "MIN_TRADES", 100):
        reasons.append(f"عدد صفقات الاختبار خارج العينة {trades}، والحد الأدنى المطلوب {getattr(engine, 'MIN_TRADES', 100)}")
    if pd.isna(expectancy) or float(expectancy) <= 0:
        reasons.append("التوقع بعد الرسوم غير موجب")
    if pd.isna(p_value) or float(p_value) >= getattr(engine, "ALPHA", 0.05):
        p_text = "غير متاح" if pd.isna(p_value) else f"{float(p_value):.3f}"
        reasons.append(f"لم يثبت التفوق على الدخول العشوائي إحصائيًا (قيمة p = {p_text})")
    if not reasons:
        reasons.append("لم تستوفِ الاستراتيجية جميع شروط الاعتماد مجتمعة")
    return "؛ ".join(reasons) + ". لذلك تبقى الاستراتيجية في وضع المراقبة دون إشارات تداول.", False


def fmt_price(value: float) -> str:
    if value >= 1000:
        return f"{value:,.2f}"
    if value >= 1:
        return f"{value:,.4f}"
    return f"{value:.6f}".rstrip("0").rstrip(".")


def metric_card(label: str, value: str, note: str = "") -> str:
    return (
        '<div class="metric-card">'
        f'<div class="metric-label">{label}</div>'
        f'<div class="metric-value">{value}</div>'
        f'<div class="metric-note">{note}</div>'
        '</div>'
    )


# -----------------------------------------------------------------------------
# Header and introduction
# -----------------------------------------------------------------------------
st.markdown(
    """
    <div class="brandbar">
      <div class="brand-left">
        <div class="brand-mark">ع</div>
        <div>
          <div class="brand-title">مختبر أبو العسل للتحليل الكمي</div>
          <div class="brand-sub">منصة أبحاث الأسواق الرقمية · الإصدار 13 Fibonacci</div>
        </div>
      </div>
      <div class="brand-status">● وضع البحث الآمن · دون تنفيذ صفقات</div>
    </div>
    <div class="hero">
      <div class="hero-kicker">QUANTITATIVE RESEARCH WORKSPACE</div>
      <div class="hero-title">لوحة التحليل الكمي للأسواق الرقمية</div>
      <p class="hero-copy">حلّل بيانات الشموع اليابانية، واختبر استراتيجيات الاتجاه وموجات إليوت ومستويات فيبوناتشي،
      ثم قارن النتائج على عينة اختبار مستقلة قبل اعتماد أي فرضية.</p>
      <div class="hero-foot">
        <span class="pill">بيانات سوق عامة</span><span class="pill">اختبار تاريخي 70% / 30%</span>
        <span class="pill">احتساب رسوم تقديرية</span><span class="pill">لا توجد أوامر شراء أو بيع</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="section-title">إعداد جلسة التحليل</div>', unsafe_allow_html=True)
st.markdown('<div class="section-caption">اختر الأصل والإطار الزمني وحجم العينة، ثم ابدأ الاختبار.</div>', unsafe_allow_html=True)

c1, c2, c3, c4 = st.columns([1.45, 1.0, 1.25, 1.05])
with c1:
    symbol_input = st.text_input("رمز التداول", value="ICPUSDT", help="مثال: ICPUSDT أو BTCUSDT")
with c2:
    interval = st.selectbox("الإطار الزمني", ["1h", "4h", "12h", "1d"], index=1,
                            format_func=lambda x: {"1h": "ساعة واحدة", "4h": "4 ساعات", "12h": "12 ساعة", "1d": "يومي"}[x])
with c3:
    candles = st.slider("عدد الشموع التاريخية", min_value=1000, max_value=6000,
                        value=5500, step=500)
with c4:
    run = st.button("▶  ابدأ التحليل", type="primary", use_container_width=True)

symbol = symbol_input.strip().upper()
if run:
    if not re.fullmatch(r"[A-Z0-9]{5,20}", symbol):
        st.error("رمز التداول غير صحيح. استخدم أحرفًا وأرقامًا فقط، مثل ICPUSDT.")
    else:
        with st.spinner("جارٍ تحميل الشموع وتشغيل الاختبارات الإحصائية…"):
            try:
                market_df = engine.fetch_history(symbol, interval, candles)
                research = engine.run_research(market_df)
                st.session_state["icp_market_df"] = market_df
                st.session_state["icp_research"] = research
                st.session_state["icp_symbol"] = symbol
                st.session_state["icp_interval"] = interval
                st.session_state["icp_requested_candles"] = candles
                st.session_state["icp_generated_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            except Exception as exc:  # show a safe summary and expandable technical details
                st.error("تعذّر إكمال التحليل. لم يتم تنفيذ أي أمر تداول.")
                with st.expander("تفاصيل تقنية للمشكلة"):
                    st.code(str(exc))

st.markdown("<hr>", unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# Result dashboard
# -----------------------------------------------------------------------------
if "icp_research" not in st.session_state or "icp_market_df" not in st.session_state:
    st.markdown('<div class="section-title">مساحة العمل</div>', unsafe_allow_html=True)
    st.markdown(
        """
        <div class="panel">
          <div style="font-size:18px;font-weight:800;color:#edf5ff;margin-bottom:8px">ابدأ أول جلسة بحث</div>
          <div style="font-size:13px;line-height:2;color:#9fb0c9">
            لم يتم تشغيل تحليل في هذه الجلسة بعد. اختر إعدادات السوق أعلاه واضغط «ابدأ التحليل».
            بعد اكتمال الاختبار ستظهر بيانات السعر والرسم الشمعي ونتائج الاستراتيجيات ومبررات حالة الاعتماد هنا.
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown('<div class="section-title">منهجية المنصة</div>', unsafe_allow_html=True)
    m1, m2, m3 = st.columns(3)
    with m1:
        st.markdown('<div class="panel"><b>01 · جمع البيانات</b><p class="footnote">تحميل شموع OHLCV العامة من مصدر بيانات السوق، مع التحقق من سلامة السلسلة الزمنية.</p></div>', unsafe_allow_html=True)
    with m2:
        st.markdown('<div class="panel"><b>02 · اختبار الاستراتيجيات</b><p class="footnote">مقارنة EMA ودونشيان وموجة إليوت وإعداد فيبوناتشي مع احتساب رسوم تقديرية.</p></div>', unsafe_allow_html=True)
    with m3:
        st.markdown('<div class="panel"><b>03 · تحقق مستقل</b><p class="footnote">اختيار أولي على 70% من البيانات، ثم تقييم على آخر 30% لم تُستخدم في الاختيار.</p></div>', unsafe_allow_html=True)
else:
    df = st.session_state["icp_market_df"]
    res = st.session_state["icp_research"]
    active_symbol = st.session_state.get("icp_symbol", symbol)
    active_interval = st.session_state.get("icp_interval", interval)
    generated = st.session_state.get("icp_generated_utc", "—")

    latest = float(df["close"].iloc[-1])
    first = float(df["close"].iloc[0])
    sample_change = ((latest / first) - 1) * 100 if first else 0.0
    high_value = float(df["high"].max())
    low_value = float(df["low"].min())
    status_text, passed = safe_reason(res)
    gate = str(res.get("gate", "SHADOW"))
    badge_class = "status-good" if passed else "status-warn"
    badge_label = "اجتازت شروط الاختبار" if passed else "مراقبة فقط · SHADOW"

    st.markdown('<div class="section-title">ملخص السوق والاختبار</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="section-caption">{active_symbol} · آخر تحديث: {generated} · مصدر البيانات: Binance Public Market Data</div>', unsafe_allow_html=True)
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(metric_card("آخر سعر إغلاق · USDT", fmt_price(latest), f"{active_symbol} · إطار {active_interval}"), unsafe_allow_html=True)
    with k2:
        change_cls = "#31c48d" if sample_change >= 0 else "#fb7185"
        st.markdown(metric_card("التغير خلال العينة", f'<span style="color:{change_cls}">{sample_change:+.2f}%</span>', f"من {fmt_price(first)} إلى {fmt_price(latest)}"), unsafe_allow_html=True)
    with k3:
        st.markdown(metric_card("أعلى سعر في العينة", fmt_price(high_value), f"أدنى سعر: {fmt_price(low_value)} USDT"), unsafe_allow_html=True)
    with k4:
        st.markdown(metric_card("الشموع المحمّلة", f"{len(df):,}", f"المطلوب: {st.session_state.get('icp_requested_candles', len(df)):,}"), unsafe_allow_html=True)

    st.markdown('<div class="section-title">مخطط الشموع اليابانية</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-caption">آخر 120 شمعة مع مستويات فيبوناتشي استرشادية ضمن نطاق الرسم المعروض.</div>', unsafe_allow_html=True)
    with st.container(border=True):
        svg = candles_svg(df, bars=120, fib=True, w=1200, h=470)
        st.markdown(svg, unsafe_allow_html=True)

    st.markdown('<div class="section-title">نتيجة التقييم الكمي</div>', unsafe_allow_html=True)
    selected_ar = strategy_label(res.get("selected", "—"))
    col_gate, col_detail = st.columns([1, 2.4])
    with col_gate:
        st.markdown(
            f'<div class="panel"><div class="metric-label">حالة بوابة الاعتماد</div>'
            f'<div style="margin:12px 0"><span class="status-chip {badge_class}">{badge_label}</span></div>'
            f'<div class="metric-note">الاستراتيجية المختارة</div><div style="font-weight:800;color:#eef4ff;margin-top:5px">{selected_ar}</div></div>',
            unsafe_allow_html=True,
        )
    with col_detail:
        box_class = "good-box" if passed else "reason-box"
        st.markdown(f'<div class="{box_class}"><b>تفسير النتيجة</b><br>{status_text}</div>', unsafe_allow_html=True)

    st.markdown('<div class="section-title">مقارنة الاستراتيجيات</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-caption">المقاييس أدناه تخص عينة الاختبار المستقلة، وليست نتائج مستقبلية.</div>', unsafe_allow_html=True)
    table = res["table"].copy()
    rename = {
        "strategy": "الاستراتيجية",
        "in_sample_expectancy_r": "التوقع داخل العينة (R)",
        "in_sample_trades": "صفقات التدريب",
        "holdout_trades": "صفقات الاختبار",
        "holdout_win_rate": "نسبة النجاح",
        "holdout_expectancy_r": "التوقع بعد الرسوم (R)",
        "holdout_profit_factor": "معامل الربحية",
        "holdout_max_dd_r": "أقصى تراجع (R)",
        "null_p_value": "قيمة p",
        "gate": "حالة الاعتماد",
    }
    if "strategy" in table:
        table["strategy"] = table["strategy"].map(strategy_label)
    if "gate" in table:
        table["gate"] = table["gate"].map({"ACTIVE": "اجتازت الشروط", "SHADOW": "مراقبة فقط"}).fillna(table["gate"])
    if "holdout_win_rate" in table:
        table["holdout_win_rate"] = table["holdout_win_rate"].map(
            lambda x: "—" if pd.isna(x) else f"{float(x) * 100:.1f}%"
        )
    for col in ["in_sample_expectancy_r", "holdout_expectancy_r", "holdout_profit_factor",
                "holdout_max_dd_r", "null_p_value"]:
        if col in table:
            table[col] = table[col].map(lambda x: "—" if pd.isna(x) else f"{float(x):.4f}")
    for col in ["in_sample_trades", "holdout_trades"]:
        if col in table:
            table[col] = table[col].map(lambda x: "—" if pd.isna(x) else f"{int(x):,}")
    table = table.rename(columns=rename)
    st.dataframe(table, use_container_width=True, hide_index=True)

    csv_bytes = table.to_csv(index=False).encode("utf-8-sig")
    dl1, dl2 = st.columns([1, 3])
    with dl1:
        st.download_button(
            "⬇ تنزيل تقرير النتائج CSV",
            data=csv_bytes,
            file_name=f"{active_symbol}_{active_interval}_V13_Fib_report.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with dl2:
        st.markdown(f'<div class="footnote" style="padding:10px 4px">وقت إنشاء التقرير: {generated} · عدد الشموع الفعلي: {len(df):,}</div>', unsafe_allow_html=True)

    with st.expander("كيف تُقرأ نتيجة الاختبار؟", expanded=False):
        st.markdown(
            """
            - **70% من البيانات:** تُستخدم لاختيار الاستراتيجية الأفضل مبدئيًا.
            - **30% الأخيرة:** تُحجز للاختبار المستقل ولا تدخل في الاختيار الأولي.
            - **التوقع (R):** متوسط نتيجة الصفقة بوحدة المخاطرة بعد الرسوم التقديرية.
            - **معامل الربحية:** مجموع الأرباح مقسومًا على مجموع الخسائر.
            - **قيمة p:** مقارنة إحصائية مع إشارات عشوائية؛ انخفاضها وحده لا يضمن نجاحًا مستقبليًا.
            - لا تُفعّل القاعدة إلا إذا حققت شروط عدد الصفقات والتوقع وقيمة p المحددة في المحرك.
            """
        )

    st.markdown('<div class="info-box"><b>تنبيه المخاطر:</b> هذه المنصة لأغراض البحث والاختبار التاريخي فقط. لا تنفذ صفقات ولا تقدم ضمانًا للعائد. النتائج السابقة لا تتنبأ بالأداء المستقبلي، وقد تختلف البيانات والرسوم والتنفيذ الفعلي.</div>', unsafe_allow_html=True)

st.markdown(
    '<div style="text-align:center;color:#6f809a;font-size:11px;padding:26px 0 4px">'
    'مختبر أبو العسل للتحليل الكمي · V13 Fibonacci · بحث فقط دون تنفيذ أوامر'
    '</div>',
    unsafe_allow_html=True,
)
