# deterministic runner

# module imports
import json
import sys
import pprint
import os

# function imports
from json_validation import validate_json
from semantic_validation import semantic_validation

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
    name_map: dict = data["data"]["column_name_map"]
    features: dict = data["features"]
    financials: dict = data["financials"]
    signal: dict = data["signal"]
    symbols: list[str] = data["symbols"]
    timeframes: dict = data["timeframes"]
    trading: dict = data["trading"]

    # create main folder
    main_path: str = f"output/{signal["name"]}"
    for param in signal["params"]:
        main_path += f"_{signal["params"][param]}"
    os.makedirs(main_path, exist_ok=True)

    # save a copy of data to the main folder
    with open(f"{main_path}/data.json", "w") as f:
        json.dump(data, f, indent=4)

    print(main_path)

if __name__ == "__main__":
    main(sys.argv[1])