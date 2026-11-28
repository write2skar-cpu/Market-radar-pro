import streamlit as st
import pandas as pd

from market_data import (
    SYMBOLS,
    get_market_data,
    calculate_indicators,
    market_trend
)


TIMEFRAMES = {
    "5 Min": ("5d", "5m"),
    "15 Min": ("1mo", "15m"),
    "1 Hour": ("3mo", "1h"),
    "Daily": ("2y", "1d"),
    "Weekly": ("5y", "1wk")
}


def scan_timeframe(symbol, period, interval):

    df = get_market_data(
        symbol,
        period,
        interval
    )

    if df.empty:
        return {
            "Trend": "UNAVAILABLE",
            "RSI": None,
            "Close": None,
            "Support": None,
            "Resistance": None,
            "Supertrend": "N/A",
            "MACD": "N/A",
            "Latest Candle": None
        }

    df = calculate_indicators(df)

    latest = df.iloc[-1]

    trend = market_trend(df)

    direction = latest.get(
        "Supertrend_Direction",
        float("nan")
    )

    if direction == 1:
        supertrend = "BULLISH"
    elif direction == -1:
        supertrend = "BEARISH"
    else:
        supertrend = "N/A"

    if pd.isna(latest["MACD"]):
        macd = "N/A"
    elif latest["MACD"] > latest["MACD_Signal"]:
        macd = "BULLISH"
    elif latest["MACD"] < latest["MACD_Signal"]:
        macd = "BEARISH"
    else:
        macd = "NEUTRAL"

    return {
        "Trend": trend,
        "RSI": latest["RSI"],
        "Close": latest["Close"],
        "Support": latest["Support"],
        "Resistance": latest["Resistance"],
        "Supertrend": supertrend,
        "MACD": macd,
        "Latest Candle": str(df.index[-1])
    }


def trend_icon(trend):

    if trend == "BULLISH":
        return "🟢 Bullish"

    if trend == "BEARISH":
        return "🔴 Bearish"

    if trend == "MIXED / SIDEWAYS":
        return "🟡 Mixed"

    return "⚪ N/A"


def render_market_scanner():

    st.header("Multi-Timeframe Market Scanner")

    st.caption(
        "Market Radar Pro | Multi-Timeframe Intelligence"
    )

    st.info(
        "Compare technical indicator alignment "
        "across multiple instruments and timeframes."
    )

    instruments = st.multiselect(
        "Select Instruments",
        list(SYMBOLS.keys()),
        default=[
            "Nifty 50",
            "Bank Nifty",
            "Gold (International)"
        ],
        max_selections=5,
        key="scanner_instruments"
    )

    timeframes = st.multiselect(
        "Select Timeframes",
        list(TIMEFRAMES.keys()),
        default=[
            "5 Min",
            "15 Min",
            "1 Hour",
            "Daily",
            "Weekly"
        ],
        key="scanner_timeframes"
    )

    total = len(instruments) * len(timeframes)

    st.caption(
        f"Planned data requests: {total}"
    )

    if st.button(
        "Run Market Scanner",
        type="primary",
        key="run_market_scanner"
    ):

        if not instruments or not timeframes:
            st.warning(
                "Select at least one instrument "
                "and one timeframe."
            )
            return

        results = []
        details = []

        progress = st.progress(0)

        status = st.empty()

        completed = 0

        for instrument in instruments:

            row = {
                "Instrument": instrument
            }

            bullish = 0
            bearish = 0
            mixed = 0
            unavailable = 0

            for timeframe in timeframes:

                status.info(
                    f"Scanning {instrument} | "
                    f"{timeframe}"
                )

                period, interval = TIMEFRAMES[
                    timeframe
                ]

                try:

                    result = scan_timeframe(
                        SYMBOLS[instrument],
                        period,
                        interval
                    )

                except Exception:

                    result = {
                        "Trend": "UNAVAILABLE",
                        "RSI": None,
                        "Close": None,
                        "Support": None,
                        "Resistance": None,
                        "Supertrend": "N/A",
                        "MACD": "N/A",
                        "Latest Candle": None
                    }

                trend = result["Trend"]

                row[timeframe] = trend_icon(trend)

                if trend == "BULLISH":
                    bullish += 1

                elif trend == "BEARISH":
                    bearish += 1

                elif trend == "MIXED / SIDEWAYS":
                    mixed += 1

                else:
                    unavailable += 1

                details.append({
                    "Instrument": instrument,
                    "Timeframe": timeframe,
                    **result
                })

                completed += 1

                progress.progress(
                    completed / total
                )

            valid = bullish + bearish + mixed

            if valid > 0:

                score = round(
                    100 * (bullish - bearish) / valid
                )

            else:

                score = None

            row["Bullish"] = bullish
            row["Bearish"] = bearish
            row["Mixed"] = mixed
            row["Unavailable"] = unavailable
            row["Alignment Score"] = score

            row["Coverage"] = (
                f"{valid}/{len(timeframes)}"
            )

            if valid != len(timeframes):

                row["Overall Bias"] = (
                    "⚪ Incomplete Data"
                )

            elif score >= 80:

                row["Overall Bias"] = (
                    "🟢 Strong Bullish"
                )

            elif score >= 40:

                row["Overall Bias"] = (
                    "🟢 Bullish"
                )

            elif score <= -80:

                row["Overall Bias"] = (
                    "🔴 Strong Bearish"
                )

            elif score <= -40:

                row["Overall Bias"] = (
                    "🔴 Bearish"
                )

            else:

                row["Overall Bias"] = (
                    "🟡 Mixed"
                )

            results.append(row)

        progress.empty()

        status.success("Market scan completed")

        st.session_state["scanner_results"] = (
            pd.DataFrame(results)
        )

        st.session_state["scanner_details"] = (
            pd.DataFrame(details)
        )

        st.session_state["scanner_timestamp"] = (
            pd.Timestamp.now(tz="Asia/Kolkata")
            .strftime("%d-%m-%Y %H:%M:%S IST")
        )

    if "scanner_results" not in st.session_state:

        st.info(
            "Click Run Market Scanner to begin."
        )

        return

    results_df = st.session_state[
        "scanner_results"
    ]

    details_df = st.session_state[
        "scanner_details"
    ]

    st.caption(
        "Last scan: "
        + st.session_state["scanner_timestamp"]
    )

    st.caption(
        "Results reflect the selections used "
        "during the last completed scan."
    )

    st.subheader("Market Intelligence Matrix")

    st.dataframe(
        results_df,
        hide_index=True,
        use_container_width=True
    )

    st.subheader("Market Alignment Ranking")

    ranked = results_df.sort_values(
        "Alignment Score",
        ascending=False,
        na_position="last"
    )

    st.dataframe(
        ranked[
            [
                "Instrument",
                "Alignment Score",
                "Coverage",
                "Overall Bias"
            ]
        ],
        hide_index=True,
        use_container_width=True
    )

    chart_data = ranked.dropna(
        subset=["Alignment Score"]
    )

    if not chart_data.empty:

        st.bar_chart(
            chart_data.set_index(
                "Instrument"
            )["Alignment Score"]
        )

    st.subheader("Detailed Technical Analysis")

    st.dataframe(
        details_df,
        hide_index=True,
        use_container_width=True,
        column_config={
            "RSI": st.column_config.NumberColumn(
                format="%.2f"
            ),
            "Close": st.column_config.NumberColumn(
                format="%.2f"
            ),
            "Support": st.column_config.NumberColumn(
                format="%.2f"
            ),
            "Resistance": st.column_config.NumberColumn(
                format="%.2f"
            )
        }
    )

    st.download_button(
        "Download Scanner Summary",
        results_df.to_csv(index=False),
        "market_scanner_summary.csv",
        "text/csv"
    )

    st.download_button(
        "Download Detailed Analysis",
        details_df.to_csv(index=False),
        "market_scanner_details.csv",
        "text/csv"
    )

    st.warning(
        "Historical or delayed data only. "
        "Alignment scores measure indicator agreement, "
        "not the probability of a profitable trade. "
        "Latest candles may be incomplete. "
        "Research and paper trading only."
    )
