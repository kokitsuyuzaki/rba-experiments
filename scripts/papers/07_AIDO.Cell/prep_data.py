"""Step 0 (CPU): reproduce what scFoundation GEARS/train.py does on its first execution for the Norman h5ad
(load() fails -> new_data_process(): DE genes + cell_graphs.pkl). Subsequent training runs take the load() path
(GO filter), which reproduces the scFoundation Plot.ipynb seed-1 test composition (10/60/14/25)."""
import os, sys, numpy as np
os.chdir('/data/rba/cache/07_AIDO.Cell/work/GEARS'); sys.path.insert(0, '.')
import scanpy as sc
from os.path import join as pjoin
from gears import PertData
data_dir = '/data/rba/processed/07_AIDO.Cell/data/'
data_name = 'gse133344_k562gi_oe_pert227_84986_19264_withtotalcount'
np.random.seed(int(sys.argv[1]) if len(sys.argv) > 1 else 0)  # control-cell pairing seed (original code: unseeded)
pert_data = PertData(data_dir)
try:
    pert_data.load(data_path=pjoin(data_dir, data_name))
    print('load() path succeeded (already prepared)')
except Exception as e:
    print('load() failed as on a first run:', type(e).__name__, e)
    adata = sc.read_h5ad(pjoin(data_dir, data_name + '.h5ad'))
    adata.uns['log1p'] = {}; adata.uns['log1p']['base'] = None
    pert_data.new_data_process(dataset_name=data_name, adata=adata)
