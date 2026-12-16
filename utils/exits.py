# exits

# imports
import numpy as np

def handle_exits(spec_json, inputs, node):
    
    # get values for stops/targets
    values: np.ndarray = spec_json["trading"][node]["values"]

    # determine entry price (open after close)