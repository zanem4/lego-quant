# sma calculator

# imports
import numpy as np

def sma(bars: np.ndarray, period: int, source: int) -> np.ndarray:

    # get subset of data as source
    subset: np.ndarray = bars[:, source]
    
    # faster sma using cumsum (than convolve)
    csum: np.ndarray = np.cumsum(subset, dtype=np.float64)
    out: np.ndarray = np.subtract(
        csum[period-1:], # cumulative sum at each window end
        np.concatenate(([0.0], csum[:-period])) # cumulative sum just before each window
    ) / period # divide by period to get average

    # pad leading edge
    padded: np.ndarray = np.empty(len(subset), dtype=np.float64)
    padded[:period-1] = np.nan
    padded[period-1:] = out

    return padded