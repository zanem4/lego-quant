# deterministic runner

# module imports
import json
import sys
import os
import glob

# function imports
from json_validation import validate_json
from semantic_validation import semantic_validation
from dag import generate_dag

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
    dag = generate_dag(data, out_path=f"{main_path}/dag.png")
    print(dag)

if __name__ == "__main__":
    main(sys.argv[1])