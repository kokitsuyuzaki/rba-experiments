"""Build PertAdapt's GEARS-style PertData (cell_graphs.pkl, split pkl) with the official code, single process, CPU.
Usage: python prep_data.py <seed>   (run from code/scFoundation/PertAdapter)"""
import sys, os, time, pickle, json
sys.path.insert(0, os.getcwd())
import numpy as np
from gears import PertData
DATA_DIR = '/data/rba/processed/10_PertAdapt/data'
NAME = 'gse133344_k562gi_oe_pert227_84986_19264_withtotalcount'
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
t = time.time()
pd_ = PertData(DATA_DIR)
pd_.load(data_path=os.path.join(DATA_DIR, NAME))
print('loaded', pd_.adata.shape, time.time() - t, flush=True)
pd_.prepare_split(split='simulation', seed=seed, train_gene_set_size=0.75)
s = {k: len(v) for k, v in pd_.set2conditions.items()}
print('set2conditions sizes', s)
print({k: len(v) for k, v in pd_.subgroup['test_subgroup'].items()})
print({k: len(v) for k, v in pd_.subgroup['val_subgroup'].items()})
