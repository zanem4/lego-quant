# get data

# imports
import numpy as np
import pyarrow.parquet as pq
import pyarrow as pa
import glob
import os

def get_data(dag: dict, data: dict) -> np.ndarray:

    # read in datafile

    # if parquet, go to bar_data folder and look up symbol
    if data["data"]["filetype"] == "parquet":
        if data["data"]["type"] == "bar":
            parquet_files = glob.glob(os.path.join("bar_data", "*.parquet"))
            for file in parquet_files:
                if data["data"]["symbols"][0] in file:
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
            parquet_folders = glob.glob(os.path.join("tick_data", f"{data["data"]["symbols"][0]}*"))
            for folder in parquet_folders:
                datafile = glob.glob(os.path.join(folder, "*.parquet"))[0]
                break

    # to do: handle CSV inputs?

    return bar_data.to_pandas().to_numpy()