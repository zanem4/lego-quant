# composite candle generator

# imports
import pandas as pd
import numpy as np

def composite_candles(m1_bars: np.ndarray, timeframe_minutes: int) -> np.ndarray:

    # convert to pandas
    columns: list[str] = [
        "time", "open", "high", "low", "close", "volume",
        "bid_open", "bid_high", "bid_low", "bid_close",
        "ask_open", "ask_high", "ask_low", "ask_close", "spread_close"
    ]
    m1_df: pd.DataFrame = pd.DataFrame(m1_bars, columns=columns)
    m1_df["time"] = pd.to_datetime(m1_df["time"], unit="s") # unix seconds to datetime

    # align bins to first UTC hourly boundary; drop leading partial hour
    origin = m1_df["time"].dt.floor("h").iloc[0]
    m1_df = m1_df[m1_df["time"] >= origin]

    # group on timeframe; label=left => candle time is bin start (hour-aligned)
    htf_df: pd.DataFrame = m1_df.groupby(
        pd.Grouper(key="time", freq=f"{timeframe_minutes}min", origin=origin, label="left")
    ).agg({
        "open": "first",
        "high": "max",
        "low": "min",
        "close": "last",
        "volume": "sum",
        "bid_open": "first",
        "bid_high": "max",
        "bid_low": "min",
        "bid_close": "last",
        "ask_open": "first",
        "ask_high": "max",
        "ask_low": "min",
        "ask_close": "last",
        "spread_close": "mean"
    })

    # drop empty bins (weekends / session gaps), restore time as column
    htf_df = htf_df.dropna(subset=["open"]).reset_index()

    # match input: time back to unix seconds
    htf_df["time"] = (htf_df["time"].astype("int64") // 10**9).astype(np.float64)

    # convert to numpy
    return htf_df.to_numpy(dtype=np.float32)
