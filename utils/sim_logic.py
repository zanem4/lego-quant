# simulate trades

# imports
import numpy as np
import itertools

def sim_logic_instances(spec_json, inputs, node):
    
    # stop target grouping method
    if node == "stop_target_grouping":
        grouping_method: str = spec_json["sim_logic"]["stop_target_grouping"]["grouping_method"]

        # JSON multiplier lists (pairing is always over these, not ATR units)
        mult_s = spec_json["trading"]["stop_loss"]["values"]
        mult_t = spec_json["trading"]["take_profit"]["values"]
        stop_type = spec_json["trading"]["stop_loss"]["type"]
        target_type = spec_json["trading"]["take_profit"]["type"]

        # pairwise zip vs cartesian product of multipliers
        if grouping_method == "pairwise":
            assert len(mult_s) == len(mult_t), "Mismatch in pairwise stop/target multipliers"
            pairs = pairwise_pairs(mult_s, mult_t)
        elif grouping_method == "cartesian":
            # FIX LATER: this is a cartesian not pairwise
            # # multiply values as pairwise product
            #     for stop in spec_json["trading"]["stop_loss"]["values"]:
            #         for target in spec_json["trading"]["take_profit"]["values"]:
            #             groups[f"s{stop}_t{target}"] = np.column_stack(
            #                 (np.round(stop * stop_values, 5), np.round(target * target_values, 5))
            #             ).astype(np.float32)
            pairs = cartesian_product(mult_s, mult_t)
        else:
            raise ValueError(f"Invalid stop target grouping method: {grouping_method}")

        groups: dict = {}
        # both legs relative: scale per-trade ATR units; else treat as absolute distances
        both_relative = (
            stop_type == "relative_multiplier" and target_type == "relative_multiplier"
        )
        if both_relative:
            atr_s = inputs["stop_loss"]
            atr_t = inputs["take_profit"]
            for ms, mt in pairs:
                groups[f"s{ms}_t{mt}"] = relative_pair(ms, mt, atr_s, atr_t)
        else:
            # absolute: same distance every trade
            n_trades: int = len(inputs["stop_loss"])
            for ms, mt in pairs:
                groups[f"s{ms}_t{mt}"] = absolute_pair(ms, mt, n_trades)

        return groups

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

def cartesian_product(array1, array2):
    # all stop x target combinations
    return itertools.product(array1, array2)

def pairwise_pairs(array1, array2):
    # i-th stop with i-th target
    return zip(array1, array2)

def relative_pair(ms, mt, atr_s, atr_t):
    # multiplier × per-trade ATR unit
    return np.column_stack(
        (np.round(ms * atr_s, 5), np.round(mt * atr_t, 5))
    ).astype(np.float32)

def absolute_pair(ms, mt, n_trades):
    # same distance on every trade
    return np.full((n_trades, 2), (ms, mt), dtype=np.float32)
