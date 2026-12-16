# exits

# imports
import numpy as np

def trading_instances(spec_json, inputs, node):
    
    # if entries, get open bar after offset
    if node == "entries":

        # get offset and signal instances, direction-aware
        offset: int = spec_json["trading"]["entries"]["offset"]
        signal_array: np.ndarray = inputs[spec_json["trading"]["entries"]["signal_source"]]
        
        # signal is where != 0, then add offset for next bar trading
        indices: np.ndarray = np.flatnonzero(signal_array != 0) + offset

        # also return entry prices (open at indices)
        entry_prices: np.ndarray = inputs[spec_json["trading"]["entries"]["source"]][indices]
        return {
            "entry_indices": indices,
            "entry_prices": entry_prices
        }

    elif node == "stop_loss":

        # get relative to str and values
        relative_to: str = spec_json["trading"]["stop_loss"]["relative_to"]
        rel_values: np.ndarray = inputs[relative_to]["entry_prices"]

        # get stop_values and offset type
        stop_offset_type: str = spec_json["trading"]["stop_loss"]["offset_type"]
        stop_values: np.ndarray = spec_json["trading"]["stop_loss"]["values"]

        # if relative, get direction array and relative price
        if stop_offset_type == "relative":
            direction_source: str = spec_json["trading"]["stop_loss"]["direction_source"]
            direction_array: np.ndarray = inputs["entries"][direction_source]

    elif node == "take_profit":

        pass

    else:
        raise ValueError(f"Invalid trading node: {node}")