# atr

# imports
import numpy as np
from numba import njit
from features.sma import sma

def atr(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int, smoothing: str) -> np.ndarray:

    # prior close for gap components of true range (bar 0 has none)
    prev_close: np.ndarray = np.empty_like(close, dtype=np.float64)
    prev_close[0] = np.nan
    prev_close[1:] = close[:-1]

    # TR = max(H-L, |H-C_prev|, |L-C_prev|); nanmax so bar 0 falls back to H-L
    tr: np.ndarray = np.nanmax(
        np.stack([
            high - low,
            np.abs(high - prev_close),
            np.abs(low - prev_close),
        ]),
        axis=0,
    )

    # calculate average true range
    if smoothing == "sma":
        atr: np.ndarray = sma(tr, period)
    elif smoothing == "ema":
        atr: np.ndarray = ema(tr, period)
    elif smoothing == "rma":
        atr: np.ndarray = rma(tr, period)
    else:
        raise ValueError(f"Invalid smoothing method: {smoothing}")

    return np.round(atr, 5).astype(np.float32)

def ema(series: np.ndarray, period: int) -> np.ndarray:
    # thin wrapper: ensure float64 contiguous for numba
    return _ema(np.ascontiguousarray(series, dtype=np.float64), period)

def rma(series: np.ndarray, period: int) -> np.ndarray:
    # thin wrapper: ensure float64 contiguous for numba
    return _rma(np.ascontiguousarray(series, dtype=np.float64), period)

@njit(cache=True)
def _ema(series: np.ndarray, period: int) -> np.ndarray:
    # standard EMA: α = 2/(period+1); seed with SMA of first `period` bars
    n: int = series.shape[0]
    out: np.ndarray = np.empty(n, dtype=np.float64)
    for i in range(period - 1):
        out[i] = np.nan
    # SMA seed
    s: float = 0.0
    for i in range(period):
        s += series[i]
    out[period - 1] = s / period
    alpha: float = 2.0 / (period + 1)
    one_m_alpha: float = 1.0 - alpha
    for i in range(period, n):
        out[i] = alpha * series[i] + one_m_alpha * out[i - 1]
    return out

@njit(cache=True)
def _rma(series: np.ndarray, period: int) -> np.ndarray:
    # Wilder RMA: α = 1/period; seed with SMA of first `period` bars
    n: int = series.shape[0]
    out: np.ndarray = np.empty(n, dtype=np.float64)
    for i in range(period - 1):
        out[i] = np.nan
    # SMA seed
    s: float = 0.0
    for i in range(period):
        s += series[i]
    out[period - 1] = s / period
    for i in range(period, n):
        out[i] = (out[i - 1] * (period - 1) + series[i]) / period
    return out
