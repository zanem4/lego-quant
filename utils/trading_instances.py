# entry, stop, target basics

# imports
import numpy as np

def trading_instances(spec_json, inputs, node):
    
    # if entries, get open bar after offset
    if node == "entries":

        # get offset; signal_source is sparse {signal_indices, signals}
        offset: int = spec_json["trading"]["entries"]["offset"]
        sig: dict = inputs[spec_json["trading"]["entries"]["signal_source"]]
        open_: np.ndarray = inputs[spec_json["trading"]["entries"]["source"]]
        time_: np.ndarray = inputs[spec_json["trading"]["entries"]["time_source"]]

        # entry bar = signal bar + offset; direction from signal bar (±1)
        raw: np.ndarray = sig["signal_indices"]
        direction: np.ndarray = sig["signals"]
        indices: np.ndarray = raw + offset

        # bound against full bar series length, not signal dict
        valid: np.ndarray = indices < len(open_)
        raw, indices, direction = raw[valid], indices[valid], direction[valid]

        # entry prices & times at entry bars
        entry_prices: np.ndarray = open_[indices].astype(np.float32)
        entry_times: np.ndarray = time_[indices].astype(np.int64)

        # validate lengths and return
        assert len(indices) == len(entry_prices) == len(entry_times) == len(direction), "Mismatch in entry indices, prices, times, and directions"
        return {
            "entry_indices": indices,
            "entry_prices": entry_prices,
            "entry_times": entry_times,
            "direction": direction
        }

    # stop/target unit only, distance value is experiment-dependent
    elif node == "stop_loss" or node == "take_profit":

        # get stop/target type
        exit_type: str = spec_json["trading"][node]["type"]

        # if relative, get relative stop/target unit
        if exit_type == "relative_multiplier":

            # relative source
            src = inputs[spec_json["trading"][node]["source"]]

            # what the source is relative to (actual array)
            entries = inputs[spec_json["trading"][node]["relative_to"]]

            # which direction to use
            key = spec_json["trading"][node]["direction_source"]

            # index and return (-1 to avoid lookahead)
            idx = entries[key]
            return src[idx - 1].astype(np.float32)  # (n_trades,)

        # if absolute, get absolute stop unit value(s)
        elif exit_type == "absolute":
            return np.asarray(spec_json["trading"][node]["values"]).astype(np.float16)

        else:
            raise ValueError(f"Invalid stop/target type: {exit_type}")

    else:
        raise ValueError(f"Invalid trading node: {node}")