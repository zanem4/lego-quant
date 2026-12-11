# semantic validation

# takes the valid JSON structure and validates its usability

# imports
import json
import sys

def semantic_validation(data: dict) -> None:
    
    # feature validation
    try:
        feature_validation(data)
    except Exception as e:
        print(f"Feature validation failed: {e}")
        sys.exit(1)

    # signal validation
    try:
        signal_validation(data)
    except Exception as e:
        print(f"Signal validation failed: {e}")
        sys.exit(1)

    # trading validation
    try:
        trading_validation(data)
    except Exception as e:
        print(f"Trading validation failed: {e}")
        sys.exit(1)

    # data validation
    try:
        data_validation(data)
    except Exception as e:
        print(f"Data validation failed: {e}")
        sys.exit(1)

    # timeframe validation
    try:
        timeframe_validation(data)
    except Exception as e:
        print(f"Timeframe validation failed: {e}")
        sys.exit(1)

    # computational feasibility
    try:
        computational_feasibility(data)
    except Exception as e:
        print(f"Computational feasibility failed: {e}")
        sys.exit(1)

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
    
    # validate that referenced features exist
    for feature in data["signal"]["params"]:
        if feature not in data["features"]:
            raise NameError(f"Feature {feature} is not defined")

    # ensure that a signal does not compare against itself
    used_features: list[str] = []
    for feature in data["signal"]["params"]:
        if feature in used_features:
            raise NameError(f"Feature {feature} is compared against itself")
        used_features.append(feature)

def trading_validation(data: dict) -> None:
    
    # if atr used for stops/targets, verify atr is defined
    feature_names: list[str] = [feature["name"] for feature in data["features"]]

    # check stops
    stop_type: str = data["trading"]["stop_loss"]["type"]
    stop_source: str = data["trading"]["stop_loss"]["source"]
    if stop_type == "atr_multiplier" and stop_source not in feature_names:
        raise NameError(f"ATR is not defined for an ATR-based stop loss")

    # check targets
    target_type: str = data["trading"]["take_profit"]["type"]
    target_source: str = data["trading"]["take_profit"]["source"]
    if target_type == "atr_multiplier" and target_source not in feature_names:
        raise NameError(f"ATR is not defined for an ATR-based take profit")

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
    if lifespan_grouping == "pairwise" and (len(stop_values) != len(target_values) != len(lifespan_values)):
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
    timeframes: list[str] = list(data["timeframes"].keys())
    if len(timeframes) != len(set(timeframes)):
        raise ValueError("Timeframes must be unique")
    if any(timeframe < 0 for timeframe in timeframes):
        raise ValueError("Timeframes must be non-negative")

def computational_feasibility(data: dict) -> None:
    
    # calculate total number of experiments
    stop_target_grouping: str = data["trading"]["conditions"]["stop_target_grouping"]
    lifespan_grouping: str = data["trading"]["conditions"]["lifespan_grouping"]

    # get arrays
    stop_values: list[float] = data["trading"]["stop_loss"]["values"]
    target_values: list[float] = data["trading"]["take_profit"]["values"]
    lifespan_values: list[int] = data["trading"]["lifespan"]["values"]

    if stop_target_grouping == "pairwise":
        stop_target_pairs: int = len(stop_values) * len(target_values)
        
        # pairwise keeps the 1:1 relationship
        if lifespan_grouping == "pairwise":
            total_experiments: int = stop_target_pairs
        
        # for cartesian, each stop-target pair per lifespan
        else:
            lifespan_pairs: int = len(data["trading"]["lifespan"]["values"])
            total_experiments: int = stop_target_pairs * lifespan_pairs
    
    # cartesian product of len of stop and target arrays
    else:

        # cartesian product
        stop_target_pairs: int = len(stop_values) * len(target_values)

        if lifespan_grouping == "pairwise":
            total_experiments: int = stop_target_pairs
        else:
            lifespan_pairs: int = len(data["trading"]["lifespan"]["values"])
            total_experiments: int = stop_target_pairs * lifespan_pairs
    