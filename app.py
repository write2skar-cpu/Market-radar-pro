import streamlit as st
import pandas as pd
from datetime import datetime
from zoneinfo import ZoneInfo
import math

st.set_page_config(
    page_title="Market Radar Pro",
    page_icon="📊",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background-color: #0b1220;
    color: #e4edf8;
}
[data-testid="stMetric"] {
    background-color: #142033;
    border: 1px solid #26364c;
    padding: 18px;
    border-radius: 12px;
}
[data-testid="stMetricValue"] {
    color: #e4edf8;
}
[data-testid="stMetricLabel"] {
    color: #e4edf8;
}
</style>
""", unsafe_allow_html=True)

st.title("📊 Market Radar Pro | V2.0")
st.caption("Personal Trading Intelligence Dashboard")

st.warning(
    "DEMO — Simulated data only. "
    "Live market feeds are not connected."
)

st.caption(
    "IST: " +
    datetime.now(
        ZoneInfo("Asia/Kolkata")
    ).strftime("%d %b %Y %H:%M:%S")
)

data = [
    ("Nifty", 24500, 0.45, 62),
    ("Bank Nifty", 52500, 0.32, 48),
    ("Gold", 78000, 0.80, 70),
    ("Silver", 92000, 0.40, 35),
    ("Crude Oil", 6100, -0.90, -65),
    ("Natural Gas", 280, -0.50, -38),
    ("USD/INR", 84.50, 0.10, 18),
    ("EUR/USD", 1.08, -0.20, -25)
]

st.sidebar.title("Trading Control")

mode = st.sidebar.selectbox(
    "Trading Mode",
    ["Scalping", "Intraday", "Swing"],
    index=1
)

strategies = {
    "Scalping": "1-minute chart | 5-minute confirmation",
    "Intraday": "5-minute chart | 15-minute confirmation",
    "Swing": "Daily chart | Weekly confirmation"
}

st.sidebar.info(strategies[mode])
st.sidebar.warning("Demo Mode")

a, b, c, d, e = st.tabs([
    "Market Overview",
    "Global Radar",
    "Options Analysis",
    "Capital Protector",
    "Trading Journal"
])

with a:
    st.subheader("Market Overview")

    for i in range(0, len(data), 4):
        columns = st.columns(4)

        for col, item in zip(columns, data[i:i+4]):
            name, price, change, bias = item

            with col:
                st.metric(
                    name,
                    f"{price:,.4f}".rstrip("0").rstrip("."),
                    f"{change:+.2f}%"
                )

                st.progress(
                    (bias + 100) / 200,
                    text=f"Demo Bias: {bias:+d}/100"
                )

with b:
    st.subheader("Global & Pre-Market Radar")

    global_data = pd.DataFrame([
        ["GIFT Nifty", 0.45, "Opening Cue"],
        ["S&P 500", 0.65, "US Market"],
        ["Nasdaq", 1.25, "Technology"],
        ["Nikkei", 0.85, "Asian Market"],
        ["Hang Seng", -0.45, "Asian Market"],
        ["DXY", 0.20, "Dollar Index"],
        ["Brent", -0.90, "Energy"],
        ["India VIX", 2.10, "Volatility"],
        ["US 10Y Yield", 0.30, "Bond Market"]
    ], columns=[
        "Indicator",
        "Demo Change %",
        "Context"
    ])

    st.dataframe(
        global_data,
        hide_index=True,
        use_container_width=True
    )

    st.info(
        "FII/DII, live news and economic calendar "
        "are not connected."
    )

with c:
    st.subheader("Instrument & Options Analysis")

    instrument = st.selectbox(
        "Select Instrument",
        [item[0] for item in data]
    )

    price = next(
        item[1] for item in data
        if item[0] == instrument
    )

    levels = [
        ("Reference Price", price),
        ("Previous High", price * 1.008),
        ("Previous Low", price * 0.992),
        ("Pivot", price * 0.999),
        ("Support", price * 0.99),
        ("Resistance", price * 1.01)
    ]

    for i in range(0, 6, 3):
        for col, item in zip(
            st.columns(3), levels[i:i+3]
        ):
            col.metric(item[0], f"{item[1]:,.4f}")

    if instrument not in ["USD/INR", "EUR/USD"]:
        option_chain = pd.DataFrame({
            "Contract": [
                "ITM CE", "ATM CE", "OTM CE",
                "ITM PE", "ATM PE", "OTM PE"
            ],
            "Premium": [
                round(price * x, 4)
                for x in [0.009, 0.006, 0.003] * 2
            ],
            "Delta": [
                0.7, 0.5, 0.3,
                -0.7, -0.5, -0.3
            ],
            "IV %": [16, 15, 17, 16, 15, 18],
            "OI": [
                12000, 24000, 18000,
                14000, 26000, 21000
            ]
        })

        st.dataframe(
            option_chain,
            hide_index=True,
            use_container_width=True
        )
    else:
        st.info("Currency options are not simulated.")

    st.warning(
        "WAIT — Live confirmation unavailable. "
        "All levels and option prices are illustrative."
    )

with d:
    st.subheader("Capital Protector")

    with st.form("risk_calculator"):
        x, y = st.columns(2)

        capital = x.number_input(
            "Trading Capital (₹)",
            min_value=0.0,
            value=50000.0
        )

        risk_pct = y.number_input(
            "Risk Per Trade (%)",
            min_value=0.0,
            max_value=100.0,
            value=1.0
        )

        entry = x.number_input(
            "Entry Premium",
            min_value=0.0,
            value=150.0
        )

        stop = y.number_input(
            "Stop Loss",
            min_value=0.0,
            value=130.0
        )

        target = x.number_input(
            "Target",
            min_value=0.0,
            value=190.0
        )

        lot = y.number_input(
            "Verified Lot Size",
            min_value=0,
            value=0,
            step=1
        )

        cost = x.number_input(
            "Estimated Charges Per Lot",
            min_value=0.0,
            value=50.0
        )

        calculate = st.form_submit_button(
            "Calculate Position Size"
        )

    if calculate:
        if (
            capital > 0
            and risk_pct > 0
            and entry > stop
            and target > entry
            and lot > 0
        ):
            risk_budget = capital * risk_pct / 100
            risk_per_lot = (entry - stop) * lot + cost
            debit = entry * lot + cost
            reward = (target - entry) * lot - cost
            rr = reward / risk_per_lot

            lots = max(
                0,
                math.floor(
                    min(
                        risk_budget / risk_per_lot,
                        capital / debit
                    )
                )
            )

            p, q, r = st.columns(3)

            p.metric("Risk Budget", f"₹{risk_budget:,.2f}")
            q.metric("Reward / Risk", f"{rr:.2f}")
            r.metric("Maximum Lots", lots)

            st.write(
                f"Planned Risk Per Lot: ₹{risk_per_lot:,.2f}"
            )

            st.write(
                f"Full Premium Exposure: ₹{lots * debit:,.2f}"
            )

            if rr < 2 or lots == 0:
                st.error("NO TRADE — Risk filter failed")
            else:
                st.success(
                    "Risk filter passed — Paper analysis only"
                )
        else:
            st.error(
                "Enter valid values and verified lot size. "
                "Stop must be below entry and target above entry."
            )

    st.caption(
        "Long options only. Stop losses are not guaranteed. "
        "Full premium may be lost."
    )

with e:
    st.subheader("Paper Trading Journal")

    if "trades" not in st.session_state:
        st.session_state.trades = []

    with st.form("journal", clear_on_submit=True):
        setup = st.text_input("Instrument / Trade Setup")
        pnl = st.number_input("Net Profit / Loss (₹)")
        add = st.form_submit_button("Add Paper Trade")

    if add and setup.strip():
        st.session_state.trades.append({
            "Date": datetime.now(
                ZoneInfo("Asia/Kolkata")
            ).date().isoformat(),
            "Setup": setup.strip(),
            "Net P&L": pnl
        })

    df = pd.DataFrame(
        st.session_state.trades,
        columns=["Date", "Setup", "Net P&L"]
    )

    x, y = st.columns(2)

    x.metric("Total Paper Trades", len(df))
    y.metric("Net P&L", f"₹{df['Net P&L'].sum():,.2f}")

    st.dataframe(
        df,
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        "Export Journal CSV",
        df.to_csv(index=False),
        "trading_journal.csv",
        "text/csv"
    )

    if st.checkbox("Confirm Clear Journal"):
        if st.button("Clear Journal"):
            st.session_state.trades = []
            st.rerun()

    st.caption(
        "Journal is session-based. Export before closing."
    )

st.divider()

st.caption(
    "Market Radar Pro V2.0 | "
    "Personal Trading Intelligence Dashboard | "
    "Demo Edition"
)


# Market Radar Pro V3.0 Integration

st.divider()

st.header("Market Radar Pro V3.0")

enable_analysis = st.toggle(
    "Activate Technical Intelligence Terminal",
    value=False
)

if enable_analysis:
    from technical_analysis import render_technical_analysis
    render_technical_analysis()


# Multi-Timeframe Market Scanner Integration

st.divider()

st.header("Market Intelligence Scanner")

enable_scanner = st.toggle(
    "Activate Multi-Timeframe Market Scanner",
    value=False,
    key="enable_market_scanner"
)

if enable_scanner:
    from market_scanner import render_market_scanner
    render_market_scanner()
