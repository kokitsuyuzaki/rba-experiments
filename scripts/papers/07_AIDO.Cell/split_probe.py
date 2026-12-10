"""Probe scFoundation-fork GEARS simulation split on the scFoundation Norman h5ad (with/without GO filter)."""
import sys, pickle, numpy as np, pandas as pd, anndata as ad
FORK = '/data/rba/cache/07_AIDO.Cell/src/scFoundation/GEARS'
sys.path.insert(0, FORK)
from gears.data_utils import DataSplitter
from gears.utils import filter_pert_in_go
a = ad.read_h5ad(sys.argv[1], backed='r')
obs = a.obs[['condition']].copy(); obs['condition'] = obs.condition.astype(str)
g2g = pickle.load(open(FORK + '/data/gene2go.pkl', 'rb'))
pert_names = np.unique(list(g2g.keys()))
class A:  # minimal adata stand-in: DataSplitter only uses .obs
    def __init__(self, o): self.obs = o
for go in [False, True]:
    o = obs[obs.condition.apply(lambda x: filter_pert_in_go(x, pert_names))].copy() if go else obs.copy()
    for seed in [1, 2, 3, 4, 5]:
        DS = DataSplitter(A(o.copy()), split_type='simulation')
        ad_, sub = DS.split_data(train_gene_set_size=0.75, combo_seen2_train_frac=0.75, seed=seed)
        n = {k: len(v) for k, v in sub['test_subgroup'].items()}
        s = ad_.obs.groupby('split').condition.nunique().to_dict()
        print(f'GOfilter={go} seed={seed} ncond={o.condition.nunique()} test_subgroup={n} conds_per_split={s}')
