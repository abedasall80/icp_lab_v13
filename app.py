"""Streamlit front end for the ICP research engine. Read-only: no trading actions."""
import streamlit as st

import engine

st.set_page_config(page_title="ICP Research Lab V13 Fib", layout="wide")
st.title("ICP Research Lab V13 Fib")
st.caption("Research only. Paper analysis of historical candles. No orders are placed. "
           "Results are historical and do not predict future returns.")

with st.sidebar:
    symbol = st.text_input("Symbol", "ICPUSDT")
    interval = st.selectbox("Interval", ["1h", "4h", "12h", "1d"], index=1)
    candles = st.slider("Candles", 1000, 6000, 3000, step=500)
    run = st.button("Run research")

if run:
    with st.spinner("Downloading candles and running the protocol..."):
        try:
            df = engine.fetch_history(symbol, interval, candles)
            res = engine.run_research(df)
        except Exception as exc:
            st.error("تعذر جلب بيانات الشموع أو إكمال التحليل.")
            st.code(str(exc))
            st.stop()

    st.subheader(f"Selected: {res['selected']}  |  Gate: {res['gate']}")
    st.write(res["reason"])
    st.dataframe(res["table"].round(4), use_container_width=True)
    st.download_button("Download report (CSV)", res["table"].to_csv(index=False),
                       file_name=f"{symbol}_{interval}_report.csv")
else:
    st.info("Choose settings in the sidebar and press Run research.")
