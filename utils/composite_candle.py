# composite candle generator

# imports
import pandas as pd
import numpy as np

def composite_candles(m1_bars: np.ndarray, timeframe_minutes: int) -> np.ndarray:
    """Aggregate M1 bars into higher-timeframe OHLC candles.

    Candle timestamps are opening times (left-labeled, left-closed bins aligned to
    the Unix epoch in UTC). Aggregated OHLC values for a candle only become known
    at that candle's closing time (open + timeframe_minutes). Using the open
    timestamp as if the bar were complete introduces lookahead bias in backtests.
    """

    # convert to pandas
    columns: list[str] = [
        "time", "open", "high", "low", "close", "volume",
        "bid_open", "bid_high", "bid_low", "bid_close",
        "ask_open", "ask_high", "ask_low", "ask_close", "spread_close"
    ]
    m1_df: pd.DataFrame = pd.DataFrame(m1_bars, columns=columns)
    # interpret unix seconds as UTC; sort so grouping is chronological
    m1_df["time"] = pd.to_datetime(m1_df["time"], unit="s", utc=True)
    m1_df = m1_df.sort_values("time")

    # epoch-aligned UTC bins: e.g. H4 at 00:00/04:00/08:00/12:00/16:00/20:00
    # label=left => timestamp is candle open; closed=left => [open, close)
    htf_df: pd.DataFrame = m1_df.groupby(
        pd.Grouper(
            key="time",
            freq=f"{timeframe_minutes}min",
            origin="epoch",
            label="left",
            closed="left",
        )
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
        "spread_close": "last"
    })

    # drop empty bins (weekends / session gaps); keep partials with any M1 obs
    htf_df = htf_df.dropna(subset=["open"]).reset_index()

    # match input: time back to unix seconds (float64)
    htf_df["time"] = (htf_df["time"].astype("int64") // 10**9).astype(np.float64)

    # convert to numpy
    return htf_df.to_numpy(dtype=np.float64)
