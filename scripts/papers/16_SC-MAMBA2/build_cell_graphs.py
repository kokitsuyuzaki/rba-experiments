"""CPU pre-step: run cell-gears 0.0.2 PertData.load('norman') once so that data_pyg/cell_graphs.pkl exists before the GPU job
(same code path that Fig4_PerturbPred.py L135-136 runs; the GPU job then loads the cached pickle). Also re-checks the split
file produced earlier (prepare_split loads the existing pkl, identical code)."""
import hashlib, time
from gears import PertData
import gears.version
t = time.time()
pd_ = PertData("/data/rba/processed/16_SC-MAMBA2/data")
pd_.load(data_name="norman")
pd_.prepare_split(split="simulation", seed=1)
print("cell-gears", gears.version.__version__, "n graphs", len(pd_.dataset_processed), "seconds", round(time.time() - t))
print({k: len(v) for k, v in pd_.subgroup["test_subgroup"].items()})
print({k: len(v) for k, v in pd_.set2conditions.items()}, "ctrl in train:", "ctrl" in pd_.set2conditions["train"])
