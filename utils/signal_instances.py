# signal instances

# imports
import numpy as np
import importlib
import inspect

def signal_instances(spec_json: dict, inputs: dict) -> np.ndarray:

    # name lives on signal; params maps role → feature key in main
    base_function: str = spec_json["trading"]["signal"]["name"]
    params: dict = spec_json["trading"]["signal"]["params"]

    # import signal function & get signature
    module = importlib.import_module(f"signals.{base_function}")
    function = getattr(module, base_function)
    sig: inspect.Signature = inspect.signature(function)

    # each sig param → series from main via JSON role mapping
    kwargs: dict = {}
    for name in sig.parameters:
        if name not in params:
            raise ValueError(f"Parameter {name} not found in signal params")
        key = params[name]
        if key not in inputs:
            raise ValueError(f"Feature {key} not found in inputs")
        kwargs[name] = inputs[key]

    # call function
    return function(**kwargs)
