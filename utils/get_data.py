# get data

# imports
import numpy as np
import pyarrow.parquet as pq
import pyarrow as pa
import glob
import os

def get_data(dag: dict, data: dict) -> list[pa.Table]:

    # read in datafile

    # if parquet, go to bar_data folder and look up symbol
    if data["data"]["filetype"] == "parquet":
        if data["data"]["type"] == "bar":
            parquet_files = glob.glob(os.path.join("bar_data", "*.parquet"))
            for file in parquet_files:
                if data["symbols"][0] in file:
                    datafile = file
                    break

            # attempt to read parquet
            try:
                bar_data: pa.Table = pq.read_table(datafile)
            except Exception as e:
                print(f"Error reading parquet file: {e}")
                return None

        # to do: handle the subfolders for tick data and parquet appending
        elif data["data"]["type"] == "tick":
            parquet_folders = glob.glob(os.path.join("tick_data", f"{data["symbols"][0]}*"))
            for folder in parquet_folders:
                datafile = glob.glob(os.path.join(folder, "*.parquet"))[0]
                break

    # to do: handle CSV inputs?

    # prep arrays
    col_map: dict = data["data"]["column_name_map"]
    data_cols: list[pa.Table] = []

    # look up index in col_map and add to list
    for col_name in dag["groups"]["data"]:
        index: int = col_map[col_name]
        data_cols.append(bar_data.column(index))

    return data_cols