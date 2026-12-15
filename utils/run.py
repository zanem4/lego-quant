# deterministic runner

# module imports
import json
import sys
import os
import glob
import pyarrow as pa
import numpy as np

# function imports
from json_validation import validate_json
from semantic_validation import semantic_validation
from dag import generate_dag
from get_data import get_data
from calculate_features import calculate_features

def main(json_path: str):
    
    # open json file
    with open(json_path, "r") as f:
        data = json.load(f)
    #pprint.pprint(data)

    # validate all JSON against schemas
    try:
        validate_json(data)
        print("JSON is valid")
    except Exception as e:
        print(f"JSON is invalid: {e}")
        sys.exit(1)

    # semantic validation
    try:
        semantic_validation(data)
        print("Semantic validation passed")
    except Exception as e:
        print(f"Semantic validation failed: {e}")
        sys.exit(1)

    # assign subdicts
    signal: dict = data["signal"]

    # create main folder. append a _N if test already exists
    main_path: str = f"output/{signal["name"]}"
    for param in signal["params"]:
        main_path += f"_{signal["params"][param]}"
    try:
        os.makedirs(main_path, exist_ok=False)
    except OSError:
        # get count of folders with main_path and increment
        count: int = len(glob.glob(f"output/{signal["name"]}*"))
        main_path += f"_{count}"
        os.makedirs(main_path, exist_ok=False)

    # save a copy of data to the main folder
    with open(f"{main_path}/data.json", "w") as f:
        json.dump(data, f, indent=4)

    # generate directed acyclic graph + PNG under this run's folder
    dag: dict = generate_dag(data, out_path=f"{main_path}/dag.png")
    for key, value in dag.items():
        print(f"{key}: {value}, {type(value)}\n")

    # executor works off dag and base JSON only
    executor(dag, data)

def executor(dag: dict, data: dict):

    # get required data columns & verify shape
    data_cols: list[pa.Table] = get_data(dag, data)
    if len(data_cols) != len(dag["groups"]["data"]):
        raise ValueError("Number of data columns does not match number of data groups")

    # calculate features
    features: list[np.ndarray] = calculate_features(dag, data, data_cols)

if __name__ == "__main__":
    main(sys.argv[1])