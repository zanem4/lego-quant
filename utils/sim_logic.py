# simulate trades

# imports
import numpy as np

def sim_logic_instances(spec_json, inputs, node):
    
    # stop target grouping method
    if node == "stop_target_grouping":
        grouping_method: str = spec_json["sim_logic"]["stop_target_grouping"]["grouping_method"]

        # pairwise, return value tuples
        if grouping_method == "pairwise":
            groups: dict = {}
            
            # pair values together if relative/absolute
            if spec_json["trading"]["stop_loss"]["type"] == "relative_multiplier" and spec_json["trading"]["take_profit"]["type"] == "relative_multiplier":
                stop_values: np.ndarray = inputs["stop_loss"]
                target_values: np.ndarray = inputs["take_profit"]

                # multiply values as pairwise product
                for stop in spec_json["trading"]["stop_loss"]["values"]:
                    for target in spec_json["trading"]["take_profit"]["values"]:
                        groups[f"s{stop}_t{target}"] = np.column_stack(
                            (np.round(stop * stop_values, 5), np.round(target * target_values, 5))
                        ).astype(np.float32)

            else:
                stop_values: np.ndarray = spec_json["trading"]["stop_loss"]["values"]
                target_values: np.ndarray = spec_json["trading"]["take_profit"]["values"]

                # return values directly in shape of trade array
                n_trades: int = len(inputs["stop_loss"])
                assert len(stop_values) == len(target_values), "Mismatch in trade size"
                for idx in range(len(stop_values)):
                    stop_val = stop_values[idx]
                    target_val = target_values[idx]
                    groups[f"s{stop_val}_t{target_val}"] = np.full((n_trades, 2), (stop_val, target_val), dtype=np.float32)

            return groups

        elif grouping_method == "cartesian":
            pass
        else:
            raise ValueError(f"Invalid stop target grouping method: {grouping_method}")

    # experiment grouping
    elif node == "experiment_grouping":
        
        if spec_json["sim_logic"]["experiment_grouping"]["grouping_method"] == "cartesian":
            
            exp_groups: dict[int, dict[str, any]] = {}
            for lifespan in spec_json["sim_logic"]["lifespan"]["values"]:
                exp_groups[lifespan] = {
                    "lifespan": lifespan,
                    "stop_target": inputs["stop_target_grouping"]
                }
            return exp_groups

        elif spec_json["sim_logic"]["experiment_grouping"]["grouping_method"] == "pairwise":
            pass
        else:
            raise ValueError(f"Invalid experiment grouping method: {spec_json['sim_logic']['experiment_grouping']['grouping_method']}")

    # lifespans
    elif node == "lifespan":
        return np.asarray(spec_json["sim_logic"]["lifespan"]["values"], dtype=np.uint8)

    # financials. replace spread_column with actual spread array
    elif node == "financials":
        fin_src = spec_json["sim_logic"]["financials"]
        col = fin_src["spread_column"]
        fin = fin_src.copy()
        fin["spread_column"] = np.asarray(inputs[col], dtype=np.float32)
        return fin

    else:
        raise ValueError(f"Invalid sim logic node: {node}")