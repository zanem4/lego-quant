# signal instances

# imports
import numpy as np
import importlib
import os
import inspect

def signal_instances(spec_json: dict, main: dict, requirements: list[str], node: str) -> np.ndarray:

    # name lives on signal; params maps role → feature key in main
    base_function: str = spec_json["signal"]["name"]
    params: dict = spec_json["signal"]["params"]

    # import signal function & get signature
    module = importlib.import_module(f"signals.{base_function}")
    function = getattr(module, base_function)
    sig: inspect.Signature = inspect.signature(function)

    # each sig param → series from main via JSON role mapping
    subset: dict = {req: main[req] for req in requirements}
    kwargs: dict = {}
    for name in sig.parameters:
        if name not in params:
            raise ValueError(f"Parameter {name} not found in signal params")
        key = params[name]
        if key not in main:
            raise ValueError(f"Feature {key} not found in main")
        kwargs[name] = main[key]

    # call function
    return function(**kwargs)
