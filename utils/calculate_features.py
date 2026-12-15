# calculate features

# imports
import numpy as np
import inspect
import importlib
import os
import sys

# find root path
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

def resolve_source(src, main: dict) -> dict:
    # str → single series (SMA)
    if isinstance(src, str):
        return {"series": main[src]}
    # list → one series or list of series
    if isinstance(src, list):
        if len(src) == 1:
            return {"series": main[src[0]]}
        return {"series": [main[s] for s in src]}
    # dict → role kwargs (ATR: high/low/close)
    if isinstance(src, dict):
        return {role: main[col] for role, col in src.items()}
    raise TypeError(f"unsupported source type: {type(src)}")

def calculate_feature(dag, spec_json, main, requirements, node) -> np.ndarray:
    
    # resolve base function & parameters from spec JSON for feature
    base_function: str = spec_json["features"][node]["function"]
    params: dict = spec_json["features"][node]["params"]

    # import base function & get signature
    module = importlib.import_module(f"features.{base_function}")
    function = getattr(module, base_function)
    sig: inspect.Signature = inspect.signature(function)

    # resolve source shape → series / role arrays first
    kwargs: dict = resolve_source(params["source"], main)

    # fill remaining signature params from JSON params or main
    for name in sig.parameters:
        if name in kwargs:
            continue
        if name == "source":
            continue  # never pass raw source into the fn
        if name in params:
            kwargs[name] = params[name]
        elif name in main:
            kwargs[name] = main[name]
        else:
            raise ValueError(f"Parameter {name} not found in main or params")

    # calculate feature
    return function(**kwargs)
