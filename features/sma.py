# sma calculator

# imports
import numpy as np

def sma(series: np.ndarray, period: int) -> np.ndarray:

    # faster sma using cumsum (than convolve)
    csum: np.ndarray = np.cumsum(series, dtype=np.float64)
    out: np.ndarray = np.subtract(
        csum[period-1:], # cumulative sum at each window end
        np.concatenate(([0.0], csum[:-period])) # cumulative sum just before each window
    ) / period # divide by period to get average

    # pad leading edge
    padded: np.ndarray = np.empty(len(series), dtype=np.float32)
    padded[:period-1] = np.nan
    padded[period-1:] = out

    return np.round(padded, 5)