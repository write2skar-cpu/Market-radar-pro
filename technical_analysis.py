import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from market_data import (
    SYMBOLS,
    get_market_data,
    calculate_indicators,
    market_trend
)


def render_technical_analysis():

    st.header("Technical Intelligence Terminal")

    st.info(
        "Historical or delayed market data. "
        "Verify current prices with your broker."
    )

    col1, col2, col3 = st.columns(3)

    instrument = col1.selectbox(
        "Select Instrument",
        list(SYMBOLS.keys())
    )

    mode = col2.selectbox(
        "Analysis Timeframe",
        [
            "5 Minutes",
            "15 Minutes",
            "1 Hour",
            "Daily",
            "Weekly"
        ],
        index=3
    )

    settings = {
        "5 Minutes": ("5d", "5m"),
        "15 Minutes": ("1mo", "15m"),
        "1 Hour": ("3mo", "1h"),
        "Daily": ("2y", "1d"),
        "Weekly": ("5y", "1wk")
    }

    period, interval = settings[mode]

    if col3.button("Refresh Market Data"):
        get_market_data.clear()
        st.rerun()

    with st.spinner("Fetching market data..."):
        df = get_market_data(
            SYMBOLS[instrument],
            period,
            interval
        )

    if df.empty:
        st.error(
            "Market data unavailable. "
            "Try another instrument or timeframe."
        )
        return

    df = calculate_indicators(df)
    latest = df.iloc[-1]
    trend = market_trend(df)

    st.caption(
        f"Source: Yahoo Finance | "
        f"Latest candle: {df.index[-1]} | "
        f"Timeframe: {mode}"
    )

    def fmt(value):
        if pd.isna(value):
            return "N/A"
        return f"{value:,.2f}"

    change = None

    if len(df) > 1:
        previous = df["Close"].iloc[-2]

        if previous != 0:
            change = (
                (latest["Close"] - previous)
                / previous * 100
            )

    a, b, c, d = st.columns(4)

    a.metric(
        "Latest Close",
        fmt(latest["Close"]),
        f"{change:+.2f}%" if change is not None else None
    )

    b.metric("RSI (14)", fmt(latest["RSI"]))
    c.metric("ATR (14)", fmt(latest["ATR"]))
    d.metric("Trend", trend)

    if trend == "BULLISH":
        st.success("Bullish indicator alignment")

    elif trend == "BEARISH":
        st.error("Bearish indicator alignment")

    else:
        st.warning(trend)

    overlays = st.multiselect(
        "Chart Indicators",
        [
            "EMA 9",
            "EMA 20",
            "EMA 50",
            "EMA 200",
            "Bollinger Bands",
            "Supertrend",
            "VWAP"
        ],
        default=[
            "EMA 20",
            "EMA 50",
            "Supertrend"
        ]
    )

    chart = make_subplots(
        rows=3,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.04,
        row_heights=[0.65, 0.17, 0.18],
        subplot_titles=[
            "Price Action",
            "RSI",
            "MACD"
        ]
    )

    chart.add_trace(
        go.Candlestick(
            x=df.index,
            open=df["Open"],
            high=df["High"],
            low=df["Low"],
            close=df["Close"],
            name=instrument,
            increasing_line_color="#22C55E",
            decreasing_line_color="#EF4444"
        ),
        row=1,
        col=1
    )

    colors = {
        9: "#38BDF8",
        20: "#FACC15",
        50: "#A78BFA",
        200: "#F97316"
    }

    for n in [9, 20, 50, 200]:
        if f"EMA {n}" in overlays:
            chart.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df[f"EMA_{n}"],
                    name=f"EMA {n}",
                    line=dict(
                        color=colors[n],
                        width=1.5
                    )
                ),
                row=1,
                col=1
            )

    # Supertrend

    if "Supertrend" in overlays:

        if {
            "Supertrend",
            "Supertrend_Direction"
        }.issubset(df.columns):

            for direction, color, label in [
                (1, "#22C55E", "Supertrend Bullish"),
                (-1, "#EF4444", "Supertrend Bearish")
            ]:

                chart.add_trace(
                    go.Scatter(
                        x=df.index,
                        y=df["Supertrend"].where(
                            df["Supertrend_Direction"]
                            == direction
                        ),
                        name=label,
                        line=dict(
                            color=color,
                            width=2
                        ),
                        connectgaps=False
                    ),
                    row=1,
                    col=1
                )

        else:
            st.info("Supertrend data unavailable.")

    # VWAP

    if "VWAP" in overlays:

        if (
            "VWAP" in df.columns
            and df["VWAP"].notna().any()
        ):

            chart.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df["VWAP"],
                    name="VWAP",
                    line=dict(
                        color="#F472B6",
                        width=2
                    ),
                    connectgaps=False
                ),
                row=1,
                col=1
            )

        else:
            st.info(
                "VWAP unavailable for this "
                "instrument or timeframe."
            )

    # Bollinger Bands

    if "Bollinger Bands" in overlays:

        for band in ["BB_Upper", "BB_Lower"]:

            chart.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df[band],
                    name=band,
                    line=dict(
                        color="#64748B",
                        dash="dot"
                    )
                ),
                row=1,
                col=1
            )

    # RSI Chart

    chart.add_trace(
        go.Scatter(
            x=df.index,
            y=df["RSI"],
            name="RSI",
            line=dict(color="#A78BFA")
        ),
        row=2,
        col=1
    )

    chart.add_hline(
        y=70,
        line_dash="dash",
        line_color="#EF4444",
        row=2,
        col=1
    )

    chart.add_hline(
        y=30,
        line_dash="dash",
        line_color="#22C55E",
        row=2,
        col=1
    )

    chart.update_yaxes(
        range=[0, 100],
        row=2,
        col=1
    )

    # MACD Chart

    chart.add_trace(
        go.Scatter(
            x=df.index,
            y=df["MACD"],
            name="MACD",
            line=dict(color="#38BDF8")
        ),
        row=3,
        col=1
    )

    chart.add_trace(
        go.Scatter(
            x=df.index,
            y=df["MACD_Signal"],
            name="Signal",
            line=dict(color="#F97316")
        ),
        row=3,
        col=1
    )

    chart.add_trace(
        go.Bar(
            x=df.index,
            y=df["MACD_Histogram"],
            name="Histogram",
            marker_color=[
                "#22C55E" if v >= 0 else "#EF4444"
                for v in df["MACD_Histogram"]
            ]
        ),
        row=3,
        col=1
    )

    chart.update_layout(
        template="plotly_dark",
        height=800,
        paper_bgcolor="#0B1220",
        plot_bgcolor="#142033",
        hovermode="x unified",
        margin=dict(
            l=10,
            r=10,
            t=40,
            b=10
        )
    )

    chart.update_xaxes(
        rangeslider_visible=False
    )

    st.plotly_chart(
        chart,
        use_container_width=True
    )

    # Technical Levels

    st.subheader("Technical Levels")

    x, y, z = st.columns(3)

    x.metric(
        "20-Bar Support",
        fmt(latest["Support"])
    )

    y.metric(
        "20-Bar Resistance",
        fmt(latest["Resistance"])
    )

    z.metric(
        "EMA 200",
        fmt(latest["EMA_200"])
    )

    # Advanced Indicator Status

    st.subheader("Advanced Indicator Status")

    p, q, r = st.columns(3)

    direction = latest.get(
        "Supertrend_Direction",
        float("nan")
    )

    if direction == 1:
        supertrend_status = "BULLISH"
    elif direction == -1:
        supertrend_status = "BEARISH"
    else:
        supertrend_status = "N/A"

    p.metric(
        "Supertrend Direction",
        supertrend_status
    )

    q.metric(
        "Supertrend Level",
        fmt(
            latest.get(
                "Supertrend",
                float("nan")
            )
        )
    )

    r.metric(
        "VWAP",
        fmt(
            latest.get(
                "VWAP",
                float("nan")
            )
        )
    )

    # Indicator Summary

    st.subheader("Indicator Summary")

    indicators = {
        "EMA 9": "EMA_9",
        "EMA 20": "EMA_20",
        "EMA 50": "EMA_50",
        "EMA 200": "EMA_200",
        "RSI": "RSI",
        "MACD": "MACD",
        "MACD Signal": "MACD_Signal",
        "ATR": "ATR",
        "Bollinger Upper": "BB_Upper",
        "Bollinger Lower": "BB_Lower",
        "Supertrend": "Supertrend",
        "VWAP": "VWAP",
        "Support": "Support",
        "Resistance": "Resistance"
    }

    summary = pd.DataFrame([
        {
            "Indicator": name,
            "Value": fmt(
                latest.get(
                    column,
                    float("nan")
                )
            )
        }
        for name, column in indicators.items()
    ])

    st.dataframe(
        summary,
        hide_index=True,
        use_container_width=True
    )

    with st.expander("Historical Market Data"):

        st.dataframe(
            df.tail(100).sort_index(
                ascending=False
            ),
            use_container_width=True
        )

    st.download_button(
        "Download Historical Data CSV",
        df.to_csv(),
        "market_analysis.csv",
        "text/csv"
    )

    st.warning(
        "Research and paper trading only. "
        "Data may be delayed or incomplete. "
        "The latest candle may still be forming. "
        "Trend classifications are not trade recommendations."
    )
