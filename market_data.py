import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np

SYMBOLS = {
    "Nifty 50": "^NSEI",
    "Bank Nifty": "^NSEBANK",
    "Sensex": "^BSESN",
    "India VIX": "^INDIAVIX",
    "S&P 500": "^GSPC",
    "Nasdaq": "^IXIC",
    "Dow Jones": "^DJI",
    "Nikkei": "^N225",
    "Hang Seng": "^HSI",
    "Gold (International)": "GC=F",
    "Silver (International)": "SI=F",
    "Crude Oil (WTI)": "CL=F",
    "Natural Gas (US)": "NG=F",
    "Brent Crude": "BZ=F",
    "Dollar Index": "DX-Y.NYB",
    "USD/INR": "INR=X",
    "EUR/USD": "EURUSD=X"
}


@st.cache_data(ttl=300, show_spinner=False)
def get_market_data(symbol, period="1y", interval="1d"):
    try:
        df = yf.download(
            symbol,
            period=period,
            interval=interval,
            progress=False,
            auto_adjust=False,
            threads=False,
            timeout=15
        )

        if df.empty:
            return pd.DataFrame()

        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        df = df.dropna(
            subset=["Open", "High", "Low", "Close"]
        )

        df = df.sort_index()
        df = df.loc[~df.index.duplicated(keep="last")]

        return df

    except Exception:
        return pd.DataFrame()


def calculate_indicators(df):
    df = df.copy()

    if df.empty:
        return df

    close = df["Close"]

    # EMA
    for period in [9, 20, 50, 200]:
        df[f"EMA_{period}"] = close.ewm(
            span=period,
            adjust=False,
            min_periods=period
        ).mean()

    # RSI
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(
        alpha=1/14,
        adjust=False,
        min_periods=14
    ).mean()

    avg_loss = loss.ewm(
        alpha=1/14,
        adjust=False,
        min_periods=14
    ).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)

    df["RSI"] = 100 - (100 / (1 + rs))

    df.loc[
        (avg_loss == 0) & (avg_gain > 0),
        "RSI"
    ] = 100

    df.loc[
        (avg_loss == 0) & (avg_gain == 0),
        "RSI"
    ] = 50

    # MACD
    ema12 = close.ewm(
        span=12, adjust=False
    ).mean()

    ema26 = close.ewm(
        span=26, adjust=False
    ).mean()

    df["MACD"] = ema12 - ema26

    df["MACD_Signal"] = df["MACD"].ewm(
        span=9, adjust=False
    ).mean()

    df["MACD_Histogram"] = (
        df["MACD"] - df["MACD_Signal"]
    )

    # ATR
    previous_close = close.shift(1)

    true_range = pd.concat([
        df["High"] - df["Low"],
        (df["High"] - previous_close).abs(),
        (df["Low"] - previous_close).abs()
    ], axis=1).max(axis=1)

    df["ATR"] = true_range.ewm(
        alpha=1/14,
        adjust=False,
        min_periods=14
    ).mean()

    # Bollinger Bands
    df["BB_Middle"] = close.rolling(20).mean()

    std = close.rolling(20).std(ddof=0)

    df["BB_Upper"] = df["BB_Middle"] + 2 * std
    df["BB_Lower"] = df["BB_Middle"] - 2 * std

    # Support and Resistance
    df["Support"] = (
        df["Low"].shift(1).rolling(20).min()
    )

    df["Resistance"] = (
        df["High"].shift(1).rolling(20).max()
    )

    return calculate_advanced_indicators(df)


def calculate_advanced_indicators(df):
    df = df.copy()

    if df.empty:
        return df

    # Supertrend
    period = 10
    multiplier = 3.0

    previous_close = df["Close"].shift(1)

    tr = pd.concat([
        df["High"] - df["Low"],
        (df["High"] - previous_close).abs(),
        (df["Low"] - previous_close).abs()
    ], axis=1).max(axis=1)

    atr = tr.ewm(
        alpha=1/period,
        adjust=False,
        min_periods=period
    ).mean()

    hl2 = (df["High"] + df["Low"]) / 2

    upper = (
        hl2 + multiplier * atr
    ).to_numpy(copy=True)

    lower = (
        hl2 - multiplier * atr
    ).to_numpy(copy=True)

    close = df["Close"].to_numpy()

    trend = np.full(len(df), np.nan)
    supertrend = np.full(len(df), np.nan)

    for i in range(1, len(df)):

        if np.isnan(upper[i]):
            continue

        if np.isnan(trend[i - 1]):
            trend[i] = -1
            supertrend[i] = upper[i]
            continue

        if not (
            upper[i] < upper[i - 1]
            or close[i - 1] > upper[i - 1]
        ):
            upper[i] = upper[i - 1]

        if not (
            lower[i] > lower[i - 1]
            or close[i - 1] < lower[i - 1]
        ):
            lower[i] = lower[i - 1]

        if trend[i - 1] == -1:
            trend[i] = (
                1 if close[i] > upper[i] else -1
            )
        else:
            trend[i] = (
                -1 if close[i] < lower[i] else 1
            )

        supertrend[i] = (
            lower[i] if trend[i] == 1 else upper[i]
        )

    df["Supertrend"] = supertrend
    df["Supertrend_Direction"] = trend

    # Session VWAP
    df["VWAP"] = np.nan

    if (
        "Volume" in df.columns
        and isinstance(df.index, pd.DatetimeIndex)
        and len(df) > 1
    ):
        spacing = df.index.to_series().diff().median()

        if spacing < pd.Timedelta(days=1):

            typical_price = (
                df["High"]
                + df["Low"]
                + df["Close"]
            ) / 3

            volume = df["Volume"].clip(
                lower=0
            ).fillna(0)

            session = df.index.normalize()

            cumulative_pv = (
                typical_price * volume
            ).groupby(session).cumsum()

            cumulative_volume = (
                volume.groupby(session).cumsum()
            )

            df["VWAP"] = (
                cumulative_pv
                / cumulative_volume.replace(0, np.nan)
            )

    return df


def market_trend(df):
    if df.empty:
        return "DATA UNAVAILABLE"

    latest = df.iloc[-1]

    required = [
        "EMA_20",
        "EMA_50",
        "RSI",
        "MACD",
        "MACD_Signal"
    ]

    if latest[required].isna().any():
        return "INSUFFICIENT DATA"

    if (
        latest["Close"] > latest["EMA_20"]
        and latest["EMA_20"] > latest["EMA_50"]
        and latest["RSI"] > 50
        and latest["MACD"] > latest["MACD_Signal"]
    ):
        return "BULLISH"

    if (
        latest["Close"] < latest["EMA_20"]
        and latest["EMA_20"] < latest["EMA_50"]
        and latest["RSI"] < 50
        and latest["MACD"] < latest["MACD_Signal"]
    ):
        return "BEARISH"

    return "MIXED / SIDEWAYS"
