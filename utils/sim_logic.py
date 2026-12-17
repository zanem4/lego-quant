# simulate trades

# imports
import numpy as np

def sim_logic_instances(spec_json, inputs, node):
    
    # stop target grouping method
    if node == "stop_target_grouping":
        grouping_method: str = spec_json["sim_logic"]["stop_target_grouping"]["grouping_method"]

        # pairwise, return value tuples
        if grouping_method == "pairwise":
            
            # pair values together if relative/absolute
            if spec_json["trading"]["stop_loss"]["type"] == "relative" and spec_json["trading"]["take_profit"]["type"] == "relative":
                stop_values: np.ndarray = inputs["stop_loss"]
                target_values: np.ndarray = inputs["take_profit"]
            else:
                stop_values: np.ndarray = spec_json["trading"]["stop_loss"]["values"]
                target_values: np.ndarray = spec_json["trading"]["take_profit"]["values"]

            # pair together
            return np.column_stack(
                (np.asarray(stop_values), np.asarray(target_values))
            ).astype(np.float32)

        elif grouping_method == "cartesian":
            pass
        else:
            raise ValueError(f"Invalid stop target grouping method: {grouping_method}")

    # experiment grouping
    elif node == "experiment_grouping":
        pass

    else:
        raise ValueError(f"Invalid sim logic node: {node}")