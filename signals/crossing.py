# crossing (crossover and crossunder)

# imports
import numpy as np

def crossing(feature_1: np.ndarray, feature_2: np.ndarray) -> np.ndarray:

    # crossover: feature_1 crosses above feature_2
    # crossunder: feature_1 crosses below feature_2

    # output: (1=crossover, -1=crossunder)
    out: np.ndarray = np.full_like(feature_1, 0, dtype=np.int8)
    out[1:] = np.where(
        np.logical_and(
            feature_1[1:] > feature_2[1:],
            feature_1[:-1] <= feature_2[:-1],
        ),
        1,
        np.where(
            np.logical_and(
                feature_1[1:] < feature_2[1:],
                feature_1[:-1] >= feature_2[:-1],
            ),
            -1,
            0,
        )
    )

    # indices: bar positions in larger ohlc array
    signal_indices: np.ndarray = np.flatnonzero(out != 0).astype(np.int32)

    # signals: {-1, 1} array of longs/shorts
    signals: np.ndarray = out[signal_indices] # already int8 at pre-allocation

    return {
        "signal_indices": signal_indices,
        "signals": signals
    }