# calculate features

# imports
import numpy as np

def calculate_features(dag, data, data_cols) -> list[np.ndarray]:
    
    # go through features in groups and validate on edges
    for feature in dag["groups"]["features"]:

        # for each feature, read all edges to find requirements
        requirements: list[str] = []
        for edge in dag["edges"]:

            # second item in tuple must be the feature
            if edge[1] == feature:
                requirements.append(str(edge[0]))

        # get data from data_cols (list of pa.Table)
        for req in requirements:
            
            # find the table in data_cols that matches the requirement
            for table in data_cols:
                continue