# inspects parquet schema

# imports 
import pyarrow.parquet as pq
import sys
import os
import pandas as pd

def inspect_parquet_schema(folder_path):
    """
    Inspects the schema of a parquet file.
    """
    schema: list[dict] = []

    # iterate through parquet files
    for file in os.listdir(folder_path):
        if file.endswith(".parquet"):

            # read parquet file and append schema to df
            file_path = os.path.join(folder_path, file)
            table = pq.read_table(file_path)
            #print("\n" + file + "\n" + str(table.schema))
            schema.append({"file": file, **{f.name: str(f.type) for f in table.schema}})

    # convert list of dicts to pandas dataframe
    df = pd.DataFrame(schema)
    return df

if __name__ == "__main__":
    folder_path = sys.argv[1]
    df = inspect_parquet_schema(folder_path)
    print(df)