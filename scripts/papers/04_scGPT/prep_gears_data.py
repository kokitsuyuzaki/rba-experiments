"""CPU pre-step: create GEARS 0.0.2 cell_graphs.pkl and the simulation split exactly as Fig3_AB_PerturbPred.py would
(scgpt.utils.set_seed(0) -> PertData.load('norman') -> prepare_split('simulation', seed=1)), so the GPU job does not
spend GPU-queue time on CPU preprocessing. The official script then loads these cached files (pertdata.py L49-53, L120-125)."""
import sys
sys.path.insert(0, "/data/rba/runs/04_scGPT/code")
from scgpt.utils import set_seed
from gears import PertData
set_seed(0)
pd_ = PertData("/data/rba/processed/04_scGPT")
pd_.load(data_name="norman")
pd_.prepare_split(split="simulation", seed=1)
print({k: len(v) for k, v in pd_.set2conditions.items()})
