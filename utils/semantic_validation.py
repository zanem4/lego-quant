# semantic validation

# takes the valid JSON structure and validates its usability

# imports
import json
import sys

def semantic_validation(data: dict) -> None:
    
    # each function required (exceptions auto-raised)
    feature_validation(data)
    signal_validation(data)
    trading_validation(data)
    data_validation(data)
    timeframe_validation(data)
    computational_feasibility(data)

def feature_validation(data: dict) -> None:
    
    # ensure all features are named uniquely
    feature_names: list[str] = []
    for feature in data["features"]:
        if feature["name"] in feature_names:
            raise NameError(f"Feature {feature['name']} is not named uniquely")
        feature_names.append(feature["name"])

    # ensure all features aren't named as data columns
    for feature in data["features"]:
        if feature["name"] in data["data"]["column_name_map"]:
            raise NameError(f"Feature {feature['name']} is named as a data column")

def signal_validation(data: dict) -> None:

    # get feature names
    feature_names = {feature["name"] for feature in data["features"]}

    # get used features
    used_features: list[str] = list(data["signal"]["params"].values())

    # ensure all used features are defined
    for feature in used_features:
        if feature not in feature_names:
            raise NameError(f"Feature {feature} is not defined")

    # ensure all used features are unique
    if len(used_features) != len(set(used_features)):
        raise NameError("Signal compares a feature against itself")

def trading_validation(data: dict) -> None:
    
    # if atr used for stops/targets, verify atr is defined
    features = {
        feature["name"]: feature
        for feature in data["features"]
    }
    feature_names: list[str] = [feature["name"] for feature in data["features"]]

    # check stops
    stop_type: str = data["trading"]["stop_loss"]["type"]
    stop_source: str = data["trading"]["stop_loss"]["source"]
    if stop_type == "atr_multiplier" and stop_source not in feature_names:
        raise NameError(f"ATR is not defined for an ATR-based stop loss")
    if stop_type == "atr_multiplier" and features[stop_source]["function"] != "atr":
        raise NameError(f"Stop source {stop_source} must be an ATR feature")

    # check targets
    target_type: str = data["trading"]["take_profit"]["type"]
    target_source: str = data["trading"]["take_profit"]["source"]
    if target_type == "atr_multiplier" and target_source not in feature_names:
        raise NameError(f"ATR is not defined for an ATR-based take profit")
    if target_type == "atr_multiplier" and features[target_source]["function"] != "atr":
        raise NameError(f"Target source {target_source} must be an ATR feature")

    # for pairwise stop/targets, ensure array sizes are equal and non-zero
    stop_values: list[float] = data["trading"]["stop_loss"]["values"]
    target_values: list[float] = data["trading"]["take_profit"]["values"]
    stop_target_grouping: str = data["trading"]["conditions"]["stop_target_grouping"]
    if len(stop_values) == 0 or len(target_values) == 0:
        raise ValueError("Stop and target values arrays must be non-empty for pairwise grouping")
    if stop_target_grouping == "pairwise" and (len(stop_values) != len(target_values)):
        raise ValueError("Stop and target values arrays must be the same size for pairwise grouping")

    # for pairwise lifespan grouping, ensure stops=targets=lifespans
    lifespan_values: list[int] = data["trading"]["lifespan"]["values"]
    lifespan_grouping: str = data["trading"]["conditions"]["lifespan_grouping"]
    if len(lifespan_values) == 0:
        raise ValueError("Lifespan values array must be non-empty for pairwise lifespan grouping")
    if lifespan_grouping == "pairwise" and (len(stop_values) != len(target_values)) and (len(stop_values) != len(lifespan_values)):
        raise ValueError("Stop, target, and lifespan values arrays must be the same size for pairwise lifespan grouping")

def data_validation(data: dict) -> None:
    
    # column map indices are unique and non-negative
    indices: list[int] = list(data["data"]["column_name_map"].values())
    if len(indices) != len(set(indices)):
        raise ValueError("Column map indices must be unique")
    if any(index < 0 for index in indices):
        raise ValueError("Column map indices must be non-negative")

    # column map keys are unique
    keys: list[str] = list(data["data"]["column_name_map"].keys())
    if len(keys) != len(set(keys)):
        raise ValueError("Column map keys must be unique")

def timeframe_validation(data: dict) -> None:
    
    # all timeframes are unique and non-negative
    timeframes = data["timeframes"]["values"]
    if len(timeframes) != len(set(timeframes)):
        raise ValueError("Timeframes must be unique")
    if any(tf <= 0 for tf in timeframes):
        raise ValueError("Timeframes must be positive")

def computational_feasibility(data: dict) -> None:
    
    # calculate total number of experiments
    stop_target_grouping: str = data["trading"]["conditions"]["stop_target_grouping"]
    lifespan_grouping: str = data["trading"]["conditions"]["lifespan_grouping"]

    # get arrays
    stop_values: list[float] = data["trading"]["stop_loss"]["values"]
    target_values: list[float] = data["trading"]["take_profit"]["values"]
    lifespan_values: list[int] = data["trading"]["lifespan"]["values"]

    # calculate number of experiments per timeframe
    if stop_target_grouping == "pairwise":
        stop_target_pairs = len(stop_values)
    else:
        stop_target_pairs = len(stop_values) * len(target_values)

    if lifespan_grouping == "pairwise":
        if len(lifespan_values) != stop_target_pairs:
            raise ValueError("Incompatible lifespan grouping")

        total_experiments = stop_target_pairs
    else:
        total_experiments = stop_target_pairs * len(lifespan_values)

    # find number of total experiments on all timeframes
    if data["timeframes"]["style"] == "independent":
        total_experiments *= len(data["timeframes"]["values"])

    