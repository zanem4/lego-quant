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
from calculate_features import calculate_feature
from signal_instances import signal_instances
from sim_trades import simulate_trades
from exits import handle_exits

def main(json_path: str):
    
    # open json file
    with open(json_path, "r") as f:
        spec_json = json.load(f)
    #pprint.pprint(data)

    # validate all JSON against schemas
    try:
        validate_json(spec_json)
        print("JSON is valid")
    except Exception as e:
        print(f"JSON is invalid: {e}")
        sys.exit(1)

    # semantic validation
    try:
        semantic_validation(spec_json)
        print("Semantic validation passed")
    except Exception as e:
        print(f"Semantic validation failed: {e}")
        sys.exit(1)

    # assign subdicts
    signal: dict = spec_json["signal"]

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
        json.dump(spec_json, f, indent=4)

    # generate directed acyclic graph + PNG under this run's folder
    dag: dict = generate_dag(spec_json, out_path=f"{main_path}/dag.png")
    for key, value in dag.items():
        print(f"{key}: {value}, {type(value)}\n")

    # executor works off dag and base JSON only
    executor(dag, spec_json)

def executor(dag: dict, spec_json: dict):

    # get data
    bar_data: np.ndarray = get_data(dag, spec_json)
    col_map: dict = spec_json["data"]["column_name_map"]

    main: dict = {}

    for node in dag["order"]:

        # get feature reqs from inbound edges
        requirements: list[str] = [
            src for src, dst in dag["edges"] 
            if dst == node
        ]
        inputs: dict = {req: main[req] for req in requirements}

        # get col from bar data
        if node in dag["groups"]["data"]:
            index: int = col_map[node]
            main[node]: np.ndarray = bar_data[:, index]

        # calculate feature
        elif node in dag["groups"]["features"]:

            # calculate feature
            main[node]: np.ndarray = calculate_feature(spec_json, inputs, node)
            print(f"{node}: {main[node][:50]}...\n")

        # determine signal instances
        elif node in dag["groups"]["signal"]:
            
            # find signal instances (trading signals)
            main[node]: np.ndarray = signal_instances(spec_json, inputs)
            print(f"{node}: {main[node][:50]}...\n")

        # execute trade at signal instances
        elif node in dag["groups"]["trading"]:
            
            # handle stops/targets
            main[node]: np.ndarray = handle_exits(spec_json, inputs, node)
    
        # after each part of order, assert that all parts of main are equal length
        lengths: list[int] = [len(value) for value in main.values()]
        if len(set(lengths)) > 1:
            raise ValueError(f"Main parts are not equal length: {lengths}")
        print(f"Done with {node}. Main length: {lengths[0]}\n")

    # once order completed (self-verifies), simulate trades
    results = simulate_trades(spec_json, main)

if __name__ == "__main__":
    main(sys.argv[1])