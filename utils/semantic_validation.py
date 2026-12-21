# semantic validation

# takes the valid JSON structure and validates its usability

def semantic_validation(data: dict) -> None:
    
    # each function required (exceptions auto-raised)
    feature_validation(data)
    signal_validation(data)
    trading_validation(data)
    data_validation(data)
    timeframe_validation(data)
    computational_feasibility(data)

def feature_validation(data: dict) -> None:
    
    # keys are unique by construction; ensure none collide with data columns
    for name in data["features"]:
        if name in data["data"]["column_name_map"]:
            raise NameError(f"Feature {name} is named as a data column")

def signal_validation(data: dict) -> None:

    # feature names are the object keys
    feature_names = set(data["features"])

    # get used features
    used_features: list[str] = list(data["trading"]["signal"]["params"].values())

    # ensure all used features are defined
    for feature in used_features:
        if feature not in feature_names:
            raise NameError(f"Feature {feature} is not defined")

    # ensure all used features are unique
    if len(used_features) != len(set(used_features)):
        raise NameError("Signal compares a feature against itself")

def trading_validation(data: dict) -> None:
    
    # if atr used for stops/targets, verify atr is defined
    features = data["features"]
    feature_names = set(features)
    columns = data["data"]["column_name_map"]

    # entries: signal_source matches signal node; price source is a data column
    entries = data["trading"]["entries"]
    if entries["signal_source"] != data["trading"]["signal"]["name"]:
        raise NameError(
            f"entries.signal_source {entries['signal_source']} "
            f"does not match signal name {data['trading']['signal']['name']}"
        )
    if entries["source"] not in columns:
        raise NameError(f"entries.source {entries['source']} is not a data column")
    # offset is bars after the signal; must be non-negative
    if entries["offset"] < 0:
        raise ValueError("entries.offset must be >= 0")

    # check stops
    stop_type: str = data["trading"]["stop_loss"]["type"]
    stop_source: str = data["trading"]["stop_loss"]["source"]
    if stop_type == "relative_multiplier" and stop_source not in feature_names:
        raise NameError(f"ATR is not defined for an ATR-based stop loss")
    if stop_type == "relative_multiplier" and features[stop_source]["function"] != "atr":
        raise NameError(f"Stop source {stop_source} must be an ATR feature")
    if data["trading"]["stop_loss"]["relative_to"] != "entries":
        raise NameError("stop_loss.relative_to must be entries")

    # check targets
    target_type: str = data["trading"]["take_profit"]["type"]
    target_source: str = data["trading"]["take_profit"]["source"]
    if target_type == "atr_multiplier" and target_source not in feature_names:
        raise NameError(f"ATR is not defined for an ATR-based take profit")
    if target_type == "atr_multiplier" and features[target_source]["function"] != "atr":
        raise NameError(f"Target source {target_source} must be an ATR feature")
    if data["trading"]["take_profit"]["relative_to"] != "entries":
        raise NameError("take_profit.relative_to must be entries")

    # for pairwise stop/targets, ensure array sizes are equal and non-zero
    stop_values: list[float] = data["trading"]["stop_loss"]["values"]
    target_values: list[float] = data["trading"]["take_profit"]["values"]
    # grouping is an object; method lives on grouping_method
    stop_target_grouping: str = data["sim_logic"]["stop_target_grouping"]["grouping_method"]
    if len(stop_values) == 0 or len(target_values) == 0:
        raise ValueError("Stop and target values arrays must be non-empty for pairwise grouping")
    if stop_target_grouping == "pairwise" and (len(stop_values) != len(target_values)):
        raise ValueError("Stop and target values arrays must be the same size for pairwise grouping")

    # for pairwise experiment grouping, ensure stops=targets=lifespans
    lifespan_values: list[int] = data["sim_logic"]["lifespan"]["values"]
    experiment_grouping: str = data["sim_logic"]["experiment_grouping"]["grouping_method"]
    if len(lifespan_values) == 0:
        raise ValueError("Lifespan values array must be non-empty for pairwise experiment grouping")
    if experiment_grouping == "pairwise" and (len(stop_values) != len(target_values)) and (len(stop_values) != len(lifespan_values)):
        raise ValueError("Stop, target, and lifespan values arrays must be the same size for pairwise experiment grouping")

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
    timeframes = data["data"]["timeframes"]["values"]
    if len(timeframes) != len(set(timeframes)):
        raise ValueError("Timeframes must be unique")
    if any(tf <= 0 for tf in timeframes):
        raise ValueError("Timeframes must be positive")

def computational_feasibility(data: dict) -> None:
    
    # calculate total number of experiments (method is nested under each grouping object)
    stop_target_grouping: str = data["sim_logic"]["stop_target_grouping"]["grouping_method"]
    experiment_grouping: str = data["sim_logic"]["experiment_grouping"]["grouping_method"]

    # get arrays
    stop_values: list[float] = data["trading"]["stop_loss"]["values"]
    target_values: list[float] = data["trading"]["take_profit"]["values"]
    lifespan_values: list[int] = data["sim_logic"]["lifespan"]["values"]

    # calculate number of experiments per timeframe
    if stop_target_grouping == "pairwise":
        stop_target_pairs = len(stop_values)
    else:
        stop_target_pairs = len(stop_values) * len(target_values)

    if experiment_grouping == "pairwise":
        if len(lifespan_values) != stop_target_pairs:
            raise ValueError("Incompatible experiment grouping")

        total_experiments = stop_target_pairs
    else:
        total_experiments = stop_target_pairs * len(lifespan_values)

    # find number of total experiments on all timeframes
    if data["data"]["timeframes"]["style"] == "independent":
        total_experiments *= len(data["data"]["timeframes"]["values"])

    