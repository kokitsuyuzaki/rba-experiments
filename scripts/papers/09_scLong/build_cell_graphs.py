"""Build the fork's PyG cell-graph cache (data/norman/data_pyg/cell_graphs.pkl) on CPU via the official PertData.load.
The control-cell pairing inside is drawn with unseeded np.random (as in the original); we fix np.random.seed(0) here
so the cache is reproducible (documented deviation: original pairing is not reproducible)."""
import numpy as np
np.random.seed(0)
from gears_reduce.pertdata import PertData
p = PertData("/data/rba/processed/09_scLong/data"); p.load(data_name="norman"); print("built")
